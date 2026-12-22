"""Project deployment uses only test homes, temporary Git repositories and synthetic roots."""

from __future__ import annotations

import json
import subprocess
import sys
import tomllib
from pathlib import Path

import pytest

from scripts import install_codex_config as installer, project_actions as actions
from scripts.project_exclude import TARGET

REPO = Path(__file__).resolve().parents[1]
SOURCE = REPO / "profiles/architect.environment.toml"


@pytest.fixture
def projects(tmp_path, monkeypatch):
    home = tmp_path / "Codex user's $home"
    roots = {}

    async def discover(requested_home):
        assert requested_home == home
        return roots.copy()

    monkeypatch.setattr(actions, "desktop_roots", discover)

    # These tests exercise project links independently of the Skills build.
    manifest = json.loads((REPO / "codex-features.json").read_text())
    del manifest["skill_distribution"]["architect"]
    for name in (
        "agent-role-tools", "teacher-profile", "researcher-profile",
        "challenger-profile", "experimenter-profile",
    ):
        del manifest["features"][name]
    del manifest["features"]["architecture-profile"]["requires"]
    manifest["features"]["architecture-profile"]["links"] = [
        {"source": manifest["project_action"]["source"], "target": "bin/codex-architect"}
    ]
    fixture = tmp_path / "actions.json"
    fixture.write_text(json.dumps(manifest))

    def run(*options, expected=0):
        monkeypatch.setattr(
            sys, "argv", ["install.sh", "--manifest", str(fixture), "--codex-home", str(home), *options]
        )
        assert installer.main() == expected

    run("--feature", "architecture-profile")
    return home, roots, run


def make_repo(root):
    subprocess.run(["git", "init", "-q", root], check=True)
    return root / ".git/info/exclude"


def test_managed_link_reconciles_without_touching_home_features(
    projects, tmp_path, capsys
):
    home, roots, run = projects
    root = tmp_path / "My project"
    exclude = make_repo(root)
    before = exclude.read_bytes()
    target = root / TARGET
    roots[root] = {"p1"}
    state = home / actions.STATE
    baseline = installer.state_path(home).read_bytes()
    run("--project-actions", "--dry-run")
    run("--project-actions", "--status")
    assert not state.exists() and not target.parent.exists()
    assert exclude.read_bytes() == before
    run("--project-actions")
    assert target.is_symlink() and target.resolve() == SOURCE
    assert tomllib.loads(target.read_text())["actions"] == [
        {
            "name": "Architect",
            "platform": "linux",
            "icon": "tool",
            "command": '"${CODEX_HOME:-$HOME/.codex}/bin/codex-architect"',
        }
    ]
    subprocess.run(["git", "-C", root, "check-ignore", "-q", str(TARGET)], check=True)
    snapshot = (state.read_bytes(), exclude.read_bytes(), target.lstat().st_ino)
    run("--project-actions")
    run("--project-actions", "--status")
    assert "ok=1" in capsys.readouterr().out
    assert snapshot == (state.read_bytes(), exclude.read_bytes(), target.lstat().st_ino)
    other = tmp_path / "Other"
    other.mkdir()
    roots.clear()
    roots[other] = {"p2"}
    run("--project-actions", "--prune", "--dry-run")
    assert snapshot == (state.read_bytes(), exclude.read_bytes(), target.lstat().st_ino)
    run("--project-actions", "--prune")
    assert not target.is_symlink() and not (other / TARGET).exists()
    assert exclude.read_bytes() == before
    assert not actions.inventory(home)
    assert installer.state_path(home).read_bytes() == baseline


def test_action_output_distinguishes_disk_setup_from_menu_visibility(
    projects, tmp_path, capsys
):
    _, roots, run = projects
    checkout = tmp_path / "checkout"
    make_repo(checkout)
    folder = tmp_path / "folder"
    folder.mkdir()
    roots.update({checkout: {"p1"}, folder: {"p2"}})
    run("--project-actions", "--dry-run")
    run("--project-actions", "--status")
    assert "Run: Architect" not in capsys.readouterr().out

    for options in ((), ("--status",)):
        run("--project-actions", *options)
        output = capsys.readouterr().out
        assert output.count("Run: Architect") == 1
        assert "switch" in output and "return" in output
        assert "codex-architect" in output
        warnings = [line for line in output.splitlines() if "no Git repository" in line]
        assert len(warnings) == 1 and str(folder) in warnings[0]

    run("--project-actions", "--prune")
    assert "Run: Architect" not in capsys.readouterr().out


def test_launch_hint_uses_selected_home_after_switching_projects(
    projects, tmp_path, capsys, monkeypatch
):
    home, roots, run = projects
    checkout = tmp_path / "checkout"
    make_repo(checkout)
    roots[checkout] = {"p1"}
    run("--project-actions")
    capsys.readouterr()
    run("--project-actions", "--status")
    hint = capsys.readouterr().out.split("Or run ", 1)[1].removesuffix(
        " from the project root to open a new Architect chat.\n"
    )

    # Replace only the fixture link. Never run a real Desktop launcher.
    launcher = home / "bin/codex-architect"
    launcher.unlink()
    launcher.write_text('#!/bin/sh\nprintf "%s\\n" "$0" "$CODEX_HOME"\n')
    launcher.chmod(0o700)
    monkeypatch.setenv("CODEX_HOME", str(tmp_path / "different-home"))
    output = subprocess.check_output(["sh", "-c", hint], cwd=checkout, text=True)
    assert output.splitlines() == [str(launcher), str(home)]


