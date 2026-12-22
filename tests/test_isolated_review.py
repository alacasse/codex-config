"""Offline checks. No Desktop session, installed configuration or real auth."""

import json
import os
import shutil
import subprocess
from pathlib import Path

import pytest

from experiments import isolated_review as review


def test_diff_basis(tmp_path, monkeypatch):
    env = {"PATH": "/usr/bin", "HOME": str(tmp_path)}

    monkeypatch.setattr(os, "environ", env.copy())

    def git(*args):
        subprocess.run(["git", *args], cwd=tmp_path, env=env, check=True)

    git("init", "-q")
    git(
        "-c",
        "user.name=Test",
        "-c",
        "user.email=t@example.org",
        "commit",
        "--allow-empty",
        "-qm",
        "fixture",
    )
    with pytest.raises(ValueError, match="empty diff"):
        review.basis(tmp_path, env)
    file = tmp_path / "tracked"
    file.write_text("staged")
    git("add", "tracked")
    staged = review.basis(tmp_path, env)
    file.write_text("unstaged")
    unstaged = review.basis(tmp_path, env)
    git("add", "tracked")
    restaged = review.basis(tmp_path, env)
    extra = tmp_path / "file with space"
    extra.write_bytes(b"\0")
    first = review.basis(tmp_path, env)
    excludes = tmp_path / ".git/local-ignore"
    excludes.write_text(extra.name)
    with monkeypatch.context() as scoped:
        scoped.setenv("GIT_CONFIG_COUNT", "1")
        scoped.setenv("GIT_CONFIG_KEY_0", "core.excludesFile")
        scoped.setenv("GIT_CONFIG_VALUE_0", str(excludes))
        with pytest.raises(ValueError, match="Git views differ: ls-files"):
            review.basis(tmp_path, env)
    assert first["untracked"] == [extra.name]
    extra.write_bytes(b"\1")
    assert (
        len(
            {
                b["sha256"]
                for b in (
                    staged,
                    unstaged,
                    restaged,
                    first,
                    review.basis(tmp_path, env),
                )
            }
        )
        == 5
    )


def test_cli_is_pinned(tmp_path):
    cmd = review.command(tmp_path, list(review.EFFORT))
    assert cmd[:2] == ["/usr/lib/chatgpt/resources/codex", "exec"]
    assert cmd[cmd.index("-s") + 1] == "read-only"
    assert {
        "--ignore-user-config",
        "--ignore-rules",
        'approval_policy="never"',
        'service_tier="priority"',
        'web_search="disabled"',
    } <= set(cmd)
    assert {
        "apps",
        "plugins",
        "hooks",
        "browser_use",
        "computer_use",
        "request_permissions_tool",
    } <= {cmd[i + 1] for i, arg in enumerate(cmd) if arg == "--disable"}


@pytest.fixture
def system_config(tmp_path, monkeypatch):
    path = tmp_path / "etc/codex"
    monkeypatch.setattr(review, "SYSTEM_CONFIG", path)
    return path


def test_system_config_stops_before_exec(system_config, tmp_path, monkeypatch):
    system_config.mkdir(parents=True)
    monkeypatch.setattr(review, "run", lambda *_: pytest.fail("unexpected launch"))
    with pytest.raises(ValueError, match="system configuration unsupported"):
        review.review(tmp_path, ["reviewer"])


def test_missing_role_stops_before_exec(monkeypatch, tmp_path, capsys, system_config):
    monkeypatch.setattr(review, "ROLES", tmp_path)
    monkeypatch.setattr(review.sys, "argv", ["review", str(tmp_path)])
    calls = []

    def version(args, *_):
        calls.append(args)
        return f"codex-cli {review.VERSION}".encode()

    monkeypatch.setattr(review, "run", version)
    assert review.main() == 2
    result = json.loads(capsys.readouterr().out)
    assert result["verdict"] == "blocked" and "reviewer.toml" in result["error"]
    assert calls == [[review.CODEX, "--version"]]


