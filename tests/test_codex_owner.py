from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path


SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "codex_owner.py"


def write_manifest(repo_root: Path) -> tuple[Path, Path]:
    skill_source = repo_root / "skills" / "example-review"
    script_source = repo_root / "scripts" / "example_tool.py"
    skill_source.mkdir(parents=True)
    script_source.parent.mkdir(parents=True)
    (skill_source / "SKILL.md").write_text("# Example Review\n", encoding="utf-8")
    script_source.write_text("#!/usr/bin/env python3\n", encoding="utf-8")
    (repo_root / "codex-features.json").write_text(
        json.dumps(
            {
                "schema_version": 1,
                "features": {
                    "example-tools": {
                        "version": "1.0.0",
                        "links": [
                            {
                                "source": "skills/example-review",
                                "target": "skills/example-review",
                            },
                            {
                                "source": "scripts/example_tool.py",
                                "target": "scripts/example_tool.py",
                            },
                        ],
                    }
                },
            }
        ),
        encoding="utf-8",
    )
    return skill_source, script_source


def inspect(repo_root: Path, codex_home: Path, path: Path) -> dict[str, object]:
    completed = subprocess.run(
        [
            sys.executable,
            str(SCRIPT),
            "--json",
            "--repo-root",
            str(repo_root),
            "--codex-home",
            str(codex_home),
            str(path),
        ],
        check=True,
        text=True,
        stdout=subprocess.PIPE,
    )
    return json.loads(completed.stdout)[0]


def test_linked_target_reports_installed_owner() -> None:
    with tempfile.TemporaryDirectory() as directory:
        root = Path(directory)
        repo_root = root / "repo"
        codex_home = root / "codex-home"
        skill_source, _ = write_manifest(repo_root)
        target = codex_home / "skills" / "example-review"
        target.parent.mkdir(parents=True)
        target.symlink_to(skill_source)

        result = inspect(repo_root, codex_home, target)

        assert result["manifest_owner"] == "codex-config"
        assert result["installed_owner"] == "codex-config"
        assert result["owner"] == "codex-config"
        assert result["status"] == "linked"
        assert result["feature"] == "example-tools"
        assert result["changelog_required"] is True


def test_missing_target_reports_manifest_owner_only() -> None:
    with tempfile.TemporaryDirectory() as directory:
        root = Path(directory)
        repo_root = root / "repo"
        codex_home = root / "codex-home"
        write_manifest(repo_root)
        target = codex_home / "skills" / "example-review"

        result = inspect(repo_root, codex_home, target)

        assert result["manifest_owner"] == "codex-config"
        assert result["installed_owner"] is None
        assert result["owner"] is None
        assert result["status"] == "missing"


def test_repo_source_path_remains_repo_owned() -> None:
    with tempfile.TemporaryDirectory() as directory:
        root = Path(directory)
        repo_root = root / "repo"
        codex_home = root / "codex-home"
        skill_source, _ = write_manifest(repo_root)

        result = inspect(repo_root, codex_home, skill_source)

        assert result["owner"] == "codex-config"
        assert result["manifest_owner"] == "codex-config"
        assert result["git_status_required"] is True


def test_wrong_symlink_is_not_claimed_as_installed() -> None:
    with tempfile.TemporaryDirectory() as directory:
        root = Path(directory)
        repo_root = root / "repo"
        codex_home = root / "codex-home"
        write_manifest(repo_root)
        other = root / "other"
        other.mkdir()
        target = codex_home / "skills" / "example-review"
        target.parent.mkdir(parents=True)
        target.symlink_to(other)

        result = inspect(repo_root, codex_home, target)

        assert result["installed_owner"] is None
        assert result["owner"] is None
        assert result["status"] == "wrong_symlink"


def test_unmanaged_path_is_reported_without_repo_claim() -> None:
    with tempfile.TemporaryDirectory() as directory:
        root = Path(directory)
        repo_root = root / "repo"
        codex_home = root / "codex-home"
        write_manifest(repo_root)
        unmanaged = codex_home / "vendor" / "thing"

        result = inspect(repo_root, codex_home, unmanaged)

        assert result["owner"] is None
        assert result["manifest_owner"] is None
        assert result["status"] == "unmanaged"


