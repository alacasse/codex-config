from __future__ import annotations

import hashlib
import json
import os
import shutil
import subprocess
import tempfile
from dataclasses import dataclass
from pathlib import Path

import pytest

from scripts.install_codex_config import load_manifest


REPO_ROOT = Path(__file__).resolve().parents[1]
INSTALLER = REPO_ROOT / "install.sh"
MANIFEST = load_manifest(REPO_ROOT / "codex-features.json")
STATE_RELATIVE = Path("codex-config/installed-features.json")


@dataclass
class Distribution:
    repo_root: Path
    upstream: Path
    manifest: dict

    def run(self, codex_home: Path, *args: str) -> subprocess.CompletedProcess[str]:
        return run_installer(
            codex_home, "--architect-repo", str(self.upstream), *args, repo_root=self.repo_root,
        )


@pytest.fixture
def isolated_distribution(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Distribution:
    """Exercise real Git acquisition without network or writes in the checkout."""
    repository = tmp_path / "installer-repository"
    repository.mkdir()
    for name in ("scripts", "agents", "global", "hooks", "profiles"):
        shutil.copytree(REPO_ROOT / name, repository / name)
    shutil.copy2(INSTALLER, repository / "install.sh")
    shutil.copy2(REPO_ROOT / "AGENTS.md", repository / "AGENTS.md")
    raw = json.loads((REPO_ROOT / "codex-features.json").read_text())
    upstream = tmp_path / "upstream"
    upstream.mkdir()
    distribution = raw["skill_distribution"]
    for name in [*distribution["skills"], "cvgen-reference"]:
        skill = upstream / "skills" / name
        skill.mkdir(parents=True)
        (skill / "SKILL.md").write_text(f"---\nname: {name}\n---\n{name}\n")
    # The isolated installer trusts a synthetic generator commit for offline tests.
    outputs = {}
    roles = ("architect", "teacher", "researcher", "challenger", "experimenter")
    for role in roles:
        outputs[f"{role}.config.toml"] = f'model_instructions_file = "prompts/{role}.md"\n'
        outputs[f"prompts/{role}.md"] = f"{role} prompt\n\nshared guidance"
        outputs[f"bin/codex-{role}"] = "#!/bin/sh\necho fixture\n"
        outputs[f"skills/{role}/SKILL.md"] = "fixture skill"
    generator = upstream / "skills/agent-role-setup/scripts/install.py"
    generator.parent.mkdir(parents=True)
    generator.write_text(
        "import os, sys\nfrom pathlib import Path\n"
        "base = Path(os.environ['CODEX_HOME'])\n"
        "assert base.parent == Path.home()\n"
        "assert sys.argv[1:] == ['--scope','user','--builtin',sys.argv[4],'--no-action',"
        "'--skills-dir',str(base / 'skills'),'--apply']\n"
        f"for name, content in {outputs!r}.items():\n"
        "    if sys.argv[4] not in name: continue\n"
        "    (base / name).parent.mkdir(parents=True, exist_ok=True)\n"
        "    (base / name).write_text(content)\n"
    )
    for name in ("agent-role-setup", "agent-role-launch"):
        skill = upstream / "skills" / name
        skill.mkdir(exist_ok=True)
        (skill / "SKILL.md").write_text(name)
        outputs[f"skills/{name}/SKILL.md"] = name
    assets = upstream / "skills/agent-role-setup/assets"
    assets.mkdir()
    for name in (*roles, "delegation"):
        content = "shared guidance" if name == "delegation" else f"{name} prompt"
        asset = assets / f"{name}.md"
        asset.write_text(content)
        outputs[str(asset.relative_to(upstream))] = content
    outputs["skills/agent-role-setup/scripts/install.py"] = generator.read_text()
    subprocess.run(["git", "init", "-q", str(upstream)], check=True)
    subprocess.run(["git", "-C", str(upstream), "add", "."], check=True)
    subprocess.run([
        "git", "-C", str(upstream), "-c", "user.name=Test",
        "-c", "user.email=test@example.invalid", "commit", "-qm", "fixture",
    ], check=True)
    distribution["revision"] = subprocess.check_output(
        ["git", "-C", str(upstream), "rev-parse", "HEAD"], text=True,
    ).strip()
    generator.write_text("raise AssertionError('dirty worktree executed')")
    hashes = {k: hashlib.sha256(v.encode()).hexdigest() for k, v in outputs.items()}
    with (repository / "scripts/architect_bundle.py").open("a") as module:
        module.write(f"\nREVISION = {distribution['revision']!r}\nSHA256 = {hashes!r}\n")
    git_config = tmp_path / "gitconfig"
    git_config.write_text(
        f'[url "{upstream.as_uri()}"]\n'
        f'    insteadOf = {distribution["repository"]}\n'
    )
    monkeypatch.setenv("GIT_CONFIG_GLOBAL", str(git_config))
    monkeypatch.setenv("GIT_CONFIG_NOSYSTEM", "1")
    monkeypatch.setenv("GIT_ALLOW_PROTOCOL", "file")
    (repository / "codex-features.json").write_text(json.dumps(raw))
    # Load the expanded inventory with the same fixture pin as the child process.
    with monkeypatch.context() as patch:
        patch.setattr("scripts.architect_bundle.REVISION", distribution["revision"])
        return Distribution(repository, upstream, load_manifest(repository / "codex-features.json"))


def run_installer(
    codex_home: Path, *args: str, repo_root: Path = REPO_ROOT,
) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [str(repo_root / "install.sh"), "--codex-home", str(codex_home), *args],
        cwd=repo_root,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        check=False,
    )