def test_probe_requires_erofs_and_unchanged_marker(tmp_path, monkeypatch):
    monkeypatch.setattr(review, "run", lambda *_: b"")
    with pytest.raises(ValueError, match="write control"):
        review.probe(tmp_path, tmp_path, {})

    def write(*_):
        (tmp_path / "probe").write_bytes(b"")
        return b"EROFS\n"

    monkeypatch.setattr(review, "run", write)
    with pytest.raises(ValueError, match="write control"):
        review.probe(tmp_path, tmp_path, {})


@pytest.fixture
def sessions(tmp_path):
    review.command(tmp_path, list(review.EFFORT))
    folder = tmp_path / "sessions"
    folder.mkdir()

    def write(name, **changes):
        child = name != "root"
        effort = "medium" if name == "import_topology_reviewer" else "high"
        common = dict(
            cwd=str(tmp_path),
            model=review.MODEL,
            permission_profile=review.PROFILE,
            approval_policy="never",
        )
        turn = dict(
            common,
            effort=effort,
            sandbox_policy={"type": "read-only"},
            turn_id=name,
            root_turn_id="root",
            multi_agent_version="v2",
        )
        settings = dict(common, reasoning_effort=effort, service_tier="priority")
        meta = dict(id=name, cli_version=review.VERSION, source="exec")
        if child:
            spawn = dict(depth=1, parent_thread_id="root", agent_role=name)
            meta.update(source={"subagent": {"thread_spawn": spawn}}, **spawn)
        turn.update(changes.get("turn", {}))
        settings.update(changes.get("settings", {}))
        report = dict(verdict="clean", evidence="inspected diff", findings=[])
        rows = []

        def add(kind, **payload):
            rows.append(json.dumps(dict(type=kind, payload=payload)))

        add("session_meta", **meta)
        add("turn_context", **turn)
        add(
            "event_msg",
            type="thread_settings_applied",
            thread_settings=settings,
            thread_id=name,
        )
        add(
            "response_item",
            type="additional_tools",
            tools=[{"name": n} for n in ("functions", "clock", "collaboration")],
        )
        add(
            "response_item",
            type="custom_tool_call",
            name="exec",
            input=review.INVENTORY,
            call_id="1",
        )
        tools = sorted(review.NATIVE) + changes.get("extra", [])
        add(
            "response_item",
            type="custom_tool_call_output",
            call_id="1",
            output=[{"text": json.dumps(tools)}],
        )
        if child:
            if "mcp" in changes:
                add("event_msg", type="mcp_tool_call_end")
            if "tool" in changes:
                add("response_item", type="function_call", name=changes["tool"])
            if changes.get("read", True):
                add(
                    "response_item",
                    type="custom_tool_call",
                    name="exec",
                    input=review.INSPECT,
                    call_id="2",
                )
                add(
                    "response_item",
                    type="custom_tool_call_output",
                    call_id="2",
                    output=[
                        {
                            "text": json.dumps(
                                {
                                    "exit_code": changes.get("code", 0),
                                    "output": "diff --git a/a b/a",
                                }
                            )
                        }
                    ],
                )
            instructions = review.tomllib.loads(
                (tmp_path / f"{name}.toml").read_text()
            )["developer_instructions"]
            add(
                "response_item",
                type="message",
                role="developer",
                content=[{"text": changes.get("instructions", instructions)}],
            )
        else:
            for role in changes.get("roles", ["reviewer"]):
                args = dict(agent_type=role, fork_turns=changes.get("fork", "none"))
                add(
                    "response_item",
                    type="function_call",
                    name="spawn_agent",
                    namespace="collaboration",
                    arguments=json.dumps(args),
                )
        add(
            "event_msg",
            type="task_complete",
            turn_id=name,
            last_agent_message=json.dumps(changes.get("report", report)),
        )
        (folder / f"{name}.jsonl").write_text("\n".join(rows))

    write("root")
    write("reviewer")
    return write


def test_exact_roles_required(sessions, tmp_path):
    result = review.verify(tmp_path, tmp_path, ["reviewer"], "root")
    assert result["reviewer"]["verdict"] == "clean"
    with pytest.raises(ValueError, match="missing root or role"):
        review.verify(tmp_path, tmp_path, list(review.EFFORT), "root")