def test_non_git_ownership_uses_actual_target_and_preserves_local_changes(
    projects, tmp_path
):
    home, roots, run = projects
    for name in ("a", "b"):
        p = tmp_path / name
        p.mkdir()
        roots[p] = {name}
    run("--project-actions")
    first, second = [p / TARGET for p in roots]
    result = subprocess.check_output(
        [
            sys.executable,
            REPO / "scripts/codex_owner.py",
            "--codex-home",
            home,
            "--json",
            first,
            second,
        ],
        text=True,
    )
    assert [(r["owner"], r["target"]) for r in json.loads(result)] == [
        ("codex-config", str(first)),
        ("codex-config", str(second)),
    ]
    first.unlink()
    first.write_text("user edit")
    roots.pop(tmp_path / "a")
    run("--project-actions", "--prune")
    assert first.read_text() == "user edit"
    assert second.resolve() == SOURCE


def test_bulk_sync_preserves_documented_local_role_actions(projects, tmp_path):
    home, roots, run = projects
    root = tmp_path / "project"
    make_repo(root)
    roots[root] = {"project"}
    target = root / TARGET
    target.parent.mkdir(parents=True)
    example = (REPO / "README.md").read_text().split("### Linux Desktop action", 1)[1]
    actions_toml = example.split("```toml\n", 1)[1].split("```", 1)[0]
    content = 'version = 1\nname = "Local"\n[setup]\nscript = "make setup"\n' + actions_toml
    entries = tomllib.loads(content)["actions"]
    assert [entry["name"] for entry in entries] == [
        "Architect", "Teacher", "Researcher", "Challenger", "Experimenter",
    ]
    assert entries[0] == tomllib.loads(SOURCE.read_text())["actions"][0]
    for entry in entries[1:]:
        title = entry["name"]
        assert entry["command"] == (
            'python3 -I "${CODEX_HOME:-$HOME/.codex}/bin/codex-'
            f'{title.lower()}" --title={title}'
        )
    target.write_text(content)
    run("--project-actions")
    assert target.read_text() == content
    assert not actions.inventory(home)


def test_existing_environments_ambiguous_and_redirected_roots_are_skipped(
    projects, tmp_path
):
    home, roots, run = projects
    for name in ("local", "ambiguous", "redirect", "alternative", "foreign"):
        p = tmp_path / name
        p.mkdir()
        roots[p] = {name}
    roots[tmp_path / "ambiguous"].add("other")
    (tmp_path / "redirect/.codex").symlink_to(home, target_is_directory=True)
    for name in ("local", "alternative", "foreign"):
        dest = tmp_path / name / TARGET
        dest.parent.mkdir(parents=True)
        if name == "foreign":
            dest.symlink_to("missing")
        else:
            (dest if name == "local" else dest.with_name("other.toml")).write_text(
                "user"
            )
    run("--project-actions")
    assert (tmp_path / "local" / TARGET).read_text() == "user"
    assert (tmp_path / "foreign" / TARGET).readlink() == Path("missing")
    assert not (tmp_path / "alternative" / TARGET).exists()
    assert not (home / "environments").exists()
    assert not actions.inventory(home)


def test_nested_projects_get_independent_links_and_keep_existing_ignore(
    projects, tmp_path
):
    home, roots, run = projects
    outer = tmp_path / "parent"
    inner = outer / "child"
    inner.mkdir(parents=True)
    exclude = make_repo(outer)
    exclude.write_text("/.codex/\n")
    roots.update({outer: {"p1"}, inner: {"p2"}})
    run("--project-actions")
    assert all((p / TARGET).is_symlink() for p in roots)
    roots.pop(inner)
    run("--project-actions", "--prune")
    assert exclude.read_text() == "/.codex/\n"
    assert not (inner / TARGET).exists()
    assert (outer / TARGET).resolve() == SOURCE


def test_no_exposed_link_when_gitignore_overrides_exclusion(projects, tmp_path):
    home, roots, run = projects
    root = tmp_path / "repo"
    exclude = make_repo(root)
    before = exclude.read_bytes()
    (root / ".gitignore").write_text("!/.codex/environments/environment.toml\n")
    roots[root] = {"p"}
    run("--project-actions", expected=1)
    assert not (root / TARGET).exists()
    assert exclude.read_bytes() == before
    assert not actions.inventory(home)


def test_scoped_install_requires_launcher_and_valid_target(projects, tmp_path):
    home, roots, run = projects
    roots[tmp_path] = {"p"}
    run("--project-actions", "--force", expected=1)
    run("--project-actions", "--all", expected=1)
    (home / "bin/codex-architect").unlink()
    run("--project-actions", expected=1)
    manifest = installer.load_manifest(REPO / "codex-features.json")
    manifest["project_action"]["target"] = "../environment.toml"
    with pytest.raises(installer.InstallError, match="project_action target"):
        installer.validate_manifest(REPO, manifest)
    assert not (tmp_path / TARGET).exists()


def test_installed_owner_and_direct_installer_from_outside_checkout(projects, tmp_path):
    home, roots, run = projects
    root = tmp_path / "project"
    root.mkdir()
    roots[root] = {"first"}
    run("--feature", "global-instructions")
    run("--project-actions")
    command = home / "bin/codex-owner"
    report = subprocess.check_output(
        [command, "--codex-home", home, "--json", root / TARGET], cwd=root, text=True
    )
    assert json.loads(report)[0]["installed_owner"] == "codex-config"
    invalid = subprocess.run(
        [
            REPO / "install.sh",
            "--codex-home",
            tmp_path / "missing-profile",
            "--project-actions",
        ],
        cwd=root,
        capture_output=True,
        text=True,
    )
    assert invalid.returncode == 1
    assert "install --feature architecture-profile first" in invalid.stderr