def write_state(
    codex_home: Path,
    features: dict[str, object],
    *,
    repo_root: Path | None = None,
) -> Path:
    path = codex_home / STATE_RELATIVE
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(
            {
                "schema_version": 1,
                "repo_root": str(repo_root or REPO_ROOT),
                "manifest": str(REPO_ROOT / "codex-features.json"),
                "features": features,
            }
        ),
        encoding="utf-8",
    )
    return path


def stale_feature(target: str = "skills/retired-tool") -> dict[str, object]:
    return {
        "retired-feature": {
            "version": "1.0.0",
            "links": [{"source": "skills/retired-tool", "target": target}],
        }
    }


def test_fresh_default_install_uses_only_default_manifest_features(
    isolated_distribution: Distribution,
) -> None:
    with tempfile.TemporaryDirectory() as directory:
        codex_home = Path(directory) / "codex-home"

        completed = isolated_distribution.run(codex_home)

        assert completed.returncode == 0, completed.stderr
        state = json.loads((codex_home / STATE_RELATIVE).read_text(encoding="utf-8"))
        expected = {
            name
            for name, feature in isolated_distribution.manifest["features"].items()
            if feature.get("default_enabled", True) is not False
        }
        assert set(state["features"]) == expected
        assert not (codex_home / "hooks.json").exists()
        assert not (codex_home / "skills/cvgen-reference").exists()

        for name in expected:
            for link in isolated_distribution.manifest["features"][name]["links"]:
                target = codex_home / link["target"]
                source = isolated_distribution.repo_root / link["source"]
                assert target.is_symlink()
                assert target.resolve() == source.resolve()


def test_installed_owner_command_recognizes_the_global_instructions() -> None:
    with tempfile.TemporaryDirectory() as directory:
        codex_home = Path(directory) / "codex-home"
        installed = run_installer(
            codex_home,
            "--feature",
            "global-instructions",
        )
        command = codex_home / "bin" / "codex-owner"

        inspected = subprocess.run(
            [
                str(command),
                "--codex-home",
                str(codex_home),
                str(codex_home / "AGENTS.md"),
            ],
            cwd=REPO_ROOT,
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            check=False,
        )

        assert installed.returncode == 0, installed.stderr
        assert inspected.returncode == 0, inspected.stderr
        assert "owner: codex-config" in inspected.stdout
        version = MANIFEST["features"]["global-instructions"]["version"]
        assert f"feature: global-instructions {version}" in inspected.stdout


@pytest.mark.parametrize(("role", "name"), [
    ("architect", "architecture-profile"),
    ("teacher", "teacher-profile"),
    ("researcher", "researcher-profile"),
    ("challenger", "challenger-profile"),
    ("experimenter", "experimenter-profile"),
])
def test_role_installs_executable_command_and_reports_ownership(
    tmp_path: Path, isolated_distribution: Distribution, role: str, name: str,
) -> None:
    codex_home = tmp_path / "codex-home"
    dist = isolated_distribution
    installed = dist.run(codex_home, "--feature", name)
    assert installed.returncode == 0, installed.stderr

    command = codex_home / f"bin/codex-{role}"
    assert command.is_symlink()
    revision = dist.manifest["skill_distribution"]["revision"]
    bundle = dist.repo_root / ".skill-sources" / f"architect-{revision}"
    assert command.resolve() == bundle / f"bin/codex-{role}"
    assert subprocess.check_output([command], text=True).strip() == "fixture"
    assert os.access(command, os.X_OK)
    state = json.loads((codex_home / STATE_RELATIVE).read_text(encoding="utf-8"))
    feature = dist.manifest["features"][name]
    assert set(state["features"]) == {"agent-role-tools", name}
    assert state["features"][name]["version"] == feature["version"]
    assert state["features"][name]["links"] == feature["links"]

    status = dist.run(codex_home, "--status")
    assert status.returncode == 0, status.stderr
    assert f'{name} {feature["version"]}' in status.stdout
    assert "stale-" not in status.stdout
    inspected = subprocess.run(
        [
            str(dist.repo_root / "scripts/codex_owner.py"),
            "--codex-home", str(codex_home), str(command),
        ],
        cwd=REPO_ROOT, text=True, capture_output=True, check=False,
    )
    assert inspected.returncode == 0, inspected.stderr
    assert "owner: https://github.com/alacasse/skills.git" in inspected.stdout
    assert f'feature: {name} {feature["version"]}' in inspected.stdout