@pytest.mark.parametrize(
    "name,change",
    [
        ("root", dict(turn={"approval_policy": "on-request"})),
        ("root", dict(fork="all")),
        (
            "reviewer",
            dict(turn={"permission_profile": {**review.PROFILE, "network": "enabled"}}),
        ),
        ("reviewer", dict(settings={"permission_profile": {"type": "unrestricted"}})),
        ("reviewer", dict(turn={"effort": "medium"})),
        ("reviewer", dict(settings={"service_tier": "default"})),
        ("reviewer", dict(settings={"model": "fallback"})),
        ("reviewer", dict(instructions="other")),
        ("reviewer", dict(read=False)),
        ("reviewer", dict(code=1)),
        ("reviewer", dict(mcp=True)),
        ("reviewer", dict(tool="mcp__witness__mark")),
        ("reviewer", dict(extra=["mcp__witness__mark"])),
        ("reviewer", dict(report={"verdict": "blocked", "evidence": "no diff"})),
        (
            "reviewer",
            dict(report={"verdict": "clean", "evidence": "checked", "findings": [{}]}),
        ),
        (
            "reviewer",
            dict(
                report={
                    "verdict": "findings",
                    "evidence": "checked",
                    "findings": [
                        {
                            "path": "a.py",
                            "line": 0,
                            "description": "bad",
                            "severity": "high",
                        }
                    ],
                }
            ),
        ),
    ],
)
def test_reject_unverified_review(sessions, tmp_path, name, change):
    sessions(name, **change)
    with pytest.raises(ValueError):
        review.verify(tmp_path, tmp_path, ["reviewer"], "root")


def test_project_connector_config_rejected_before_launch(tmp_path, monkeypatch):
    config = tmp_path / ".codex/config.toml"
    config.parent.mkdir()
    config.write_text('[mcp_servers.witness]\ncommand = "witness"')
    monkeypatch.setattr(review, "run", lambda *_: pytest.fail("unexpected launch"))
    with pytest.raises(ValueError, match="project config"):
        review.review(tmp_path, ["reviewer"])


@pytest.fixture
def offline_exec(tmp_path, monkeypatch, sessions, system_config):
    home = tmp_path / "personal"
    home.mkdir()
    active = dict(
        auth_mode="chatgpt",
        last_refresh="fixture",
        tokens=dict(
            id_token="id",
            access_token="access",
            account_id="account",
            refresh_token="rotating-token",
        ),
        OPENAI_API_KEY="other-secret",
    )
    (home / "auth.json").write_text(json.dumps(active))
    monkeypatch.setenv("CODEX_HOME", str(home))
    monkeypatch.setattr(review, "basis", lambda *_: {"head": "before"})
    monkeypatch.setattr(review, "probe", lambda *_: None)
    monkeypatch.setattr(review, "prepare_skill", lambda *_: None)

    def run(cmd, repo, env, **kwargs):
        assert env["CODEX_HOME"] != str(home)
        if cmd[1] == "--version":
            return f"codex-cli {review.VERSION}".encode()
        auth = Path(env["CODEX_HOME"]) / "auth.json"
        assert auth.stat().st_mode & 0o777 == 0o600
        assert (
            "rotating-token" not in auth.read_text()
            and "other-secret" not in auth.read_text()
        )
        assert json.loads(auth.read_text())["tokens"]["access_token"] == "access"
        assert json.loads((home / "auth.json").read_text()) == active
        shutil.copytree(tmp_path / "sessions", Path(env["CODEX_HOME"]) / "sessions")
        return (
            b'{"type":"thread.started","thread_id":"root"}\n{"type":"turn.completed"}'
        )

    monkeypatch.setattr(review, "run", run)
    return sessions


def test_drift_discards_clean_review(tmp_path, monkeypatch, offline_exec):
    snapshots = iter([{"head": "before"}, {"head": "after"}])
    monkeypatch.setattr(review, "basis", lambda *_: next(snapshots))
    with pytest.raises(ValueError, match="diff changed"):
        review.review(tmp_path, ["reviewer"])


@pytest.mark.parametrize(
    "event",
    [
        {"type": "web_search_call"},
        {"type": "image_generation_call"},
        {"type": "item_completed", "item": {"type": "McpToolCall"}},
    ],
)
def test_reject_non_native_events(event):
    with pytest.raises(ValueError, match="unexpected"):
        review.check_calls([event])


