"""Tools to generate from OpenAI prompts.
Adopted from https://github.com/zeno-ml/zeno-build/

Updated for OpenAI Python SDK v2.x:
- Use `OpenAI` and `AsyncOpenAI` clients instead of module-level calls.
- Replace legacy `openai.error.*` exceptions with top-level `openai.*`.
- Use `client.chat.completions.create` and `client.completions.create`.
"""

import asyncio
import json
import logging
import os
import random
import time
from typing import Any

import aiolimiter
import openai
from openai import AsyncOpenAI, OpenAI
from tqdm.asyncio import tqdm_asyncio

from .tools import BuiltinToolRegistry


def retry_with_exponential_backoff(  # type: ignore
    func,
    initial_delay: float = 1,
    exponential_base: float = 2,
    jitter: bool = True,
    max_retries: int = 3,
    errors: tuple[Any] = (openai.RateLimitError,),
):
    """Retry a function with exponential backoff."""

    def wrapper(*args, **kwargs):  # type: ignore
        # Initialize variables
        num_retries = 0
        delay = initial_delay

        # Loop until a successful response or max_retries is hit or an exception is raised
        while True:
            try:
                return func(*args, **kwargs)
            # Retry on specified errors
            except errors as e:
                # Increment retries
                num_retries += 1

                # Check if max retries has been reached
                if num_retries > max_retries:
                    raise Exception(
                        f"Maximum number of retries ({max_retries}) exceeded."
                    )

                # Increment the delay
                delay *= exponential_base * (1 + jitter * random.random())
                print(f"Retrying in {delay} seconds.")
                # Sleep for the delay
                time.sleep(delay)

            # Raise exceptions for any errors not specified
            except Exception as e:
                raise e

    return wrapper


async def _throttled_openai_completion_acreate(
    client: AsyncOpenAI,
    model: str,
    prompt: str,
    temperature: float,
    max_tokens: int,
    top_p: float,
    limiter: aiolimiter.AsyncLimiter,
) -> dict[str, Any]:
    async with limiter:
        for _ in range(3):
            try:
                return await client.completions.create(
                    model=model,
                    prompt=prompt,
                    temperature=temperature,
                    max_tokens=max_tokens,
                    top_p=top_p,
                )
            except openai.RateLimitError:
                logging.warning(
                    "OpenAI API rate limit exceeded. Sleeping for 10 seconds."
                )
                await asyncio.sleep(10)
            except openai.APIError as e:
                logging.warning(f"OpenAI API error: {e}")
                break
        return {"choices": [{"text": ""}]}


async def agenerate_from_openai_completion(
    prompts: list[str],
    engine: str,
    temperature: float,
    max_tokens: int,
    top_p: float,
    context_length: int,
    requests_per_minute: int = 300,
) -> list[tuple[str, str]]:
    """Generate from OpenAI Completion API.

    Args:
        prompts: list of prompts
        temperature: Temperature to use.
        max_tokens: Maximum number of tokens to generate.
        top_p: Top p to use.
        context_length: Length of context to use.
        requests_per_minute: Number of requests per minute to allow.

    Returns:
        List of generated responses.
    """
    if "OPENAI_API_KEY" not in os.environ:
        raise ValueError(
            "OPENAI_API_KEY environment variable must be set when using OpenAI API."
        )
    client = AsyncOpenAI(
        api_key=os.environ["OPENAI_API_KEY"],
        base_url=os.environ.get("OPENAI_API_BASE", ""),
    )

    limiter = aiolimiter.AsyncLimiter(requests_per_minute)
    async_responses = [
        _throttled_openai_completion_acreate(
            client=client,
            model=engine,
            prompt=prompt,
            temperature=temperature,
            max_tokens=max_tokens,
            top_p=top_p,
            limiter=limiter,
        )
        for prompt in prompts
    ]
    responses = await tqdm_asyncio.gather(*async_responses)
    results: list[tuple[str, str]] = []
    for x in responses:
        try:
            results.append((x.choices[0].text, ""))
        except Exception:
            # Fallback for mock/dict-like responses
            results.append((x.get("choices", [{}])[0].get("text", ""), ""))
    return results


@retry_with_exponential_backoff
def generate_from_openai_completion(
    prompt: str,
    engine: str,
    temperature: float,
    max_tokens: int,
    top_p: float,
    context_length: int,
    stop_token: str | None = None,
) -> tuple[str, str]:
    if "OPENAI_API_KEY" not in os.environ:
        raise ValueError(
            "OPENAI_API_KEY environment variable must be set when using OpenAI API."
        )
    client = OpenAI(
        api_key=os.environ["OPENAI_API_KEY"],
        base_url=os.environ.get("OPENAI_API_BASE", ""),
    )
    response = client.completions.create(
        prompt=prompt,
        model=engine,
        temperature=temperature,
        max_tokens=max_tokens,
        top_p=top_p,
        stop=[stop_token] if stop_token else None,
    )
    answer: str = response["choices"][0]["text"]
    # not used, add "" as a placeholder
    return answer, ""