def test_file_and_directory_conflicts_are_distinguished() -> None:
    with tempfile.TemporaryDirectory() as directory:
        root = Path(directory)
        repo_root = root / "repo"
        codex_home = root / "codex-home"
        _, script_source = write_manifest(repo_root)

        directory_target = codex_home / "skills" / "example-review"
        directory_target.parent.mkdir(parents=True)
        directory_target.write_text("conflict\n", encoding="utf-8")
        file_target = codex_home / "scripts" / "example_tool.py"
        file_target.mkdir(parents=True)

        directory_result = inspect(repo_root, codex_home, directory_target)
        file_result = inspect(repo_root, codex_home, file_target)

        assert script_source.is_file()
        assert directory_result["status"] == "conflict_file"
        assert file_result["status"] == "conflict_directory"


def write_distribution(repo_root: Path) -> Path:
    write_manifest(repo_root)
    manifest_path = repo_root / "codex-features.json"
    manifest = json.loads(manifest_path.read_text())
    revision = "a" * 40
    manifest["skill_distribution"] = {
        "repository": "https://github.com/alacasse/skills.git",
        "revision": revision,
        "skills": ["upstream-review"],
    }
    manifest_path.write_text(json.dumps(manifest))
    source = repo_root / ".skill-sources" / revision / "skills" / "upstream-review"
    source.mkdir(parents=True)
    (source / "SKILL.md").write_text("# Upstream review\n")
    return source


def test_distributed_skill_routes_content_edits_to_upstream() -> None:
    with tempfile.TemporaryDirectory() as directory:
        root = Path(directory)
        repo_root = root / "repo"
        codex_home = root / "codex-home"
        source = write_distribution(repo_root)
        target = codex_home / "skills" / "upstream-review"
        target.parent.mkdir(parents=True)
        target.symlink_to(source)

        for path in (target / "SKILL.md", source / "SKILL.md"):
            result = inspect(repo_root, codex_home, path)
            assert result["owner"] == "https://github.com/alacasse/skills.git"
            assert result["content_owner"] == result["owner"]
            assert result["installed_owner"] == "codex-config"
            assert result["manifest_owner"] == "codex-config"
            assert result["repo_root"] is None
            assert result["management_repo_root"] == str(repo_root)
            assert result["changelog_required"] is False
            assert "https://github.com/alacasse/skills.git" in result["edit_guidance"]


def test_distributed_skill_conflict_is_not_claimed_as_upstream_content() -> None:
    with tempfile.TemporaryDirectory() as directory:
        root = Path(directory)
        repo_root = root / "repo"
        codex_home = root / "codex-home"
        write_distribution(repo_root)
        target = codex_home / "skills" / "upstream-review"
        target.mkdir(parents=True)
        (target / "SKILL.md").write_text("local content\n")

        result = inspect(repo_root, codex_home, target / "SKILL.md")
        assert result["status"] == "unlinked_copy"
        assert result["owner"] is None
        assert result["installed_owner"] is None
        assert result["owned"] is False


def test_installed_owner_executable_loads_manifest_expansion() -> None:
    with tempfile.TemporaryDirectory() as directory:
        root = Path(directory)
        repo_root = root / "repo"
        codex_home = root / "codex-home"
        source = write_distribution(repo_root)
        target = codex_home / "skills" / "upstream-review"
        target.parent.mkdir(parents=True)
        target.symlink_to(source)
        executable = codex_home / "bin" / "codex-owner"
        executable.parent.mkdir()
        executable.symlink_to(SCRIPT)
        completed = subprocess.run(
            [str(executable), "--repo-root", str(repo_root), str(target)],
            env={**os.environ, "CODEX_HOME": str(codex_home)},
            check=True,
            text=True,
            stdout=subprocess.PIPE,
        )
        assert "owner: https://github.com/alacasse/skills.git" in completed.stdout
        assert "installed_owner: codex-config" in completed.stdout
        assert "Edit the skill in the upstream repository" in completed.stdout


def test_owner_module_launch() -> None:
    completed = subprocess.run(
        [sys.executable, "-m", "scripts.codex_owner", "--help"],
        cwd=SCRIPT.parents[1], check=True, text=True, stdout=subprocess.PIPE,
    )
    assert "Paths to inspect" in completed.stdout