def test_custom_agents_install_preserves_personal_config_and_disabled_hooks(
    tmp_path: Path,
    isolated_distribution: Distribution,
) -> None:
    codex_home = tmp_path / "codex-home"
    codex_home.mkdir()
    config = codex_home / "config.toml"
    config.write_text(
        '# Personal choices stay outside installer ownership.\n'
        'model = "gpt-6-astra"\nmodel_reasoning_effort = "xhigh"\n'
        'service_tier = "priority"\n\n[agents]\n'
        'default_subagent_model = "gpt-6.1-sol"\n'
        'default_subagent_reasoning_effort = "low"\n',
        encoding="utf-8",
    )
    hooks = codex_home / "hooks.json"
    hooks.write_text('{"hooks": {}}\n', encoding="utf-8")
    before_config, before_hooks = config.read_bytes(), hooks.read_bytes()

    preview = isolated_distribution.run(codex_home, "--feature", "custom-agents", "--dry-run")
    assert preview.returncode == 0, preview.stderr
    assert not (codex_home / "agents").exists()
    assert not (codex_home / STATE_RELATIVE).exists()

    for _ in range(2):
        installed = isolated_distribution.run(codex_home, "--feature", "custom-agents")
        assert installed.returncode == 0, installed.stderr
        assert config.read_bytes() == before_config
        assert not config.is_symlink()
        assert hooks.read_bytes() == before_hooks
        for name in ("codebase_investigator", "import_topology_reviewer", "reviewer", "writer"):
            target = codex_home / "agents" / f"{name}.toml"
            assert target.is_symlink()
            assert target.resolve() == isolated_distribution.repo_root / "agents" / f"{name}.toml"
        state = json.loads((codex_home / STATE_RELATIVE).read_text(encoding="utf-8"))
        assert set(state["features"]) == {"custom-agents", "test-quality-review"}
        assert (codex_home / "skills/test-quality-review/SKILL.md").is_file()
        assert state["features"]["custom-agents"]["version"] == (
            isolated_distribution.manifest["features"]["custom-agents"]["version"]
        )


def test_dry_run_does_not_create_the_codex_home() -> None:
    with tempfile.TemporaryDirectory() as directory:
        codex_home = Path(directory) / "not-created"

        completed = run_installer(codex_home, "--dry-run")

        assert completed.returncode == 0, completed.stderr
        assert "dry-run: installed feature state was not written" in completed.stdout
        assert not codex_home.exists()


def test_all_installs_the_opt_in_notification_feature(
    isolated_distribution: Distribution,
) -> None:
    with tempfile.TemporaryDirectory() as directory:
        codex_home = Path(directory) / "codex-home"

        completed = isolated_distribution.run(codex_home, "--all")

        assert completed.returncode == 0, completed.stderr
        assert (codex_home / "hooks.json").is_symlink()
        assert not (codex_home / "skills/cvgen-reference").exists()
        state = json.loads((codex_home / STATE_RELATIVE).read_text(encoding="utf-8"))
        assert set(state["features"]) == set(isolated_distribution.manifest["features"])
        for feature in isolated_distribution.manifest["features"].values():
            for link in feature["links"]:
                target = codex_home / link["target"]
                source = isolated_distribution.repo_root / link["source"]
                assert target.is_symlink()
                assert target.resolve() == source.resolve()


def test_status_identifies_removed_features_and_links() -> None:
    with tempfile.TemporaryDirectory() as directory:
        codex_home = Path(directory) / "codex-home"
        write_state(codex_home, stale_feature())

        completed = run_installer(codex_home, "--status")

        assert completed.returncode == 0, completed.stderr
        assert "retired-feature 1.0.0 [stale feature]" in completed.stdout
        assert "stale-link retired-feature" in completed.stdout
        assert str(codex_home / "skills" / "retired-tool") in completed.stdout


def test_prune_removes_only_an_exact_recorded_symlink() -> None:
    with tempfile.TemporaryDirectory() as directory:
        codex_home = Path(directory) / "codex-home"
        state_path = write_state(codex_home, stale_feature())
        target = codex_home / "skills" / "retired-tool"
        target.parent.mkdir(parents=True)
        target.symlink_to(REPO_ROOT / "skills" / "retired-tool")

        completed = run_installer(codex_home, "--prune")

        assert completed.returncode == 0, completed.stderr
        assert not target.is_symlink()
        state = json.loads(state_path.read_text(encoding="utf-8"))
        assert state["features"] == {}
        assert "reconciled_at" in state


def test_prune_dry_run_preserves_link_and_state() -> None:
    with tempfile.TemporaryDirectory() as directory:
        codex_home = Path(directory) / "codex-home"
        state_path = write_state(codex_home, stale_feature())
        original_state = state_path.read_text(encoding="utf-8")
        target = codex_home / "skills" / "retired-tool"
        target.parent.mkdir(parents=True)
        target.symlink_to(REPO_ROOT / "skills" / "retired-tool")

        completed = run_installer(codex_home, "--prune", "--dry-run")

        assert completed.returncode == 0, completed.stderr
        assert target.is_symlink()
        assert state_path.read_text(encoding="utf-8") == original_state


def test_prune_refuses_retargeted_symlink_before_any_change() -> None:
    with tempfile.TemporaryDirectory() as directory:
        root = Path(directory)
        codex_home = root / "codex-home"
        state_path = write_state(codex_home, stale_feature())
        original_state = state_path.read_text(encoding="utf-8")
        foreign = root / "foreign"
        foreign.mkdir()
        target = codex_home / "skills" / "retired-tool"
        target.parent.mkdir(parents=True)
        target.symlink_to(foreign)

        completed = run_installer(codex_home, "--prune")

        assert completed.returncode == 1
        assert "stale managed links require manual resolution" in completed.stderr
        assert target.is_symlink()
        assert target.resolve() == foreign.resolve()
        assert state_path.read_text(encoding="utf-8") == original_state


