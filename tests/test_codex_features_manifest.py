from __future__ import annotations

import json
import tomllib
from argparse import Namespace
from pathlib import Path
from typing import Any

import pytest

from scripts import architect_bundle
from scripts.install_codex_config import (
    InstallError,
    expand_feature_dependencies,
    load_manifest,
    selected_feature_names,
    validate_manifest,
)


REPO_ROOT = Path(__file__).resolve().parents[1]
MANIFEST_PATH = REPO_ROOT / "codex-features.json"


def manifest() -> dict[str, Any]:
    return load_manifest(MANIFEST_PATH)


def test_manifest_is_complete_and_local_sources_exist() -> None:
    data = manifest()
    validate_manifest(REPO_ROOT, data)
    features = data["features"]

    assert set(features) == {
        "global-instructions",
        "custom-agents",
        "agent-notifications",
        "architecture-profile",
        "teacher-profile",
        "researcher-profile",
        "challenger-profile",
        "experimenter-profile",
        "agent-role-tools",
        *data["skill_distribution"]["skills"],
    }

    targets: list[str] = []
    sources: set[Path] = set()
    for feature in features.values():
        for link in feature["links"]:
            source = Path(link["source"])
            target = Path(link["target"])
            assert not source.is_absolute()
            assert not target.is_absolute()
            assert ".." not in source.parts
            assert ".." not in target.parts
            if source.parts[0] != ".skill-sources":
                assert (REPO_ROOT / source).exists()
            assert (REPO_ROOT / source).resolve().is_relative_to(REPO_ROOT.resolve())
            assert source.parts[0] not in {".agents", ".codex"}
            sources.add(source)
            targets.append(str(target))
    assert len(targets) == len(set(targets))
    assert Path("AGENTS.md") not in sources
    assert not (REPO_ROOT / ".codex" / "AGENTS.md").exists()


def test_manifest_rejects_a_source_symlink_that_escapes_the_repository(
    tmp_path: Path,
) -> None:
    external_source = tmp_path / "external-source"
    external_source.write_text("external\n", encoding="utf-8")
    repository = tmp_path / "repository"
    repository.mkdir()
    (repository / "escaped-source").symlink_to(external_source)
    data = {
        "schema_version": 1,
        "features": {
            "escaped": {
                "version": "1.0.0",
                "links": [
                    {"source": "escaped-source", "target": "escaped-target"}
                ],
            }
        },
    }

    with pytest.raises(InstallError, match="resolves outside the repository"):
        validate_manifest(repository, data)


def test_default_and_all_feature_selection() -> None:
    data = manifest()
    default_args = Namespace(feature=[], all_features=False)
    all_args = Namespace(feature=[], all_features=True)

    defaults = selected_feature_names(default_args, data)
    all_features = selected_feature_names(all_args, data)

    assert "agent-notifications" not in defaults
    assert "architecture-profile" in defaults
    assert "teacher-profile" not in defaults
    assert "researcher-profile" not in defaults
    assert "challenger-profile" not in defaults
    assert "experimenter-profile" not in defaults
    assert data["features"]["agent-role-tools"]["version"] == "1.3.0"
    roles = [
        "teacher-profile", "researcher-profile", "challenger-profile",
        "experimenter-profile", "architecture-profile",
    ]
    assert expand_feature_dependencies(roles, data["features"]) == ["agent-role-tools", *roles]
    assert set(all_features) == set(data["features"])


def test_global_feature_installs_personal_instructions_and_owner_command() -> None:
    data = manifest()
    global_feature = data["features"]["global-instructions"]

    assert global_feature["links"] == [
        {"source": "global/AGENTS.md", "target": "AGENTS.md"},
        {"source": "scripts/codex_owner.py", "target": "bin/codex-owner"},
    ]


