"""hermes-plugin-dev: a Hermes plugin for building Hermes plugins.

Registers the bundled hermes-plugin-development skill and two lean, offline tools.
"""
from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path

from hermes_sdk import CliArgument, CliContext, CliResult, Plugin, ToolCall

_HERE = Path(__file__).resolve().parent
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

TOOLSET = "hermes-plugin-dev"

SCAFFOLD_SCHEMA = {
    "name": "hpd_scaffold",
    "description": "Create a new Hermes plugin from a template that passes validate/doctor. Writes only into target_dir (must be new or empty).",
    "parameters": {
        "type": "object",
        "properties": {
            "target_dir": {"type": "string", "description": "Absolute path of the new plugin folder."},
            "name": {"type": "string", "description": "Plugin id, [a-z0-9_-]."},
        },
        "required": ["target_dir", "name"],
        "additionalProperties": False,
    },
}

CHECK_SCHEMA = {
    "name": "hpd_check",
    "description": "Lint a Hermes plugin offline: strict plugin.yaml, provides_tools vs registered, security preflight, static schema token cost (AST only, never imports the plugin), optional catalog entry.",
    "parameters": {
        "type": "object",
        "properties": {
            "path": {"type": "string", "description": "Plugin directory."},
            "catalog_entry": {"type": "string", "description": "Optional catalog YAML path."},
        },
        "required": ["path"],
        "additionalProperties": False,
    },
}


def _core():
    name = "hermes_plugin_dev_core"
    if name in sys.modules:
        return sys.modules[name]
    spec = importlib.util.spec_from_file_location(name, _HERE / "hpd_core.py")
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


def _scaffold(args: dict | None = None, **_kw) -> str:
    a = args or {}
    return json.dumps(_core().scaffold(str(a.get("target_dir") or ""), str(a.get("name") or "")))


def _cli():
    name = "hermes_plugin_dev_cli"
    if name in sys.modules:
        return sys.modules[name]
    spec = importlib.util.spec_from_file_location(name, _HERE / "hpd_cli.py")
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


def _check(args: dict | None = None, **_kw) -> str:
    """Model-facing lint. Ignores any execute/tokens flag the model invents."""
    a = args or {}
    return json.dumps(_core().check(str(a.get("path") or ""), str(a.get("catalog_entry") or ""), execute=False))


plugin = Plugin()
_sdk.register_skills(plugin, _HERE)


@plugin.tool(toolset=TOOLSET, summary=SCAFFOLD_SCHEMA["description"], emoji="🛠️")
@_sdk.describe("hpd_scaffold", SCAFFOLD_SCHEMA, forward_unknown=True)
def hpd_scaffold(ctx: ToolCall, params) -> str:
    return _sdk.call_handler(_scaffold, ctx, params)


@plugin.tool(toolset=TOOLSET, summary=CHECK_SCHEMA["description"], emoji="🛠️")
@_sdk.describe("hpd_check", CHECK_SCHEMA, forward_unknown=True)
def hpd_check(ctx: ToolCall, params) -> str:
    return _sdk.call_handler(_check, ctx, params)


@plugin.cli_command(
    "hpd check",
    "Lint a Hermes plugin (static by default; --execute imports the plugin)",
    arguments=(
        CliArgument("path", help="Plugin directory"),
        CliArgument("--catalog", default="", help="Optional catalog YAML path"),
        CliArgument("--execute", flag=True, help="Also import the trusted plugin to inspect its declarations"),
    ),
)
def hpd_cli(ctx: CliContext, args) -> CliResult:
    with _sdk.bind(ctx.services):
        result = _core().check(
            str(args.get("path") or ""),
            str(args.get("catalog") or ""),
            execute=bool(args.get("execute", False)),
        )
    return CliResult(json.dumps(result, indent=2, default=str), 0 if result.get("ok") else 1)
