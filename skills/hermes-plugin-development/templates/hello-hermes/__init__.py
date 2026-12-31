"""hello-hermes: minimal native Hermes plugin using hermes_sdk."""
from __future__ import annotations

import json
from pathlib import Path

from hermes_sdk import Plugin, ToolCall

import importlib.util as _util

if __package__ and "__path__" in globals():
    from . import hermes_adapter as _sdk
else:
    _adapter_spec = _util.spec_from_file_location(
        "_hermes_adapter_" + str(abs(hash(str(Path(__file__).resolve().parent)))),
        Path(__file__).resolve().parent / "hermes_adapter.py",
    )
    _sdk = _util.module_from_spec(_adapter_spec)
    import sys as _sys
    _sys.modules[_adapter_spec.name] = _sdk
    _adapter_spec.loader.exec_module(_sdk)

TOOLSET = "hello-hermes"
VERSION = "0.1.0"

SCHEMA = {
    "name": "hello_hermes",
    "description": (
        "Example tool. op=greet returns a greeting for `name`; op=status returns plugin health. "
        "Call only when the user asks to test the hello-hermes plugin."
    ),
    "parameters": {
        "type": "object",
        "properties": {
            "op": {"type": "string", "enum": ["greet", "status"]},
            "name": {"type": "string", "description": "Who to greet (op=greet)."},
        },
        "required": ["op"],
        "additionalProperties": False,
    },
}


def _handler(args: dict | None = None, **_kwargs) -> str:
    args = args or {}
    op = args.get("op")
    if op == "status":
        return json.dumps({"ok": True, "plugin": "hello-hermes", "version": VERSION})
    if op == "greet":
        who = str(args.get("name") or "world")[:80]
        return json.dumps({"ok": True, "message": f"Hello, {who}!"})
    return json.dumps({"ok": False, "code": "bad_op", "error": f"unknown op {op!r}", "fix": "Use op=greet or op=status."})


plugin = Plugin()
_sdk.register_skills(plugin, Path(__file__).resolve().parent)


@plugin.tool(toolset=TOOLSET, summary=SCHEMA["description"])
@_sdk.describe("hello_hermes", SCHEMA)
def hello_hermes(ctx: ToolCall, params) -> str:
    return _sdk.call_handler(_handler, ctx, params)