def test_recorded_previous_revision_remains_owned_until_refresh() -> None:
    with tempfile.TemporaryDirectory() as directory:
        root = Path(directory)
        repo_root = root / "repo"
        codex_home = root / "codex-home"
        previous_source = write_distribution(repo_root)
        target = codex_home / "skills" / "upstream-review"
        target.parent.mkdir(parents=True)
        target.symlink_to(previous_source)
        manifest_path = repo_root / "codex-features.json"
        manifest = json.loads(manifest_path.read_text())
        manifest["skill_distribution"]["revision"] = "b" * 40
        manifest_path.write_text(json.dumps(manifest))
        state_path = codex_home / "codex-config" / "installed-features.json"
        state_path.parent.mkdir()
        state_path.write_text(json.dumps({
            "repo_root": str(repo_root),
            "features": {"upstream-review": {
                "version": "a" * 40,
                "links": [{"source": str(previous_source.relative_to(repo_root)),
                           "target": "skills/upstream-review"}],
            }},
        }))
        for path in (target, target / "SKILL.md"):
            result = inspect(repo_root, codex_home, path)
            assert result["status"] == "linked_previous_revision"
            assert result["owner"] == "https://github.com/alacasse/skills.git"
            assert result["installed_version"] == "a" * 40
            assert result["version"] == "b" * 40
            assert result["installed_source"] == str(previous_source)

        # A recorded installation never authorizes a replacement foreign symlink.
        target.unlink()
        foreign = root / "foreign"
        foreign.mkdir()
        target.symlink_to(foreign)
        result = inspect(repo_root, codex_home, target)
        assert result["owner"] is None
        assert result["installed_owner"] is None
        assert "Edit the skill" not in result["edit_guidance"]


def test_previous_role_bundle_and_legacy_links_remain_owned() -> None:
    from scripts import architect_bundle, codex_owner

    with tempfile.TemporaryDirectory() as directory:
        root = Path(directory)
        old_root = new_root = root / "repo"
        codex_home = root / "home"
        features = architect_bundle.FEATURES
        for name, targets in features.items():
            for relative in targets:
                prior = old_root / architect_bundle.location("a" * 40) / relative
                current = new_root / architect_bundle.location("b" * 40) / relative
                prior.parent.mkdir(parents=True, exist_ok=True)
                # Both directories and regular files are manifest link targets.
                if relative.startswith("skills/"):
                    prior.mkdir(exist_ok=True)
                else:
                    prior.write_text("prior artifact\n")
                target = codex_home / relative
                target.parent.mkdir(parents=True, exist_ok=True)
                target.symlink_to(prior)
                manifest = {"features": {name: {
                    "version": "b" * 40,
                    "owner": architect_bundle.REPOSITORY,
                    "links": [{"source": str(current.relative_to(new_root)), "target": relative}],
                }}}
                state_path = codex_home / "codex-config" / "installed-features.json"
                state_path.parent.mkdir(exist_ok=True)
                state_path.write_text(json.dumps({
                    "repo_root": str(new_root), "features": {name: {
                        "version": "a" * 40,
                        "links": [{"source": str(prior.relative_to(old_root)), "target": relative}],
                    }},
                }))
                result = codex_owner.inspect_path(target, codex_owner.build_owned_links(
                    new_root, codex_home, manifest), new_root)
                assert result["status"] == "linked_previous_revision"
                assert result["owner"] == architect_bundle.REPOSITORY
                assert "regenerated through the reviewed bundle" in result["edit_guidance"]
                target.unlink()

        relative = "bin/codex-architect"
        prior = old_root / "scripts/codex_architect.py"
        prior.parent.mkdir(parents=True, exist_ok=True)
        prior.write_text("legacy launcher\n")
        target = codex_home / relative
        target.symlink_to(prior)
        state_path.write_text(json.dumps({"repo_root": str(old_root), "features": {
            "architecture-profile": {"version": "1.0.0", "links": [{
                "source": "scripts/codex_architect.py", "target": relative,
            }]},
        }}))
        manifest = {"features": {"architecture-profile": {
            "version": "b" * 40, "owner": architect_bundle.REPOSITORY,
            "links": [{"source": str(architect_bundle.location("b" * 40) / relative), "target": relative}],
        }}}
        result = codex_owner.inspect_path(target, codex_owner.build_owned_links(
            new_root, codex_home, manifest), new_root)
        assert result["status"] == "linked_previous_revision"
        assert result["owner"] == "codex-config"