def test_pinned_skill_only(tmp_path, monkeypatch):
    path = "skills/test-quality-review/SKILL.md"
    checkout = tmp_path / "checkout"
    (checkout / path).parent.mkdir(parents=True)
    (checkout / path).write_text("local changes")
    (checkout / path).with_name("hooks.json").write_text("{}")
    home = tmp_path / "home"
    env = dict(HOME=str(tmp_path), PATH="/usr/bin")

    def git(*args):
        return (
            subprocess.check_output(["git", *args], cwd=checkout, env=env)
            .decode()
            .strip()
        )

    git("init", "-q")
    (checkout / path).write_text("name: test-quality-review")
    git("add", path)
    git(
        "-c",
        "user.name=Test",
        "-c",
        "user.email=t@example.org",
        "commit",
        "-qm",
        "skill",
    )
    pin = git("rev-parse", "HEAD")
    original = git("rev-parse", "HEAD:" + path)
    (checkout / path).write_text("name: test-quality-review (replacement)")
    replacement = git("hash-object", "-w", path)
    git("replace", original, replacement)
    assert "replacement" in git("cat-file", "blob", pin + ":" + path)
    monkeypatch.setattr(review, "ROLES", tmp_path / "agents")
    (tmp_path / "codex-features.json").write_text(
        json.dumps({"skill_distribution": {"revision": pin}})
    )
    review.prepare_skill(checkout, home, env)
    assert (home / path).read_bytes() == b"name: test-quality-review"
    assert not (home / path).with_name("hooks.json").exists()

    # The promisor is a local clone with the missing object. No network.
    remote = tmp_path / "remote"
    git("clone", "--quiet", "--no-hardlinks", str(checkout), str(remote))
    git("remote", "add", "origin", str(remote))
    git("config", "remote.origin.promisor", "true")
    blob = checkout / ".git/objects" / original[:2] / original[2:]
    blob.unlink()
    with pytest.raises(ValueError, match="git"):
        review.prepare_skill(checkout, tmp_path / "second", env)
    assert not (tmp_path / "second" / path).exists()


def test_native_shell_and_collaboration_completions():
    review.check_calls(
        [
            {"type": "item_completed", "item": {"type": "CommandExecution"}},
            {"type": "item_completed", "item": {"type": "CollabAgentToolCall"}},
        ]
    )


def test_import_only_finding_survives_cli(tmp_path, monkeypatch, capsys, offline_exec):
    role = "import_topology_reviewer"
    finding = dict(
        path="demo/loader.py", line=3, severity="high", description="masked import"
    )
    offline_exec("root", roles=["reviewer", role])
    offline_exec(
        role, report=dict(verdict="findings", evidence="inspected", findings=[finding])
    )
    monkeypatch.setattr(review.sys, "argv", ["review", "--imports", str(tmp_path)])
    assert review.main() == 1
    result = json.loads(capsys.readouterr().out)
    assert result["verdict"] == "findings"
    assert result["reviews"]["reviewer"]["verdict"] == "clean"
    assert result["reviews"][role]["findings"] == [finding]


@pytest.mark.parametrize(
    "extra",
    [
        '"verdict":"findings","findings":[{}]',
        '"extra":NaN',
        '"extra":Infinity',
        '"extra":1e999',
    ],
)
def test_ambiguous_or_invalid_report_blocks(
    extra, tmp_path, monkeypatch, capsys, offline_exec
):
    path = tmp_path / "sessions/reviewer.jsonl"
    rows = path.read_text().splitlines()
    end = json.loads(rows[-1])
    raw = end["payload"]["last_agent_message"]
    end["payload"]["last_agent_message"] = "{" + extra + "," + raw[1:]
    path.write_text("\n".join([*rows[:-1], json.dumps(end)]))
    monkeypatch.setattr(review.sys, "argv", ["review", str(tmp_path)])
    assert review.main() == 2
    result = json.loads(capsys.readouterr().out)
    assert result["verdict"] == "blocked"
    expected = (
        "duplicate report key" if "verdict" in extra else "only integer line numbers"
    )
    assert expected in result["error"]
