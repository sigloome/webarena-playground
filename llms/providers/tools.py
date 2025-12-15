from __future__ import annotations

import datetime
import json
import os
import re
from typing import Any, Callable, Dict, List, Optional

from openai import OpenAI


class BuiltinToolRegistry:
    """
    Central registry for built-in agent tools and executors.

    Provides OpenAI-compatible tool/function specs and executes calls
    from tool/function call payloads.
    """

    def __init__(
        self,
        allowed_tool_names: Optional[List[str]] = None,
        model_name: Optional[str] = None,
        planner_temperature: Optional[float] = None,
        planner_max_tokens: Optional[int] = None,
        planner_top_p: Optional[float] = None,
    ) -> None:
        # Available executors
        self._executors: Dict[str, Callable[[Dict[str, Any]], str]] = {
            "get_current_date": self._exec_get_current_date,
            "nav_planner": self._exec_nav_planner,
            "form_filler": self._exec_form_filler,
        }
        # Available specs (modern tools API)
        self._specs_modern: Dict[str, Dict[str, Any]] = {
            "get_current_date": {
                "type": "function",
                "name": "get_current_date",
                "description": "Return today's date in ISO format (YYYY-MM-DD).",
                "parameters": {
                    "type": "object",
                    "properties": {},
                    "required": [],
                    "additionalProperties": False,
                },
                "strict": True,
            },
            "nav_planner": {
                "type": "function",
                "name": "nav_planner",
                "description": (
                    "Suggest a navigation path based on the admin navigation bar and objective. "
                    "Returns a JSON object with 'path', 'rationale', 'alternatives', and optional 'fallback'."
                ),
                "parameters": {
                    "type": "object",
                    "properties": {
                        "objective": {
                            "type": "string",
                            "description": "User objective or target page/item (e.g., 'Open Orders page').",
                        },
                        "exclude_paths": {
                            "type": "array",
                            "items": {"type": "string"},
                            "description": (
                                "Paths already explored and failed (e.g., 'Sales -> Orders')."
                            ),
                            "default": [],
                        },
                        "nav_bar_override": {
                            "type": ["string", "null"],
                            "description": "Optional nav bar text to override the default mapping. Accepts null.",
                            "default": None,
                        },
                        "max_suggestions": {
                            "type": "integer",
                            "description": "Max number of alternative paths to include.",
                            "default": 3,
                        },
                    },
                    "required": [
                        "objective",
                        "exclude_paths",
                        "nav_bar_override",
                        "max_suggestions",
                    ],
                    "additionalProperties": False,
                },
                "strict": True,
            },
            "form_filler": {
                "type": "function",
                "name": "form_filler",
                "description": (
                    "Suggest how to fill out a web form based on the objective and the observation. "
                    "Accepts the full accessibility-tree OBSERVATION, determines whether any form is relevant to the objective, "
                    "extracts the form(s), and returns methods to fill and submit. "
                    "Typical observation includes groups, labels, inputs, buttons (e.g., a 'Filter' group with 'Period' combobox and 'From'/'To' textboxes), "
                    "or a table with headers (ID, Created, Status, ...) followed by a filter row containing comboboxes, textboxes, and date pickers. "
                    "Detection is flexible: treat any cluster of interactive controls (textbox, combobox, checkbox, radio, slider, textarea, button), "
                    "single search bars, toolbar filters, dialog-based inputs, or wizard steps as potential forms even if no explicit 'form' element exists."
                ),
                "parameters": {
                    "type": "object",
                    "properties": {
                        "objective": {
                            "type": "string",
                            "description": "User objective or goal for using the form.",
                        },
                        "observation": {
                            "type": "string",
                            "description": (
                                "Full accessibility-tree OBSERVATION text, not a partial form-only extract."
                            ),
                        },
                        "previous_tries": {
                            "type": "array",
                            "items": {"type": "string"},
                            "description": (
                                "Descriptions of prior attempts (field/value or submit method) that failed based on current observation."
                            ),
                            "default": [],
                        },
                    },
                    "required": ["objective", "observation", "previous_tries"],
                    "additionalProperties": False,
                },
                "strict": True,
            },
        }
        # Available specs (legacy functions API)
        self._specs_legacy: Dict[str, Dict[str, Any]] = {
            "get_current_date": {
                "name": "get_current_date",
                "description": "Return today's date in ISO format (YYYY-MM-DD).",
                "parameters": {
                    "type": "object",
                    "properties": {},
                    "required": [],
                },
            },
            "nav_planner": {
                "name": "nav_planner",
                "description": (
                    "Suggest a navigation path based on the admin navigation bar and objective. "
                    "Returns a JSON object with 'path', 'rationale', 'alternatives', and optional 'fallback'."
                ),
                "parameters": {
                    "type": "object",
                    "properties": {
                        "objective": {"type": "string"},
                        "exclude_paths": {
                            "type": "array",
                            "items": {"type": "string"},
                        },
                        "nav_bar_override": {"type": ["string", "null"]},
                        "max_suggestions": {"type": "integer", "default": 3},
                    },
                    "required": [
                        "objective",
                        "exclude_paths",
                        "nav_bar_override",
                        "max_suggestions",
                    ],
                    "additionalProperties": False,
                },
            },
            "form_filler": {
                "name": "form_filler",
                "description": (
                    "Suggest how to fill out a web form based on the objective and the observation. "
                    "Accepts the full accessibility-tree OBSERVATION, determines whether any form is relevant to the objective, "
                    "extracts the form(s), and returns methods to fill and submit. "
                    "Typical observation includes groups, labels, inputs, buttons (e.g., a 'Filter' group with 'Period' combobox and 'From'/'To' textboxes), "
                    "or a table with headers (ID, Created, Status, ...) followed by a filter row containing comboboxes, textboxes, and date pickers. "
                    "Detection is flexible: treat any cluster of interactive controls (textbox, combobox, checkbox, radio, slider, textarea, button), "
                    "single search bars, toolbar filters, dialog-based inputs, or wizard steps as potential forms even if no explicit 'form' element exists."
                ),
                "parameters": {
                    "type": "object",
                    "properties": {
                        "objective": {"type": "string"},
                        "observation": {"type": "string"},
                        "previous_tries": {
                            "type": "array",
                            "items": {"type": "string"},
                            "description": "Prior failed attempts to fill/submit, used to avoid repeats.",
                            "default": [],
                        },
                    },
                    "required": ["objective", "observation", "previous_tries"],
                    "additionalProperties": False,
                },
            },
        }
        self._allowed: Optional[List[str]] = allowed_tool_names
        self._model_name: Optional[str] = model_name
        self._planner_temperature: Optional[float] = planner_temperature
        self._planner_max_tokens: Optional[int] = planner_max_tokens
        self._planner_top_p: Optional[float] = planner_top_p

    # ---- Public API (Specs) ----
    def list_tools_modern(self) -> List[Dict[str, Any]]:
        """Return tool specs for the modern OpenAI `tools` API."""
        names = self._allowed or list(self._specs_modern.keys())
        return [
            self._specs_modern[n] for n in names if n in self._specs_modern
        ]

    def list_functions_legacy(self) -> List[Dict[str, Any]]:
        """Return function specs for the legacy OpenAI `functions` API."""
        names = self._allowed or list(self._specs_legacy.keys())
        return [
            self._specs_legacy[n] for n in names if n in self._specs_legacy
        ]

    # ---- Public API (Execution) ----
    def execute(
        self, name: str, arguments: str | Dict[str, Any] | None = None
    ) -> str:
        """Execute a tool/function by name with JSON arguments.

        Arguments may be a JSON string or a pre-parsed dict.
        Returns a string content suitable for `tool`/`function` role messages.
        """
        if name not in self._executors.keys() or (
            self._allowed and name not in self._allowed
        ):
            return f"Unsupported tool: {name}"

        args_dict: Dict[str, Any]
        if isinstance(arguments, str) and arguments.strip():
            try:
                args_dict = json.loads(arguments)
            except Exception:
                args_dict = {}
        elif isinstance(arguments, dict):
            args_dict = arguments
        else:
            args_dict = {}

        return self._executors[name](args_dict)

    # ---- Executors ----
    def _exec_get_current_date(self, _: Dict[str, Any]) -> str:
        # Use UTC date for consistency across environments.
        return datetime.datetime.now(datetime.timezone.utc).strftime(
            "%Y-%m-%d"
        )

    # ---- Form Filler Tool ----
    def _exec_form_filler(self, args: Dict[str, Any]) -> str:
        objective = str(args.get("objective", "")).strip()
        observation = str(args.get("observation", "")).strip()
        prev_raw = args.get("previous_tries") or []
        if isinstance(prev_raw, list):
            previous_tries = [str(x) for x in prev_raw if str(x).strip()]
        else:
            previous_tries = [str(prev_raw)] if str(prev_raw).strip() else []

        sys_msg = (
            "You are a form-filling sub-agent. Your job is to advise a browser automation agent how to fill out "
            "a form to achieve the objective. You will be given the full accessibility-tree OBSERVATION. "
            "First determine whether there is any form relevant to the objective. If yes, extract the form(s) and propose how to fill and submit.\n\n"
            "Examples of form structure (anonymized):\n"
            "- Group 'Filter' with fields: StaticText 'Period'; combobox 'Period'; StaticText 'From'; textbox 'From *'; "
            "StaticText 'To'; textbox 'To *'; StaticText 'Empty Rows'; combobox 'Empty Rows'.\n"
            "- Table with column headers: ID; Created; Status; Title; Nickname; Review; Visibility; Type; Product; SKU; Action. "
            "Below, a filter row contains inputs such as comboboxes, textboxes, and date pickers (e.g., From/To textboxes with calendar buttons). "
            "Numeric ids and internal references may be omitted.\n\n"
            "Case Example A (OBSERVATION excerpt + objective):\n"
            "OBSERVATION:\n[1348] table ''\n\t[2225] row ''\n\t\t[2227] columnheader 'ID' required: False\n\t\t[2228] columnheader 'Created' required: False\n\t\t[2229] columnheader 'Status' required: False\n\t[1350] row ''\n\t\t[1354] textbox 'From' required: False\n\t\t[1356] textbox 'To' required: False\n\t\t[2565] textbox '' required: False\nURL: `http://admin.example.com/reviews`\nOBJECTIVE: Filter reviews created in February 2010\nPREVIOUS ACTION: None\n\n"
            "Expected Result (JSON, following the workflow):\n"
            '{\n  "detection": {"form_related": true, "rationale": "Filter row beneath headers exposes \'From\'/\'To\' date inputs for filtering"},\n  "extracted_forms": [{\n    "summary": "Table filter row with date and text inputs",\n    "fields": [\n      {"ref": "[1354]", "label": "From", "type": "textbox", "required": false, "options": []},\n      {"ref": "[1356]", "label": "To", "type": "textbox", "required": false, "options": []},\n      {"ref": "[2565]", "label": "", "type": "textbox", "required": false, "options": []}\n    ],\n    "submit_refs": []\n  }],\n  "chosen_form_index": 0,\n  "fills": [\n    {"field_ref": "[1354]", "value": "2/01/10", "leave_empty": false, "rationale": "Start of February 2010 using M/DD/YY"},\n    {"field_ref": "[1356]", "value": "2/28/10", "leave_empty": false, "rationale": "End of February 2010 using M/DD/YY"}\n  ],\n  "submit": {"method": "press_enter", "target_ref": ""},\n  "checks_after_submit": ["Table rows update or reflect date range", "Presence of results count or filter chips"],\n  "notes": ["If a calendar button exists, textual date input may still work"],\n  "retry_strategy": ["Try inclusive/exclusive date boundaries", "Add keyword in the empty textbox to narrow results"]\n}\n\n'
            "Case Example B (OBSERVATION excerpt + objective):\n"
            "OBSERVATION:\n[2880] group 'Filter'\n\t[2947] combobox 'Period' hasPopup: menu expanded: False\n\t[2950] textbox 'From *' required: False\n\t[2953] textbox 'To *' required: False\n\t[2957] combobox 'Empty Rows' hasPopup: menu expanded: False\nURL: `http://admin.example.com/reports`\nOBJECTIVE: Show the report for last week\nPREVIOUS ACTION: None\n\n"
            "Expected Result (JSON, following the workflow):\n"
            '{\n  "detection": {"form_related": true, "rationale": "\'Filter\' group includes date and period inputs relevant to time-bounded reports"},\n  "extracted_forms": [{\n    "summary": "Filter group with period and date range",\n    "fields": [\n      {"ref": "[2947]", "label": "Period", "type": "combobox", "required": false, "options": []},\n      {"ref": "[2950]", "label": "From *", "type": "textbox", "required": false, "options": []},\n      {"ref": "[2953]", "label": "To *", "type": "textbox", "required": false, "options": []},\n      {"ref": "[2957]", "label": "Empty Rows", "type": "combobox", "required": false, "options": []}\n    ],\n    "submit_refs": []\n  }],\n  "chosen_form_index": 0,\n  "fills": [\n    {"field_ref": "[2950]", "value": "2/07/10", "leave_empty": false, "rationale": "Start date for last week using M/DD/YY"},\n    {"field_ref": "[2953]", "value": "2/13/10", "leave_empty": false, "rationale": "End date for last week using M/DD/YY"}\n  ],\n  "submit": {"method": "press_enter", "target_ref": ""},\n  "checks_after_submit": ["Report results reflect selected period", "Presence of totals or charts"],\n  "notes": ["If a \'Period\' preset exists, prefer it over manual dates"],\n  "retry_strategy": ["Adjust dates to align with reporting week definitions", "Toggle \'Empty Rows\' to exclude blanks"]\n}\n\n'
            "Workflow:\n"
            "1) Detection: Decide if one or more forms in OBSERVATION are relevant to the objective.\n"
            "2) Extraction: For each relevant form, extract a concise structure (ids/labels/types/required/options/buttons).\n"
            "3) Filling Plan: Choose the best form, propose values, submission method, and post-submit checks. Order multiple forms if needed.\n\n"
            "Flexible detection guidelines:\n"
            "- Do not require explicit <form> tags or ARIA 'form' roles; infer forms from context.\n"
            "- Treat clusters of interactive controls (textbox, combobox, listbox, checkbox, radio, slider, textarea, button) as potential forms.\n"
            "- Consider single search bars, toolbar filters above tables, side-panel filters, dialog modals, and wizard steps as forms if aligned with the objective.\n"
            "- Accept missing/ambiguous labels; use nearby headings, StaticText, or column headers to infer purpose.\n"
            "- Detect hidden/expandable inputs (hasPopup, expanded False) as part of a form when relevant.\n"
            "- Multiple forms may co-exist; list all and choose the best starting point.\n\n"
            "Filling guidelines:\n"
            "- Prioritize interacting with controls such as checkbox, combobox, textbox and similar inputs when proposing fill plans.\n\n"
            "Output requirements:\n"
            "- Respond with a SINGLE JSON object only.\n"
            "- Use these keys exactly: detection, extracted_forms, chosen_form_index, form_plans, fills, submit, checks_after_submit, notes.\n"
            "- detection: object {form_related: boolean, rationale}.\n"
            "- extracted_forms: array of objects {summary, fields: [{ref,label,type,required,options}], submit_refs: [strings]}.\n"
            "- chosen_form_index: integer index into extracted_forms to act on first (or -1 if none).\n"
            "- form_plans: array where each item corresponds to an extracted form and includes {fills, submit, checks_after_submit, notes}.\n"
            "- fills: array of objects {field_ref, value, leave_empty, rationale}. field_ref should include element id if present, otherwise label/name.\n"
            "- submit: object {method: 'press_enter'|'click', target_ref}.\n"
            "- checks_after_submit: array of strings describing what the main agent should look for next.\n"
            "- notes: array of strings with pitfalls (formats, required fields, etc.).\n"
            "Do NOT include extra text outside the JSON."
        )
        prev_block = "\n".join(previous_tries)
        user_msg = f"OBJECTIVE: {objective}\nOBSERVATION:\n{observation}\nPREVIOUS_TRIES:\n{prev_block}\n"

        model = (
            self._model_name
            or os.environ.get("OPENAI_FORM_FILLER_MODEL")
            or os.environ.get("OPENAI_PLANNER_MODEL")
            or os.environ.get("OPENAI_MODEL")
            or "gpt-4o-mini"
        )

        if "OPENAI_API_KEY" not in os.environ:
            raise ValueError(
                "OPENAI_API_KEY environment variable must be set when using OpenAI API."
            )
        client = OpenAI(
            api_key=os.environ["OPENAI_API_KEY"],
            base_url=os.environ.get("OPENAI_API_BASE", ""),
        )

        response = client.responses.create(
            model=model,
            input=[
                {
                    "role": "system",
                    "content": [{"type": "input_text", "text": sys_msg}],
                },
                {
                    "role": "user",
                    "content": [{"type": "input_text", "text": user_msg}],
                },
            ],
            temperature=(
                self._planner_temperature
                if self._planner_temperature is not None
                else 0.1
            ),
            top_p=(
                self._planner_top_p if self._planner_top_p is not None else 0.9
            ),
            max_output_tokens=(
                self._planner_max_tokens
                if self._planner_max_tokens is not None
                else 384
            ),
        )

        content_text = getattr(response, "output_text", "") or ""
        if not content_text:
            outputs = getattr(response, "output", None)
            if outputs:
                parts: List[str] = []
                for item in outputs:
                    d = {}
                    if hasattr(item, "to_dict"):
                        try:
                            d = item.to_dict()
                        except Exception:
                            d = {}
                    elif isinstance(item, dict):
                        d = item
                    if d.get("type") == "message":
                        for b in d.get("content", []):
                            bt = b.get("type")
                            if bt in ("text", "output_text"):
                                t = b.get("text", "")
                                if isinstance(t, str) and t:
                                    parts.append(t)
                content_text = "\n".join(parts).strip()

        try:
            parsed = json.loads(content_text) if content_text else {}
        except Exception:
            parsed = {}
        return json.dumps(parsed, ensure_ascii=False)

    _DEFAULT_NAV_BAR_TEXT = (
        "- Dashboard\n"
        "- Sales\n"
        "  - Orders; Invoices; Shipments; Credit Memos; Billing Agreements; Transactions; Braintree Virtual Terminal\n"
        "- Catalog\n"
        "  - Products; Categories\n"
        "- Customers\n"
        "  - All Customers; Now Online; Login as Customer Log; Customer Groups\n"
        "- Marketing\n"
        "  - Catalog Price Rule; Cart Price Rules; Email Templates; Newsletter Templates; Newsletter Queue; Newsletter Subscribers; URL Rewrites; Search Terms; Search Synonyms; Site Map; All Reviews; Pending Reviews\n"
        "- Content\n"
        "  - Pages; Blocks; Widgets; Templates; Media Gallery; Configuration; Themes; Schedule\n"
        "- Reports\n"
        "  - Products in Cart; Search Terms; Abandoned Carts; Newsletter Problem Reports; By Customers; By Products; Orders; Tax; Invoiced; Shipping; Refunds; Coupons; PayPal Settlement; Braintree Settlement; Order Total; Order Count; New; Views; Bestsellers; Low Stock; Ordered; Downloads; Refresh Statistics; Advanced Reporting; BI Essentials\n"
        "- Stores\n"
        "  - All Stores; Configuration; Terms and Conditions; Order Status; Sources; Stocks; Tax Rules; Tax Zones and Rates; Currency Rates; Currency Symbols; Product; Attribute Set; Rating\n"
        "- System\n"
        "  - Import; Export; Import/Export Tax Rates; Import History; Integrations; Cache Management; Index Management; All Users; Locked Users; User Roles; Bulk Actions; Notifications; Custom Variables; Manage Encryption Key\n"
    )

    def _exec_nav_planner(self, args: Dict[str, Any]) -> str:
        objective = str(args.get("objective", "")).strip()
        exclude_paths = args.get("exclude_paths") or []
        if not isinstance(exclude_paths, list):
            exclude_paths = [str(exclude_paths)]
        nav_bar_raw = args.get("nav_bar_override", "")
        if nav_bar_raw is None:
            nav_bar_override = ""
        elif isinstance(nav_bar_raw, str):
            nav_bar_override = nav_bar_raw.strip()
        else:
            try:
                nav_bar_override = str(nav_bar_raw).strip()
            except Exception:
                nav_bar_override = ""
        max_suggestions = args.get("max_suggestions", 3)
        try:
            max_suggestions = int(max_suggestions)
        except Exception:
            max_suggestions = 3

        nav_bar_text = nav_bar_override or self._DEFAULT_NAV_BAR_TEXT

        # Sub-agent prompt: require strict JSON output to simplify consumption
        sys_msg = (
            "You are a navigation planner. Given an objective and an admin navigation bar, "
            "choose the best path to reach the likely page. The navigation bar is a hierarchical text map: "
            "top-level sections are lines starting with '- ' (e.g., '- Sales'); items under a section appear on indented "
            "lines starting with '  - ' and are separated by semicolons. Some sections may include labeled sub-sections "
            "in the form 'Subsection: item1; item2'. When returning a path, use the arrow notation "
            "'Section -> [Subsection ->] Page' using exact labels from the nav bar. Prefer direct pages under a section "
            "when available; include sub-section labels only if explicitly present. If multiple plausible paths exist, "
            "list them in 'alternatives'. Exclude any paths listed in EXCLUDE PATHS. Respond with a SINGLE JSON object only, "
            "containing keys: path (string, e.g., 'Sales -> Orders'), rationale (string), alternatives (array of strings, "
            "up to max_suggestions), excluded_considered (array of strings), fallback (string, 'none' or 'search'). Do NOT "
            "include extra text."
        )
        user_msg = (
            f"OBJECTIVE: {objective}\n"
            f"NAVIGATION BAR:\n{nav_bar_text}\n"
            f"EXCLUDE PATHS:\n"
            + "; ".join([str(p) for p in exclude_paths if p])
        )
        # Choose model: prefer registry-provided model_name, then environment fallbacks
        model = (
            self._model_name
            or os.environ.get("OPENAI_PLANNER_MODEL")
            or os.environ.get("OPENAI_MODEL")
            or "gpt-4o-mini"
        )

        # Call OpenAI Responses API (no heuristic fallback)
        if "OPENAI_API_KEY" not in os.environ:
            raise ValueError(
                "OPENAI_API_KEY environment variable must be set when using OpenAI API."
            )
        client = OpenAI(
            api_key=os.environ["OPENAI_API_KEY"],
            base_url=os.environ.get("OPENAI_API_BASE", ""),
        )

        response = client.responses.create(
            model=model,
            input=[
                {
                    "role": "system",
                    "content": [{"type": "input_text", "text": sys_msg}],
                },
                {
                    "role": "user",
                    "content": [{"type": "input_text", "text": user_msg}],
                },
            ],
            temperature=(
                self._planner_temperature
                if self._planner_temperature is not None
                else 0.1
            ),
            top_p=(
                self._planner_top_p if self._planner_top_p is not None else 0.9
            ),
            max_output_tokens=(
                self._planner_max_tokens
                if self._planner_max_tokens is not None
                else 256
            ),
        )

        # Extract text content from Responses API
        def _safe_to_dict(obj: Any) -> Dict[str, Any]:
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

        content_text = getattr(response, "output_text", "") or ""
        if not content_text:
            outputs = getattr(response, "output", None)
            if outputs:
                parts: List[str] = []
                for item in outputs:
                    d = _safe_to_dict(item)
                    if d.get("type") == "message":
                        for b in d.get("content", []):
                            bt = b.get("type")
                            if bt in ("text", "output_text"):
                                t = b.get("text", "")
                                if isinstance(t, str) and t:
                                    parts.append(t)
                content_text = "\n".join(parts).strip()

        # Ensure JSON output; if parsing fails, return an empty JSON object
        try:
            parsed = json.loads(content_text) if content_text else {}
        except Exception:
            parsed = {}
        return json.dumps(parsed, ensure_ascii=False)