async def _throttled_openai_chat_completion_acreate(
    client: AsyncOpenAI,
    model: str,
    messages: list[dict[str, str]],
    temperature: float,
    max_tokens: int,
    top_p: float,
    limiter: aiolimiter.AsyncLimiter,
) -> dict[str, Any]:
    async with limiter:
        for _ in range(3):
            try:
                return await client.chat.completions.create(
                    model=model,
                    messages=messages,
                    temperature=temperature,
                    max_tokens=max_tokens,
                    top_p=top_p,
                )
            except openai.RateLimitError:
                logging.warning(
                    "OpenAI API rate limit exceeded. Sleeping for 10 seconds."
                )
                await asyncio.sleep(10)
            except asyncio.exceptions.TimeoutError:
                logging.warning("OpenAI API timeout. Sleeping for 10 seconds.")
                await asyncio.sleep(10)
            except openai.APIError as e:
                logging.warning(f"OpenAI API error: {e}")
                break
        return {"choices": [{"message": {"content": ""}}]}


async def agenerate_from_openai_chat_completion(
    messages_list: list[list[dict[str, str]]],
    engine: str,
    temperature: float,
    max_tokens: int,
    top_p: float,
    context_length: int,
    requests_per_minute: int = 300,
) -> list[tuple[str, str]]:
    """Generate from OpenAI Chat Completion API.

    Args:
        messages_list: list of message list
        temperature: Temperature to use.
        max_tokens: Maximum number of tokens to generate.
        top_p: Top p to use.
        context_length: Length of context to use.
        requests_per_minute: Number of requests per minute to allow.

    Returns:
        List of generated responses.
    """
    if "OPENAI_API_KEY" not in os.environ:
        raise ValueError(
            "OPENAI_API_KEY environment variable must be set when using OpenAI API."
        )
    client = AsyncOpenAI(
        api_key=os.environ["OPENAI_API_KEY"],
        base_url=os.environ.get("OPENAI_API_BASE", ""),
    )

    limiter = aiolimiter.AsyncLimiter(requests_per_minute)
    async_responses = [
        _throttled_openai_chat_completion_acreate(
            client=client,
            model=engine,
            messages=message,
            temperature=temperature,
            max_tokens=max_tokens,
            top_p=top_p,
            limiter=limiter,
        )
        for message in messages_list
    ]
    responses = await tqdm_asyncio.gather(*async_responses)
    results: list[tuple[str, str]] = []
    for x in responses:
        try:
            msg = x.choices[0].message
            content = getattr(msg, "content", "")
            reasoning = getattr(msg, "reasoning", "")
            results.append((content, reasoning))
        except Exception:
            # Fallback for mock/dict-like responses
            msg = x.get("choices", [{}])[0].get("message", {})
            content = msg.get("content", "")
            reasoning = msg.get("reasoning", "")
            results.append((content, reasoning))
    return results


