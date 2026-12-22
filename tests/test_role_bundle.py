"""Reviewed role release inventory invariants."""

from scripts import architect_bundle as bundle


def test_complete_release_inventory():
    assert bundle.REVISION == "1864a8cdfff4fb5f3db3d755cd9accc4629c8b3f"
    assert set(bundle.FEATURES) == {bundle.FEATURE, bundle.TEACHER, bundle.SHARED}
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