def test_prune_reconciles_a_removed_link_inside_a_surviving_feature() -> None:
    with tempfile.TemporaryDirectory() as directory:
        codex_home = Path(directory) / "codex-home"
        current_links = MANIFEST["features"]["custom-agents"]["links"]
        old_links = [
            *current_links,
            {"source": "agents/retired_agent.toml", "target": "agents/retired_agent.toml"},
        ]
        state_path = write_state(
            codex_home,
            {
                "custom-agents": {
                    "version": "1.0.0",
                    "links": old_links,
                }
            },
        )
        stale_target = codex_home / "agents" / "retired_agent.toml"
        stale_target.parent.mkdir(parents=True)
        stale_target.symlink_to(REPO_ROOT / "agents" / "retired_agent.toml")

        completed = run_installer(codex_home, "--prune")

        assert completed.returncode == 0, completed.stderr
        state = json.loads(state_path.read_text(encoding="utf-8"))
        assert state["features"]["custom-agents"]["links"] == current_links
        assert not stale_target.is_symlink()


def test_install_blocks_before_stale_state_can_be_overwritten() -> None:
    with tempfile.TemporaryDirectory() as directory:
        codex_home = Path(directory) / "codex-home"
        state_path = write_state(codex_home, stale_feature())
        original_state = state_path.read_text(encoding="utf-8")

        completed = run_installer(codex_home)

        assert completed.returncode == 1
        assert "run --status and --prune" in completed.stderr
        assert state_path.read_text(encoding="utf-8") == original_state


def test_existing_invalid_state_fails_closed_without_installing() -> None:
    invalid_states = (
        "not json\n",
        "[]\n",
        "{}\n",
        '{"features": []}\n',
    )
    for raw_state in invalid_states:
        with tempfile.TemporaryDirectory() as directory:
            codex_home = Path(directory) / "codex-home"
            state_path = codex_home / STATE_RELATIVE
            state_path.parent.mkdir(parents=True)
            state_path.write_text(raw_state, encoding="utf-8")

            completed = run_installer(codex_home)

            assert completed.returncode == 1
            assert "installed state" in completed.stderr
            assert state_path.read_text(encoding="utf-8") == raw_state
            assert not (codex_home / "AGENTS.md").exists()


def test_install_retargets_an_exact_previously_managed_source() -> None:
    with tempfile.TemporaryDirectory() as directory:
        codex_home = Path(directory) / "codex-home"
        state_path = write_state(
            codex_home,
            {
                "global-instructions": {
                    "version": "2.0.1",
                    "links": [{"source": "AGENTS.md", "target": "AGENTS.md"}],
                }
            },
        )
        target = codex_home / "AGENTS.md"
        target.symlink_to(REPO_ROOT / "AGENTS.md")

        completed = run_installer(
            codex_home,
            "--feature",
            "global-instructions",
        )

        assert completed.returncode == 0, completed.stderr
        version = MANIFEST["features"]["global-instructions"]["version"]
        assert f"global-instructions 2.0.1 -> {version}" in completed.stdout
        assert "retarget" in completed.stdout
        assert target.resolve() == (REPO_ROOT / "global" / "AGENTS.md").resolve()
        assert (codex_home / "bin" / "codex-owner").is_symlink()
        state = json.loads(state_path.read_text(encoding="utf-8"))
        assert state["features"]["global-instructions"]["links"] == [
            {"source": "global/AGENTS.md", "target": "AGENTS.md"},
            {"source": "scripts/codex_owner.py", "target": "bin/codex-owner"},
        ]


def test_retarget_dry_run_preserves_the_previous_link_and_state() -> None:
    with tempfile.TemporaryDirectory() as directory:
        codex_home = Path(directory) / "codex-home"
        state_path = write_state(
            codex_home,
            {
                "global-instructions": {
                    "version": "2.0.1",
                    "links": [{"source": "AGENTS.md", "target": "AGENTS.md"}],
                }
            },
        )
        original_state = state_path.read_text(encoding="utf-8")
        target = codex_home / "AGENTS.md"
        target.symlink_to(REPO_ROOT / "AGENTS.md")

        completed = run_installer(
            codex_home,
            "--feature",
            "global-instructions",
            "--dry-run",
        )

        assert completed.returncode == 0, completed.stderr
        assert "retarget" in completed.stdout
        assert target.resolve() == (REPO_ROOT / "AGENTS.md").resolve()
        assert not (codex_home / "bin" / "codex-owner").exists()
        assert state_path.read_text(encoding="utf-8") == original_state


def test_install_refuses_to_retarget_a_foreign_symlink() -> None:
    with tempfile.TemporaryDirectory() as directory:
        root = Path(directory)
        codex_home = root / "codex-home"
        state_path = write_state(
            codex_home,
            {
                "global-instructions": {
                    "version": "2.0.1",
                    "links": [{"source": "AGENTS.md", "target": "AGENTS.md"}],
                }
            },
        )
        original_state = state_path.read_text(encoding="utf-8")
        foreign = root / "foreign"
        foreign.mkdir()
        target = codex_home / "AGENTS.md"
        target.symlink_to(foreign)

        completed = run_installer(
            codex_home,
            "--feature",
            "global-instructions",
        )

        assert completed.returncode == 1
        assert "not managed by this manifest" in completed.stderr
        assert target.resolve() == foreign.resolve()
        assert state_path.read_text(encoding="utf-8") == original_state
        assert not (codex_home / "bin" / "codex-owner").exists()


