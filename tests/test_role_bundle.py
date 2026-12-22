"""Reviewed role release inventory invariants."""

import hashlib

from scripts import architect_bundle as bundle


def test_complete_release_inventory():
    assert bundle.REVISION == "d9f645a09ebea356f99067c0a031697d55edf324"
    assert set(bundle.FEATURES) == {
        bundle.FEATURE,
        bundle.TEACHER,
        bundle.RESEARCHER,
        bundle.SHARED,
    }
    for targets in bundle.FEATURES.values():
        for target in targets:
            assert target in bundle.SHA256 or any(
                p.startswith(target + "/") for p in bundle.SHA256
            ), target
    for name in ("agent-role-setup", "agent-role-launch"):
        assert f"skills/{name}/SKILL.md" in bundle.SHA256
    assert (
        bundle.SHA256["prompts/teacher.md"]
        == "d3950a5d04348db7555438f6731c9306a0d9892443df08d1f081edeb847c0e56"
    )


def test_role_profiles_keep_workspace_defaults_and_builtin_prompts():
    for role in ("architect", "teacher", "researcher"):
        profile = (
            f'model_instructions_file = "prompts/{role}.md"\n'
            'sandbox_mode = "workspace-write"\n'
        )
        assert (
            bundle.SHA256[f"{role}.config.toml"]
            == hashlib.sha256(profile.encode()).hexdigest()
        )
        assert (
            bundle.SHA256[f"prompts/{role}.md"]
            == bundle.SHA256[f"skills/agent-role-setup/assets/{role}.md"]
        )
        assert f"skills/{role}/SKILL.md" in bundle.SHA256
