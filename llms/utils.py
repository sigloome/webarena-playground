import argparse
from typing import Any, Dict, List

from llms import (
    generate_from_huggingface_completion,
    generate_from_openai_chat_completion,
    generate_from_openai_completion,
    lm_config,
)

APIInput = str | list[Any] | dict[str, Any]
ToolCallRecord = Dict[str, Any]


def call_llm(
    lm_config: lm_config.LMConfig,
    prompt: APIInput,
) -> tuple[str, List[ToolCallRecord], str]:
    response: str
    tool_calls: List[ToolCallRecord]
    reasoning: str
    if lm_config.provider == "openai":
        if lm_config.mode == "chat":
            assert isinstance(prompt, list)
            # Optional tool configuration via lm_config.gen_config
            tools_enabled = lm_config.gen_config.get("tools_enabled", True)
            tool_choice = lm_config.gen_config.get("tool_choice", "auto")
            allowed_tool_names = lm_config.gen_config.get(
                "allowed_tool_names", None
            )

            (
                response,
                tool_calls,
                reasoning,
            ) = generate_from_openai_chat_completion(
                messages=prompt,
                model=lm_config.model,
                temperature=lm_config.gen_config["temperature"],
                top_p=lm_config.gen_config["top_p"],
                context_length=lm_config.gen_config["context_length"],
                max_tokens=lm_config.gen_config["max_tokens"],
                tools_enabled=tools_enabled,
                tool_choice=tool_choice,
                allowed_tool_names=allowed_tool_names,
            )
        elif lm_config.mode == "completion":
            assert isinstance(prompt, str)
            (response, _) = generate_from_openai_completion(
                prompt=prompt,
                engine=lm_config.model,
                temperature=lm_config.gen_config["temperature"],
                max_tokens=lm_config.gen_config["max_tokens"],
                top_p=lm_config.gen_config["top_p"],
                stop_token=lm_config.gen_config["stop_token"],
            )
            tool_calls = []
            reasoning = ""
        else:
            raise ValueError(
                f"OpenAI models do not support mode {lm_config.mode}"
            )
    elif lm_config.provider == "huggingface":
        assert isinstance(prompt, str)
        response = generate_from_huggingface_completion(
            prompt=prompt,
            model_endpoint=lm_config.gen_config["model_endpoint"],
            temperature=lm_config.gen_config["temperature"],
            top_p=lm_config.gen_config["top_p"],
            stop_sequences=lm_config.gen_config["stop_sequences"],
            max_new_tokens=lm_config.gen_config["max_new_tokens"],
        )
        tool_calls = []
        reasoning = ""
    else:
        raise NotImplementedError(
            f"Provider {lm_config.provider} not implemented"
        )

    return response, tool_calls, reasoning