def test_install_preflights_every_target_before_retargeting() -> None:
    with tempfile.TemporaryDirectory() as directory:
        root = Path(directory)
        codex_home = root / "codex-home"
        state_path = write_state(
            codex_home,
            {
                "global-instructions": {
                    "version": "2.0.1",
                    "links": [{"source": "AGENTS.md", "target": "AGENTS.md"}],
                }
            },
        )
        original_state = state_path.read_text(encoding="utf-8")
        instructions_target = codex_home / "AGENTS.md"
        instructions_target.symlink_to(REPO_ROOT / "AGENTS.md")
        foreign = root / "foreign-owner"
        foreign.write_text("foreign\n", encoding="utf-8")
        owner_target = codex_home / "bin" / "codex-owner"
        owner_target.parent.mkdir(parents=True)
        owner_target.symlink_to(foreign)

        completed = run_installer(
            codex_home,
            "--feature",
            "global-instructions",
        )

        assert completed.returncode == 1
        assert "not managed by this manifest" in completed.stderr
        assert instructions_target.resolve() == (REPO_ROOT / "AGENTS.md").resolve()
        assert owner_target.resolve() == foreign.resolve()
        assert state_path.read_text(encoding="utf-8") == original_state
        assert not list(codex_home.rglob("*.backup-*"))


def test_install_refuses_a_malformed_previous_source_record() -> None:
    with tempfile.TemporaryDirectory() as directory:
        codex_home = Path(directory) / "codex-home"
        state_path = write_state(
            codex_home,
            {
                "global-instructions": {
                    "version": "2.0.1",
                    "links": [{"target": "AGENTS.md"}],
                }
            },
        )
        original_state = state_path.read_text(encoding="utf-8")
        target = codex_home / "AGENTS.md"
        target.symlink_to(REPO_ROOT / "AGENTS.md")

        completed = run_installer(
            codex_home,
            "--feature",
            "global-instructions",
        )

        assert completed.returncode == 1
        assert "installed link source" in completed.stderr
        assert target.resolve() == (REPO_ROOT / "AGENTS.md").resolve()
        assert state_path.read_text(encoding="utf-8") == original_state
        assert not (codex_home / "bin" / "codex-owner").exists()


def test_install_converges_metadata_for_a_version_only_upgrade() -> None:
    with tempfile.TemporaryDirectory() as directory:
        root = Path(directory)
        codex_home = root / "codex-home"
        manifest = json.loads((REPO_ROOT / "codex-features.json").read_text())
        feature = manifest["features"]["global-instructions"]
        feature["version"] = "99.0.0"
        feature["description"] = "Updated global instructions metadata."
        manifest_path = root / "version-only-manifest.json"
        manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
        state_path = write_state(
            codex_home,
            {
                "global-instructions": {
                    "version": "98.0.0",
                    "description": "Stale metadata.",
                    "links": feature["links"],
                }
            },
        )
        for link in feature["links"]:
            target = codex_home / link["target"]
            target.parent.mkdir(parents=True, exist_ok=True)
            target.symlink_to(REPO_ROOT / link["source"])

        args = ("--manifest", str(manifest_path), "--feature", "global-instructions")
        original_state = state_path.read_bytes()
        preview = run_installer(codex_home, *args, "--dry-run")
        assert preview.returncode == 0, preview.stderr
        assert "global-instructions 98.0.0 -> 99.0.0" in preview.stdout
        assert state_path.read_bytes() == original_state

        completed = run_installer(codex_home, *args)
        assert completed.returncode == 0, completed.stderr
        for link in feature["links"]:
            target = codex_home / link["target"]
            assert target.is_symlink()
            assert target.resolve() == (REPO_ROOT / link["source"]).resolve()
        state = json.loads(state_path.read_text(encoding="utf-8"))
        assert state["features"]["global-instructions"] == {
            "version": feature["version"],
            "description": feature["description"],
            "links": feature["links"],
        }


def test_prune_reconciles_a_target_adopted_by_another_feature() -> None:
    with tempfile.TemporaryDirectory() as directory:
        codex_home = Path(directory) / "codex-home"
        state_path = write_state(
            codex_home,
            {
                "retired-feature": {
                    "version": "1.0.0",
                    "links": [
                        {
                            "source": "skills/retired-tool",
                            "target": "AGENTS.md",
                        }
                    ],
                }
            },
        )
        target = codex_home / "AGENTS.md"
        target.parent.mkdir(parents=True, exist_ok=True)
        target.symlink_to(REPO_ROOT / "global" / "AGENTS.md")

        pruned = run_installer(codex_home, "--prune")

        assert pruned.returncode == 0, pruned.stderr
        assert "target is claimed by the current manifest" in pruned.stdout
        assert target.is_symlink()
        state = json.loads(state_path.read_text(encoding="utf-8"))
        assert state["features"] == {}

        installed = run_installer(codex_home, "--feature", "global-instructions")
        assert installed.returncode == 0, installed.stderr
        assert target.resolve() == (REPO_ROOT / "global" / "AGENTS.md").resolve()


