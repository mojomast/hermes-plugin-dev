"""Runs the plugin offline with the Hermes SDK test host."""
from __future__ import annotations

import importlib.util
import sys
import json
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]


def _load_plugin():
    spec = importlib.util.spec_from_file_location("hello_hermes_plugin", ROOT / "__init__.py")
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


def _manifest():
    return yaml.safe_load((ROOT / "plugin.yaml").read_text(encoding="utf-8"))


def test_registered_tools_match_manifest():
    module = _load_plugin()
    assert not hasattr(module, "register")
    declared = module.plugin.declarations()
    assert sorted(declared["provides_tools"]) == sorted(_manifest()["provides_tools"])
    assert sorted(declared["provides_hooks"]) == sorted(_manifest().get("provides_hooks") or [])
    assert "hello-hermes" in [item.name for item in module.plugin.extensions]


def test_handler_ops():
    from hermes_sdk.testing import TestHost

    with TestHost(_load_plugin().plugin) as host:
        def h(args):
            result = host.call_tool("hello_hermes", args)
            assert isinstance(result, str)
            return json.loads(result)
        assert h({"op": "greet", "name": "Ada"}) == {"ok": True, "message": "Hello, Ada!"}
        assert h({"op": "status"})["ok"] is True
        bad = h({"op": "nope"})
        assert bad["ok"] is False and bad["fix"]


def test_manifest_has_no_duplicate_keys():
    class Strict(yaml.SafeLoader):
        pass

    def construct(loader, node, deep=False):
        keys = [loader.construct_object(k, deep=deep) for k, _ in node.value]
        dupes = {k for k in keys if keys.count(k) > 1}
        assert not dupes, f"duplicate keys in plugin.yaml: {dupes}"
        return yaml.SafeLoader.construct_mapping(loader, node, deep)

    Strict.add_constructor(yaml.resolver.BaseResolver.DEFAULT_MAPPING_TAG, construct)
    data = yaml.load((ROOT / "plugin.yaml").read_text(encoding="utf-8"), Loader=Strict)
    assert isinstance(data["version"], str), "quote the version"