@pytest.mark.parametrize(("role", "name", "version"), [
    ("architect", "architecture-profile", "1.7.0"),
    ("teacher", "teacher-profile", "1.1.0"),
    ("researcher", "researcher-profile", "1.1.0"),
    ("challenger", "challenger-profile", "1.1.0"),
    ("experimenter", "experimenter-profile", "1.0.0"),
])
def test_role_links_share_one_independent_pin(role: str, name: str, version: str) -> None:
    data = manifest()
    distribution = data["skill_distribution"]
    assert distribution["revision"] != architect_bundle.REVISION
    assert distribution["skills"] == ["dead-surface-audit", "port-by-contract", "test-quality-review"]
    assert distribution["architect"] is True
    revision = architect_bundle.REVISION
    feature = data["features"][name]
    assert feature["version"] == version
    assert feature["owner"] == distribution["repository"]
    assert feature["links"] == [
        {"source": f".skill-sources/architect-{revision}/{path}", "target": path}
        for path in (f"{role}.config.toml", f"prompts/{role}.md", f"bin/codex-{role}", f"skills/{role}")
    ]


def test_dependency_expansion_is_ordered_and_fails_closed() -> None:
    available = {
        "base": {"requires": []},
        "middle": {"requires": ["base"]},
        "top": {"requires": ["middle"]},
    }
    assert expand_feature_dependencies(["top"], available) == [
        "base",
        "middle",
        "top",
    ]

    with pytest.raises(InstallError, match="unknown feature"):
        expand_feature_dependencies(["top"], {"top": {"requires": ["missing"]}})
    with pytest.raises(InstallError, match="circular"):
        expand_feature_dependencies(
            ["first"],
            {
                "first": {"requires": ["second"]},
                "second": {"requires": ["first"]},
            },
        )


def test_surviving_agent_configs_parse_and_are_read_only() -> None:
    agent_paths = sorted((REPO_ROOT / "agents").glob("*.toml"))
    assert {path.name for path in agent_paths} == {
        "codebase_investigator.toml",
        "import_topology_reviewer.toml",
        "reviewer.toml",
    }
    for path in agent_paths:
        data = tomllib.loads(path.read_text(encoding="utf-8"))
        assert data["name"] == path.stem
        assert data["sandbox_mode"] == "read-only"
        assert data["approval_policy"] == "never"


def test_custom_agents_use_native_defaults_and_explicit_review_exceptions() -> None:
    investigator = tomllib.loads(
        (REPO_ROOT / "agents/codebase_investigator.toml").read_text(encoding="utf-8")
    )
    assert "model" not in investigator
    assert "model_reasoning_effort" not in investigator
    for name in ("reviewer", "import_topology_reviewer"):
        reviewer = tomllib.loads(
            (REPO_ROOT / "agents" / f"{name}.toml").read_text(encoding="utf-8")
        )
        assert reviewer["model"] == "gpt-6-astra"
        assert reviewer["model_reasoning_effort"] == "medium"
        assert reviewer["service_tier"] == "fast"


def test_external_skills_expand_to_pinned_default_features() -> None:
    data = manifest()
    distribution = data["skill_distribution"]
    assert distribution["repository"] == "https://github.com/alacasse/skills.git"
    assert "cvgen-reference" not in distribution["skills"]
    assert "test-quality-review" in distribution["skills"]
    assert data["features"]["custom-agents"]["requires"] == ["test-quality-review"]
    for name in distribution["skills"]:
        feature = data["features"][name]
        assert feature.get("default_enabled", True)
        assert feature["version"] == distribution["revision"]
        assert feature["owner"] == distribution["repository"]
        assert feature["links"] == [{
            "source": f'.skill-sources/{distribution["revision"]}/skills/{name}',
            "target": f"skills/{name}",
        }]


@pytest.mark.parametrize("change", [
    {"architect": "a" * 40},
    {"repository": "https://example.invalid/untrusted"},
    {"revision": "main"},
    {"revision": "A" * 40},
    {"skills": ["../escape"]},
    {"skills": ["global-instructions"]},
    {"skills": ["duplicate", "duplicate"]},
    {"repository": ""},
])
def test_invalid_skill_distribution_fails_closed(tmp_path: Path, change: dict) -> None:
    raw = json.loads(MANIFEST_PATH.read_text())
    raw["skill_distribution"].update(change)
    path = tmp_path / "manifest.json"
    path.write_text(json.dumps(raw))
    with pytest.raises(InstallError):
        load_manifest(path)
