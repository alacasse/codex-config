"""Exercise discovery through the installer with a synthetic stdio server."""

from __future__ import annotations

import asyncio
import sys
from pathlib import Path

import pytest

from scripts import install_codex_config, project_actions, project_discovery
from scripts.project_exclude import TARGET


@pytest.fixture
def desktop(tmp_path, monkeypatch):
    home = tmp_path / "home"
    home.mkdir()
    (home / "project").mkdir()
    (home / "alias").symlink_to(home / "project")
    engine = tmp_path / "codex"
    monkeypatch.setattr(project_discovery, "ENGINE", str(engine))
    monkeypatch.setenv("CODEX_THREAD_ID", "parent")
    monkeypatch.setenv("EXPECTED_HOME", str(home))
    engine.write_text(
        f"#!{sys.executable}\n"
        + """import json, os, sys
from pathlib import Path

home = Path(os.environ["CODEX_HOME"])
assert str(home) == os.environ["EXPECTED_HOME"]
assert "CODEX_THREAD_ID" not in os.environ
assert sys.argv[1:] == ["app-server", "--listen", "stdio://"]
case = os.environ.get("DISCOVERY_ERROR")
for line in sys.stdin:
    req = json.loads(line)
    method = req["method"]
    with (home / "calls").open("a") as calls:
        print(method, file=calls)
    if method == "initialized":
        continue
    reply = {"id": req["id"], "result": {}}
    if method == "initialize":
        assert req["params"]["capabilities"]["experimentalApi"]
        print(json.dumps({"method": "notification"}))
    else:
        assert method == "project/list"
        assert req["params"]["limit"] == 100
        cursor = req["params"]["cursor"]
        if cursor is None:
            reply["result"] = {
                "data": [{"id": "a", "roots": [{"path": str(home / "project")}]}],
                "nextCursor": "last",
            }
        else:
            assert cursor == "last"
            path = "relative" if case == "relative" else str(home / "alias")
            roots = [{"path": path}, {"path": str(home / "other")}]
            reply["result"] = {"data": [{"id": "b", "roots": roots}]}
            if case == "error":
                reply = {"id": req["id"], "error": {"message": "unavailable"}}
            elif case == "cursor":
                reply["result"]["nextCursor"] = "last"
            elif case == "malformed":
                reply["result"]["data"] = {}
            elif case == "eof":
                sys.exit(0)
            elif case == "id":
                reply["id"] = "wrong"
            elif case == "turn":
                reply = {"method": "turn/started"}
    print(json.dumps(reply), flush=True)
sys.exit(2 if case == "exit" else 0)
"""
    )
    engine.chmod(0o755)
    return home


def test_all_pages_merge_aliases_and_preserve_ambiguity(desktop):
    assert asyncio.run(project_discovery.desktop_roots(desktop)) == {
        desktop / "project": {"a", "b"},
        desktop / "other": {"b"},
    }
    assert (desktop / "calls").read_text().splitlines() == [
        "initialize", "initialized", "project/list", "project/list",
    ]


@pytest.mark.parametrize(
    "error, diagnostic",
    [
        ("error", "project/list: unavailable"),
        ("cursor", "repeated Desktop project cursor"),
        ("malformed", "Invalid Desktop project list"),
        ("relative", "Invalid Desktop root"),
        ("eof", "app-server stopped"),
        ("id", "Unexpected response"),
        ("turn", "Unexpected server request or turn"),
        ("exit", "exited with status 2"),
    ],
)
def test_prune_requires_complete_inventory_without_bundle(
    desktop, monkeypatch, capsys, error, diagnostic
):
    root = desktop / "other"
    target = root / TARGET
    source = Path(__file__).resolve().parents[1] / "profiles/architect.environment.toml"
    target.parent.mkdir(parents=True)
    target.symlink_to(source)
    project_actions.save(desktop, {root: project_actions.Record(str(source), "1.0.0")})
    state = desktop / project_actions.STATE
    before = state.read_bytes()
    monkeypatch.setenv("DISCOVERY_ERROR", error)
    argv = ["install.sh", "--codex-home", str(desktop), "--project-actions"]
    monkeypatch.setattr(sys, "argv", [*argv, "--prune"])
    assert install_codex_config.main() == 1
    assert diagnostic in capsys.readouterr().err
    assert target.is_symlink() and state.read_bytes() == before


def test_status_and_prune_without_installed_profile(desktop, monkeypatch, capsys):
    argv = ["install.sh", "--codex-home", str(desktop), "--project-actions"]
    for mode in ("--status", "--prune"):
        monkeypatch.setattr(sys, "argv", [*argv, mode])
        assert install_codex_config.main() == 0
        assert "ambiguous Desktop project" in capsys.readouterr().out
    assert not (desktop / project_actions.STATE).exists()