@retry_with_exponential_backoff
def generate_from_openai_chat_completion(
    messages: list[dict[str, str]],
    model: str,
    temperature: float,
    max_tokens: int,
    top_p: float,
    context_length: int,
    stop_token: str | None = None,
    tools_enabled: bool = True,
    tool_choice: str = "auto",
    allowed_tool_names: list[str] | None = None,
) -> tuple[str, list[dict[str, Any]], str]:
    if "OPENAI_API_KEY" not in os.environ:
        raise ValueError(
            "OPENAI_API_KEY environment variable must be set when using OpenAI API."
        )
    client = OpenAI(
        api_key=os.environ["OPENAI_API_KEY"],
        base_url=os.environ.get("OPENAI_API_BASE", ""),
    )

    # Prepare tool registry (initialized with the model name and allowed tool names)
    registry = BuiltinToolRegistry(
        model_name=model,
        allowed_tool_names=allowed_tool_names,
        planner_temperature=temperature,
        planner_max_tokens=max_tokens,
        planner_top_p=top_p,
    )

    # Copy messages to avoid mutating caller's list
    messages = list(messages)
    # TODO:rm the debug
    # messages[-1]["content"] += "\nplease call a function first"

    # Convert chat-style messages to Responses API input format
    def _to_responses_input(
        msgs: list[dict[str, str]]
    ) -> list[dict[str, Any]]:
        items: list[dict[str, Any]] = []
        for m in msgs:
            role = m.get("role", "user")
            text = str(m.get("content", ""))
            block_type = (
                "input_text"
                if role in ("system", "user", "developer")
                else "output_text"
            )
            items.append(
                {
                    "role": role,
                    "content": [{"type": block_type, "text": text}],
                }
            )
        return items

    # Tools are provided directly by the registry in Responses-compatible format

    payload_input = _to_responses_input(messages)
    payload_tools = registry.list_tools_modern() if tools_enabled else None

    # First attempt: include tools if enabled; otherwise plain chat
    response = client.responses.create(
        model=model,
        input=payload_input,
        tools=payload_tools,
        temperature=temperature,
        top_p=top_p,
        max_output_tokens=max_tokens,
    )

    # Parse content and potential tool calls from Responses API
    def _safe_to_dict(obj: Any) -> dict[str, Any]:
        if hasattr(obj, "to_dict"):
            try:
                return obj.to_dict()
            except Exception:
                pass
        if hasattr(obj, "to_json"):
            try:
                import json as _json

                return _json.loads(obj.to_json())
            except Exception:
                pass
        if isinstance(obj, dict):
            return obj
        return {}

    def _extract_from_response(
        resp: Any,
    ) -> tuple[str, list[dict[str, Any]], str]:
        content_parts: list[str] = []
        calls: list[dict[str, Any]] = []
        reasoning_text: str = ""
        # Try modern Responses fields
        outputs = getattr(resp, "output", None)
        if outputs:
            for item in outputs:
                d = _safe_to_dict(item)
                itype = d.get("type")
                if itype == "reasoning":
                    for item in d.get("summary", []):
                        reasoning_text += item.get("text", "")
                        reasoning_text += "\n"
                elif itype == "message":
                    blocks = d.get("content", [])
                    for b in blocks:
                        bt = b.get("type")
                        if bt == "text" or bt == "output_text":
                            txt = b.get("text", "")
                            if isinstance(txt, str):
                                content_parts.append(txt)
                        else:
                            raise ValueError(f"Unknown block type: {bt}")

                elif itype == "function_call" or itype == "tool_call":
                    calls.append(
                        {
                            "id": d.get("id", ""),
                            "name": d.get("name", ""),
                            "arguments": d.get("arguments", {}),
                        }
                    )
            # Also check top-level convenience text if no blocks captured
            try:
                ot = getattr(resp, "output_text", "")
                if isinstance(ot, str) and ot:
                    content_parts.append(ot)
            except Exception:
                pass
        # Fallback to choices/message shape, if present
        else:
            try:
                msg = response.choices[0].message  # type: ignore[attr-defined]
                content_parts.append(getattr(msg, "content", "") or "")
                tc_list = getattr(msg, "tool_calls", None) or []
                for tc in tc_list:
                    fn = getattr(tc, "function", None)
                    calls.append(
                        {
                            "id": getattr(tc, "id", ""),
                            "name": getattr(fn, "name", "") if fn else "",
                            "arguments": getattr(fn, "arguments", "")
                            if fn
                            else "",
                        }
                    )
                r = getattr(msg, "reasoning", "")
                if isinstance(r, str):
                    reasoning_text = r
            except Exception:
                pass
        return ("\n".join(content_parts).strip(), calls, reasoning_text)

    (
        assistant_content,
        tool_calls,
        assistant_reasoning,
    ) = _extract_from_response(response)
    tool_call_records: list[dict[str, Any]] = []

    if tools_enabled and tool_calls:
        # Build assistant function_call items and tool outputs in Responses format
        follow_up_items: list[dict[str, Any]] = response.output  # []

        for tc in tool_calls:
            name = tc.get("name", "")
            call_id = tc.get("id", "") or name
            args = tc.get("arguments", {})

            # Execute the tool and provide its output
            result = registry.execute(name=name, arguments=args)

            tool_call_records.append(
                {
                    "id": call_id,
                    "name": name,
                    "arguments": args,
                    "output": result,
                    "mode": "tools",
                }
            )

            follow_up_items.append(
                {
                    "type": "function_call_output",
                    "call_id": call_id,
                    "output": result,
                }
            )

        # Follow-up: call Responses API again with updated conversation
        response = client.responses.create(
            model=model,
            input=payload_input + follow_up_items,
            tools=registry.list_tools_modern(),
            temperature=temperature,
            top_p=top_p,
            max_output_tokens=max_tokens,
        )
    else:
        # Legacy function_call fallback support is skipped for Responses API.
        pass

    # Extract final answer and reasoning from Responses API
    final_content, _, final_reasoning = _extract_from_response(response)
    answer: str = final_content
    reasoning: str = final_reasoning
    if answer == "":
        reasoning = final_reasoning
    return answer, tool_call_records, reasoning


@retry_with_exponential_backoff
# debug only
def fake_generate_from_openai_chat_completion(
    messages: list[dict[str, str]],
    model: str,
    temperature: float,
    max_tokens: int,
    top_p: float,
    context_length: int,
    stop_token: str | None = None,
) -> tuple[str, str]:
    # Debug-only stub: does not call OpenAI and does not require API keys.
    answer = "Let's think step-by-step. This page shows a list of links and buttons. There is a search box with the label 'Search query'. I will click on the search box to type the query. So the action I will perform is \"click [60]\"."
    return answer, ""