def test_force_backs_up_a_real_file_conflict() -> None:
    with tempfile.TemporaryDirectory() as directory:
        codex_home = Path(directory) / "codex-home"
        target = codex_home / "AGENTS.md"
        target.parent.mkdir(parents=True)
        target.write_text("local instructions\n", encoding="utf-8")

        blocked = run_installer(codex_home, "--feature", "global-instructions")
        forced = run_installer(
            codex_home,
            "--feature",
            "global-instructions",
            "--force",
        )

        assert blocked.returncode == 1
        assert forced.returncode == 0, forced.stderr
        assert target.is_symlink()
        backups = list(codex_home.glob("AGENTS.md.backup-*"))
        assert len(backups) == 1
        assert backups[0].read_text(encoding="utf-8") == "local instructions\n"


def test_single_external_skill_install_is_pinned_and_repeatable(
    tmp_path: Path, isolated_distribution: Distribution,
) -> None:
    codex_home = tmp_path / "codex-home"
    name = "test-quality-review"
    for _ in range(2):
        completed = isolated_distribution.run(codex_home, "--feature", name)
        assert completed.returncode == 0, completed.stderr
        state = json.loads((codex_home / STATE_RELATIVE).read_text())
        assert set(state["features"]) == {name}
        target = codex_home / "skills" / name
        assert target.is_symlink()
        assert (target / "SKILL.md").is_file()
        link = isolated_distribution.manifest["features"][name]["links"][0]
        assert target.resolve() == isolated_distribution.repo_root / link["source"]
        revision = isolated_distribution.manifest["skill_distribution"]["revision"]
        checkout = isolated_distribution.repo_root / ".skill-sources" / revision
        assert subprocess.check_output(
            ["git", "-C", str(checkout), "rev-parse", "HEAD"], text=True,
        ).strip() == revision


@pytest.mark.parametrize("arguments", [("--list",), ("--status",), ("--dry-run",)])
def test_preview_commands_do_not_fetch_or_create_cache(
    tmp_path: Path, arguments: tuple[str, ...],
    isolated_distribution: Distribution,
) -> None:
    codex_home = tmp_path / "not-created"
    # The revision is unavailable: these commands must not try to acquire it.
    manifest_path = isolated_distribution.repo_root / "codex-features.json"
    raw = json.loads(manifest_path.read_text())
    raw["skill_distribution"]["revision"] = "0" * 40
    manifest_path.write_text(json.dumps(raw))
    completed = isolated_distribution.run(codex_home, *arguments)
    assert completed.returncode == 0, completed.stderr
    assert not codex_home.exists()
    assert not (isolated_distribution.repo_root / ".skill-sources").exists()


def test_unavailable_skill_revision_preserves_installed_links_and_state(
    tmp_path: Path, isolated_distribution: Distribution,
) -> None:
    codex_home = tmp_path / "codex-home"
    installed = isolated_distribution.run(codex_home, "--feature", "global-instructions")
    assert installed.returncode == 0, installed.stderr
    state_path = codex_home / STATE_RELATIVE
    before = state_path.read_bytes()
    target = codex_home / "AGENTS.md"
    previous_source = target.readlink()
    manifest_path = isolated_distribution.repo_root / "codex-features.json"
    raw = json.loads(manifest_path.read_text())
    raw["skill_distribution"]["revision"] = "0" * 40
    manifest_path.write_text(json.dumps(raw))

    failed = isolated_distribution.run(codex_home)

    assert failed.returncode == 1
    assert state_path.read_bytes() == before
    assert target.is_symlink() and target.readlink() == previous_source
    assert not (codex_home / "agents").exists()
    assert not (codex_home / "skills").exists()
    assert not (isolated_distribution.repo_root / ".skill-sources" / ("0" * 40)).exists()


def test_revision_upgrade_preserves_an_independently_installed_skill(
    tmp_path: Path, isolated_distribution: Distribution,
) -> None:
    distribution = isolated_distribution
    codex_home = tmp_path / "codex-home"
    first, second = distribution.manifest["skill_distribution"]["skills"][:2]
    installed = distribution.run(codex_home, "--feature", f"{first},{second}")
    assert installed.returncode == 0, installed.stderr
    first_target = codex_home / "skills" / first
    second_target = codex_home / "skills" / second
    old_first_source, old_second_source = first_target.resolve(), second_target.resolve()
    (distribution.upstream / "skills" / first / "SKILL.md").write_text("new revision\n")
    subprocess.run(["git", "-C", str(distribution.upstream), "add", "."], check=True)
    subprocess.run([
        "git", "-C", str(distribution.upstream), "-c", "user.name=Test",
        "-c", "user.email=test@example.invalid", "commit", "-qm", "update skill",
    ], check=True)
    revision = subprocess.check_output(
        ["git", "-C", str(distribution.upstream), "rev-parse", "HEAD"], text=True,
    ).strip()
    manifest_path = distribution.repo_root / "codex-features.json"
    raw = json.loads(manifest_path.read_text())
    raw["skill_distribution"]["revision"] = revision
    manifest_path.write_text(json.dumps(raw))

    updated = distribution.run(codex_home, "--feature", first)

    assert updated.returncode == 0, updated.stderr
    assert first_target.resolve() != old_first_source
    assert (first_target / "SKILL.md").read_text() == "new revision\n"
    assert second_target.resolve() == old_second_source
    assert (second_target / "SKILL.md").is_file()
    assert (old_first_source / "SKILL.md").is_file()
    state = json.loads((codex_home / STATE_RELATIVE).read_text())
    assert state["features"][first]["version"] == revision
    assert state["features"][second]["version"] == distribution.manifest["skill_distribution"]["revision"]


