"""Exercise the launcher's stdio and desktop boundaries without a real account."""

from __future__ import annotations

import json
import os
from pathlib import Path
import sys

import pytest

from scripts import codex_architect as launcher

TID = "110f774a-20da-42ca-a403-d776a06d1624"
LINK = f"codex://threads/{TID}"


@pytest.fixture
def workspace(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    project = tmp_path / "project with spaces"
    project.mkdir()
    monkeypatch.chdir(project)
    home = tmp_path / "home"
    home.mkdir()
    monkeypatch.setenv("CODEX_HOME", str(home))
    monkeypatch.setenv("CODEX_THREAD_ID", "parent")
    monkeypatch.setenv("PATH", str(tmp_path) + os.pathsep + os.environ["PATH"])
    monkeypatch.setattr(sys, "argv", ["codex-architect"])
    (home / "architect.config.toml").write_text(
        'model_instructions_file = "design.md"\nsandbox_mode = "workspace-write"\n'
    )
    (home / "design.md").write_text("Custom profile content")

    engine = tmp_path / "codex"
    monkeypatch.setattr(launcher, "ENGINE", str(engine))
    engine.write_text(
        f"#!{sys.executable}\n"
        + """import json, os, sys
from pathlib import Path

print("engine diagnostic", file=sys.stderr)
assert sys.argv[1:] == ["app-server", "--listen", "stdio://"]
assert "CODEX_THREAD_ID" not in os.environ
case = os.environ.get("CASE")
cwd = os.getcwd()
target = {"id": "right", "roots": [{"path": cwd}]}
other = {"id": "wrong", "roots": [{"path": cwd + "/other"}]}
for line in sys.stdin:
    with open("requests", "a") as log:
        log.write(line)
    req = json.loads(line)
    method = req["method"]
    params = req.get("params", {})
    reply = {"result": {}}
    if method == "initialized":
        continue
    if method == "project/list":
        if params.get("cursor") == "last":
            reply["result"] = {"data": [] if case == "missing" else [target]}
        else:
            if case == "duplicate":
                other["roots"] = target["roots"]
            reply["result"] = {"data": [other], "nextCursor": "last"}
    if method == "config/read":
        config = {}
        if case in ("catalog_enabled", "catalog_disabled"):
            config["features"] = {"skill_catalog_deltas": case == "catalog_enabled"}
        project = {"sandbox_mode": "read-only"} if case == "conflict" else {}
        reply["result"] = {
            "config": config,
            "layers": [{"name": {"type": "project"}, "config": project}],
        }
    if method == "thread/start":
        print(json.dumps({"method": "thread/started", "params": {}}))
        reply["result"] = {
            "thread": {
                "id": "110f774a-20da-42ca-a403-d776a06d1624", "cwd": cwd,
                "projectId": "wrong" if case == "mismatch" else "right",
                "ephemeral": False, "turns": [],
            },
            "sandbox": {"type": "workspaceWrite"},
        }
    if method == "thread/inject_items" and case == "reject":
        reply = {"error": {"message": "unsupported method"}}
    print(json.dumps({"id": req["id"], **reply}), flush=True)
Path("closed").touch()
sys.exit(1 if case == "failed_exit" else 0)
"""
    )
    engine.chmod(0o755)
    opener = tmp_path / "xdg-open"
    opener.write_text(
        '#!/bin/sh\necho "$1" > opened\ntest -f closed && test "$CASE" != "open_error"\n'
    )
    opener.chmod(0o755)
    return project


def requests(project: Path) -> list[dict]:
    return [
        json.loads(line) for line in (project / "requests").read_text().splitlines()
    ]


@pytest.mark.parametrize("verbose", [False, True])
def test_new_project_thread_released_before_open(
    workspace: Path,
    capfd: pytest.CaptureFixture[str],
    verbose: bool,
) -> None:
    if verbose:
        sys.argv.append("--verbose")
    assert launcher.main() == 0
    assert ("engine diagnostic" in capfd.readouterr().err) == verbose
    assert (workspace / "opened").read_text().strip() == LINK
    calls = requests(workspace)
    assert [c["method"] for c in calls] == [
        "initialize",
        "initialized",
        "project/list",
        "project/list",
        "config/read",
        "thread/start",
        "thread/name/set",
        "thread/inject_items",
    ]
    assert calls[5]["params"] == {
        "cwd": str(workspace),
        "projectId": "right",
        "threadSource": "user",
        "ephemeral": False,
        "config": {
            "model_instructions_file": str(workspace.parent / "home/design.md"),
            "sandbox_mode": "workspace-write",
            "features.skill_catalog_deltas": True,
        },
    }
    assert calls[6]["params"] == {"name": "Architect", "threadId": TID}
    assert calls[7]["params"] == {
        "threadId": TID,
        "items": [
            {
                "type": "message",
                "role": "developer",
                "content": [
                    {"type": "input_text", "text": "Configuration profile: architect"}
                ],
            }
        ],
    }


@pytest.mark.parametrize("case", ["duplicate", "missing", "conflict"])
def test_no_thread_for_ambiguous_or_incompatible_project(
    workspace: Path,
    monkeypatch: pytest.MonkeyPatch,
    case: str,
) -> None:
    monkeypatch.setenv("CASE", case)
    assert launcher.main() == 1
    assert "thread/start" not in [call["method"] for call in requests(workspace)]
    assert not (workspace / "opened").exists()


@pytest.mark.parametrize("case", ["mismatch", "reject", "failed_exit"])
def test_incomplete_handoff_never_opens_desktop(
    workspace: Path,
    monkeypatch: pytest.MonkeyPatch,
    case: str,
) -> None:
    monkeypatch.setenv("CASE", case)
    assert launcher.main() == 1
    assert not (workspace / "opened").exists()


def test_failed_opener_leaves_recovery_link(
    workspace: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    monkeypatch.setenv("CASE", "open_error")
    assert launcher.main() == 1
    assert LINK in capsys.readouterr().out


def test_empty_prompt_fails_before_starting_server(workspace: Path) -> None:
    (workspace.parent / "home/design.md").write_text("  \n")
    assert launcher.main() == 1
    assert not (workspace / "requests").exists()


@pytest.mark.parametrize("enabled", [False, True])
def test_catalog_format_respects_explicit_effective_setting(
    workspace: Path, monkeypatch: pytest.MonkeyPatch, enabled: bool
) -> None:
    monkeypatch.setenv("CASE", "catalog_enabled" if enabled else "catalog_disabled")
    assert launcher.main() == 0
    config = next(
        call["params"]["config"]
        for call in requests(workspace)
        if call["method"] == "thread/start"
    )
    if enabled:
        assert config["features.skill_catalog_deltas"] is True
    else:
        assert "features.skill_catalog_deltas" not in config
    assert launcher.load_profile(workspace.parent / "home") == {
        "model_instructions_file": str(workspace.parent / "home/design.md"),
        "sandbox_mode": "workspace-write",
    }


def test_catalog_flag_not_accepted_in_strict_profile(workspace: Path) -> None:
    with (workspace.parent / "home/architect.config.toml").open("a") as file:
        file.write("features.skill_catalog_deltas = true\n")
    assert launcher.main() == 1
    assert not (workspace / "requests").exists()
