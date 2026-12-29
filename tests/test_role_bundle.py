"""Reviewed role release inventory invariants."""

import hashlib

import pytest

from scripts import architect_bundle as bundle


def test_complete_release_inventory():
    assert bundle.REVISION == "1414cd11aba52acb901b95c3469aed93b6ad7de9"
    assert set(bundle.FEATURES) == {
        bundle.FEATURE,
        bundle.TEACHER,
        bundle.RESEARCHER,
        bundle.CHALLENGER,
        bundle.EXPERIMENTER,
        bundle.SHARED,
    }
    assert list(bundle.ROLES.values()) == [
        "architect",
        "teacher",
        "researcher",
        "challenger",
        "experimenter",
    ]
    for targets in bundle.FEATURES.values():
        for target in targets:
            assert target in bundle.SHA256 or any(
                p.startswith(target + "/") for p in bundle.SHA256
            ), target
    for name in ("agent-role-setup", "agent-role-launch"):
        assert f"skills/{name}/SKILL.md" in bundle.SHA256
    assert "skills/agent-role-setup/assets/delegation.md" in bundle.SHA256


def test_only_architect_has_a_specialized_desktop_launcher():
    standard = bundle.SHA256["skills/agent-role-setup/scripts/role_setup/launch.py"]
    for role in bundle.ROLES.values():
        launcher = bundle.SHA256[f"bin/codex-{role}"]
        assert (launcher != standard) == (role == "architect")


def test_role_profiles_keep_workspace_defaults_and_builtin_prompts():
    for role in bundle.ROLES.values():
        profile = (
            f'model_instructions_file = "prompts/{role}.md"\n'
            'sandbox_mode = "workspace-write"\n'
        )
        assert (
            bundle.SHA256[f"{role}.config.toml"]
            == hashlib.sha256(profile.encode()).hexdigest()
        )
        assert f"skills/agent-role-setup/assets/{role}.md" in bundle.SHA256
        assert f"skills/{role}/SKILL.md" in bundle.SHA256


@pytest.mark.parametrize("role", bundle.ROLES.values())
@pytest.mark.parametrize("bad_suffix", [b"", b"\nshared", b"\n\nshared\n\nshared"])
def test_composition_is_checked_even_when_inventory_matches(
    tmp_path, monkeypatch, role, bad_suffix
):
    assets = tmp_path / "skills/agent-role-setup/assets"
    assets.mkdir(parents=True)
    (assets / "delegation.md").write_bytes(b"shared")
    prompts = tmp_path / "prompts"
    prompts.mkdir()
    for slug in bundle.ROLES.values():
        source = slug.encode() + b"\n"
        (assets / f"{slug}.md").write_bytes(source)
        suffix = bad_suffix if slug == role else b"\n\nshared"
        (prompts / f"{slug}.md").write_bytes(source + suffix)
    monkeypatch.setattr(bundle, "SHA256", bundle.inventory(tmp_path))
    with pytest.raises(
        ValueError, match=f"invalid built-in prompt composition: {role}"
    ):
        bundle.verify(tmp_path)