@pytest.mark.parametrize("legacy", [True, False])
def test_architect_upgrade_preserves_conflicts_and_recorded_ownership(
    tmp_path: Path, isolated_distribution: Distribution, legacy: bool,
) -> None:
    dist = isolated_distribution
    home = tmp_path / "home"
    name = "architecture-profile"
    current = dist.manifest["features"][name]["links"]
    old = [
        {"source": source, "target": link["target"]}
        for source, link in zip(
            ("profiles/architect.config.toml", "profiles/prompts/architect.md", "scripts/codex_architect.py"),
            current,
        )
    ] if legacy else [
        {"source": ".skill-sources/architect-" + "b" * 40 + "/" + link["target"],
         "target": link["target"]}
        for link in current
    ]
    for link in old:
        source = dist.repo_root / link["source"]
        source.parent.mkdir(parents=True, exist_ok=True)
        source.touch()
        target = home / link["target"]
        target.parent.mkdir(parents=True, exist_ok=True)
        target.symlink_to(source)
    state = write_state(home, {name: {"version": "1.2.1", "links": old}}, repo_root=dist.repo_root)
    before = state.read_bytes()
    paths = [home / link["target"] for link in old]
    reports = json.loads(subprocess.check_output([
        dist.repo_root / "scripts/codex_owner.py", "--codex-home", home, "--json", *paths,
    ]))
    for report in reports:
        assert report["status"] == "linked_previous_revision"
        assert report["installed_version"] == "1.2.1"
        assert report["owner"] == ("codex-config" if legacy else "https://github.com/alacasse/skills.git")
    if legacy:
        # Updating the checkout removes the old files before the installer runs.
        for link in old:
            (dist.repo_root / link["source"]).unlink()
        assert all(path.is_symlink() and not path.exists() for path in paths)
    args = ("--feature", name)
    assert "retarget" in dist.run(home, *args, "--dry-run").stdout
    version = dist.manifest["features"][name]["version"]
    assert f"1.2.1 (manifest: {version})" in dist.run(home, "--status").stdout
    assert state.read_bytes() == before

    skill = home / "skills/architect"
    if legacy:
        skill.mkdir(parents=True)
        (skill / "personal").write_text("keep")
        blocked = dist.run(home, *args)
        assert blocked.returncode == 1 and "not managed" in blocked.stderr
        assert (skill / "personal").read_text() == "keep"
        assert state.read_bytes() == before
        assert paths[0].resolve() == dist.repo_root / old[0]["source"]
        skill.rename(tmp_path / "preserved")

    updated = dist.run(home, *args)
    assert updated.returncode == 0, updated.stderr
    for link in current:
        assert (home / link["target"]).resolve() == dist.repo_root / link["source"]
    assert json.loads(state.read_text())["features"][name]["links"] == current

    # A retired feature can be pruned without deleting a user's replacement.
    manifest = dist.repo_root / "codex-features.json"
    raw = json.loads(manifest.read_text())
    for role in (
        "agent-role-tools", "teacher-profile", "researcher-profile",
        "challenger-profile", "experimenter-profile",
    ):
        del raw["features"][role]
    del raw["project_action"], raw["features"][name], raw["skill_distribution"]["architect"]
    manifest.write_text(json.dumps(raw))
    skill.unlink()
    skill.mkdir()
    assert "stale-link" in dist.run(home, "--status").stdout
    assert dist.run(home, "--prune").returncode == 1
    assert skill.is_dir() and paths[0].is_symlink()
    skill.rename(tmp_path / "personal")
    assert dist.run(home, "--prune").returncode == 0
    assert not paths[0].is_symlink() and (tmp_path / "personal").is_dir()


@pytest.mark.parametrize("change", ["modified", "redirect", "extra", "mode", "hardlink"])
def test_architect_cache_is_verified_offline_before_reuse(
    tmp_path: Path, isolated_distribution: Distribution, change: str,
) -> None:
    dist = isolated_distribution
    home = tmp_path / "first"
    args = ("--feature", "architecture-profile")
    assert dist.run(home, *args).returncode == 0
    command = (home / "bin/codex-architect").resolve()
    dist.upstream.rename(tmp_path / "offline")
    assert dist.run(home, *args).returncode == 0
    if change == "modified":
        command.write_text("unexpected")
    elif change == "redirect":
        moved = command.with_name("other")
        command.rename(moved)
        command.symlink_to(moved)
    elif change == "extra":
        (home / "skills/architect/extra").touch()
    elif change == "mode":
        command.chmod(0o644)
    else:
        (tmp_path / "alias").hardlink_to(command)
    new = tmp_path / "second"
    failed = dist.run(new, *args)
    assert failed.returncode == 1 and "Architect bundle" in failed.stderr
    assert not new.exists()


@pytest.mark.parametrize("role", ["teacher", "researcher", "challenger", "experimenter"])
def test_role_release_partial_upgrade_and_missing_launch(
    tmp_path: Path, isolated_distribution: Distribution, role: str,
) -> None:
    dist = isolated_distribution
    home = tmp_path / "home"
    profiles = (
        "architecture-profile,teacher-profile,researcher-profile,"
        "challenger-profile,experimenter-profile"
    )
    assert dist.run(home, "--feature", profiles).returncode == 0
    assert dist.run(home, "--feature", "agent-role-tools").returncode == 0
    path = home / STATE_RELATIVE
    state = json.loads(path.read_text())
    consumer = state["features"][f"{role}-profile"]
    consumer["links"][0]["source"] = f"previous/{role}.config.toml"
    target = home / f"{role}.config.toml"
    target.unlink()
    target.symlink_to(dist.repo_root / consumer["links"][0]["source"])
    path.write_text(json.dumps(state))
    for args in (["--dry-run"], []):
        blocked = dist.run(home, "--feature", "architecture-profile", *args)
        assert blocked.returncode == 1 and f"include --feature {role}-profile" in blocked.stderr
        assert json.loads(path.read_text()) == state
    assert dist.run(home, "--feature", profiles).returncode == 0
    launch = home / "skills/agent-role-launch"
    launch.unlink()
    assert "missing or conflicting: skills/agent-role-launch" in dist.run(home, "--status").stdout
    assert dist.run(home, "--feature", profiles).returncode == 0
    (launch / "SKILL.md").unlink()
    for args in (["--dry-run"], []):
        failed = dist.run(home, "--feature", profiles, *args)
        assert failed.returncode == 1 and "incomplete" in failed.stderr


@pytest.mark.parametrize("skill", [
    "teacher", "researcher", "challenger", "experimenter", "agent-role-setup", "agent-role-launch",
])
def test_personal_role_discovery_conflict(
    tmp_path: Path, isolated_distribution: Distribution, monkeypatch: pytest.MonkeyPatch, skill: str,
) -> None:
    monkeypatch.setenv("HOME", str(tmp_path))
    home = tmp_path / ".codex"
    personal = tmp_path / ".agents/skills" / skill
    personal.mkdir(parents=True)
    (personal / "SKILL.md").write_text("personal")
    profile = "teacher-profile" if skill.startswith("agent-role-") else f"{skill}-profile"
    blocked = isolated_distribution.run(home, "--feature", profile)
    assert blocked.returncode == 1 and "duplicate skill" in blocked.stderr
    assert not home.exists()
    assert (personal / "SKILL.md").read_text() == "personal"


@pytest.mark.parametrize("during_retarget", [True, False])
def test_interrupted_role_switch_restores_shortcuts_before_tools(
    tmp_path: Path, isolated_distribution: Distribution, monkeypatch: pytest.MonkeyPatch,
    during_retarget: bool,
) -> None:
    from scripts import architect_bundle, install_codex_config as installer

    dist = isolated_distribution
    home = tmp_path / "home"
    assert dist.run(home, "--feature", "architecture-profile").returncode == 0
    state = home / STATE_RELATIVE
    old = json.loads(state.read_text())
    revision = dist.manifest["skill_distribution"]["revision"]
    for feature in old["features"].values():
        for link in feature["links"]:
            link["source"] = link["source"].replace(revision, "a" * 40)
            target = home / link["target"]
            target.unlink()
            target.symlink_to(dist.repo_root / link["source"])
    state.write_text(json.dumps(old))
    before = state.read_bytes()
    originals = {p: p.readlink() for p in home.rglob("*") if p.is_symlink()}
    monkeypatch.setattr(architect_bundle, "REVISION", revision)
    monkeypatch.setattr(architect_bundle, "ensure", lambda *_: None)  # verified by dist.run
    removed = []
    unlink = Path.unlink

    def observe(path):
        unlink(path)
        if during_retarget and path == home / "skills/architect":
            raise KeyboardInterrupt
        removed.append(path)

    def interrupt(*_):
        assert not during_retarget and (home / "skills/experimenter").is_symlink()
        removed.clear()
        raise KeyboardInterrupt

    monkeypatch.setattr(installer, "write_state", interrupt)
    with monkeypatch.context() as patch:
        patch.setattr(Path, "unlink", observe)
        for _ in range(2):
            with pytest.raises(KeyboardInterrupt):
                installer.install_features(
                    dist.repo_root, home, dist.repo_root / "codex-features.json", dist.manifest,
                    ["agent-role-tools", "architecture-profile", "teacher-profile",
                     "researcher-profile", "challenger-profile", "experimenter-profile"],
                    dry_run=False, force=False,
                )
            assert state.read_bytes() == before
            assert {p: p.readlink() for p in home.rglob("*") if p.is_symlink()} == originals
            if not during_retarget:
                assert removed[0] == home / "skills/experimenter"
                assert home / "skills/challenger" in removed[:-2]
                assert home / "skills/researcher" in removed[:-2]
                assert home / "skills/teacher" in removed[:-2]
                assert removed[-2:] == [home / "skills/agent-role-launch", home / "skills/agent-role-setup"]
