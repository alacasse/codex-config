"""Build the reviewed shared role release from the Skills generator."""

from __future__ import annotations

import argparse
import difflib
import hashlib
import json
import os
import shutil
import stat
import subprocess
import sys
import tempfile
from pathlib import Path

FEATURE = "architecture-profile"
REPOSITORY = "https://github.com/alacasse/skills.git"
# A manifest can select this reviewed generator, never authorize new code.
REVISION = "bc6c6d8beac5d7da64d910674e485689dab287bc"
SHARED = "agent-role-tools"
TEACHER = "teacher-profile"
RESEARCHER = "researcher-profile"
CHALLENGER = "challenger-profile"
EXPERIMENTER = "experimenter-profile"
ROLES = {
    FEATURE: "architect",
    TEACHER: "teacher",
    RESEARCHER: "researcher",
    CHALLENGER: "challenger",
    EXPERIMENTER: "experimenter",
}
FEATURES: dict[str, tuple[str, ...]] = {
    SHARED: ("skills/agent-role-setup", "skills/agent-role-launch"),
    **{
        feature: (
            f"{role}.config.toml",
            f"prompts/{role}.md",
            f"bin/codex-{role}",
            f"skills/{role}",
        )
        for feature, role in ROLES.items()
    },
}
SHA256 = json.loads(Path(__file__).with_name("role_bundle_hashes.json").read_text())


def location(revision: str) -> Path:
    return Path(".skill-sources") / f"architect-{revision}"


def verify(bundle: Path) -> None:
    """Validate before publication and on every reuse, including the skill directory."""
    if inventory(bundle, approved=True) != SHA256:
        raise ValueError(f"incomplete or modified Architect bundle: {bundle}")

    # Only read known regular files after validating the entire tree.
    assets = bundle / "skills/agent-role-setup/assets"
    delegation = (assets / "delegation.md").read_bytes()
    for role in ROLES.values():
        expected = (assets / f"{role}.md").read_bytes() + b"\n\n" + delegation
        if (bundle / f"prompts/{role}.md").read_bytes() != expected:
            raise ValueError(f"invalid built-in prompt composition: {role}")


def inventory(bundle: Path, *, approved: bool = False) -> dict[str, str]:
    """Inspect the complete tree without trusting traversal through links."""
    pending = [bundle]
    hashes: dict[str, str] = {}
    while pending:
        path = pending.pop()
        info = path.lstat()
        name = path.relative_to(bundle).as_posix()
        if stat.S_ISDIR(info.st_mode):
            if (
                approved
                and name != "."
                and not any(key.startswith(name + "/") for key in SHA256)
            ):
                raise ValueError(f"unexpected Architect bundle directory: {path}")
            pending.extend(path.iterdir())
        elif stat.S_ISREG(info.st_mode) and info.st_nlink == 1:
            if name.startswith("bin/") and not os.access(path, os.X_OK):
                raise ValueError(f"non-executable Architect bundle launcher: {path}")
            hashes[name] = hashlib.sha256(path.read_bytes()).hexdigest()
        else:
            raise ValueError(f"unsafe Architect bundle entry: {path}")
    return hashes


def build(work: Path, local_repo: Path | None, revision: str) -> Path:
    # Never execute from a persistent Git cache, existing worktree or caller's
    # Python path. A clean Git environment also excludes user hooks and filters.
    checkout = work / "checkout"
    checkout.mkdir()
    home = work / "home"
    home.mkdir()
    output = home / ".codex"
    source = (
        local_repo.expanduser().resolve(strict=True).as_uri()
        if local_repo
        else REPOSITORY
    )
    env = {
        "HOME": str(home),
        "CODEX_HOME": str(output),
        "PATH": os.defpath,
        "GIT_CONFIG_NOSYSTEM": "1",
        "GIT_ALLOW_PROTOCOL": "file" if local_repo else "https",
        "GIT_TERMINAL_PROMPT": "0",
    }

    def run(*command: str) -> None:
        subprocess.run(
            command, cwd=checkout, env=env, check=True, capture_output=True, text=True
        )

    run("git", "init", "--quiet", "--template=")
    run("git", "fetch", "--no-tags", "--depth=1", source, revision)
    run("git", "checkout", "--quiet", "--detach", revision)
    for role in ROLES.values():
        run(
            sys.executable,
            "-E",
            "-s",
            "-S",
            "-B",
            "skills/agent-role-setup/scripts/install.py",
            "--scope",
            "user",
            "--builtin",
            role,
            "--no-action",
            "--skills-dir",
            str(output / "skills"),
            "--apply",
        )
        launcher = output / f"bin/codex-{role}"
        if not stat.S_ISREG(launcher.lstat().st_mode) or launcher.stat().st_nlink != 1:
            raise ValueError("invalid generated role launcher")
        launcher.chmod(0o755)
    for skill in FEATURES[SHARED]:
        shutil.copytree(checkout / skill, output / skill, symlinks=True)
    return output


def generate(work: Path, local_repo: Path | None) -> Path:
    output = build(work, local_repo, REVISION)
    verify(output)
    return output


def ensure(root: Path, local_repo: Path | None) -> None:
    bundle = root / location(REVISION)
    cache = bundle.parent
    if cache.is_symlink():
        raise ValueError(f"unsafe Architect cache: {cache}")
    if not bundle.exists() and not bundle.is_symlink():
        cache.mkdir(exist_ok=True)
        with tempfile.TemporaryDirectory(dir=cache, prefix=".architect-") as tmp:
            output = generate(Path(tmp), local_repo)
            try:
                output.rename(bundle)
            except OSError:
                # Another installer may have published the same bundle.
                if not bundle.is_dir():
                    raise
    verify(bundle)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Print a candidate pin/hash inventory for explicit code review; does not approve or write it."
    )
    parser.add_argument("--revision", required=True)
    parser.add_argument(
        "--approve-generator",
        required=True,
        help="Must equal the candidate full SHA; authorizes executing that generator only for this preview",
    )
    args = parser.parse_args()
    if (
        args.revision != args.approve_generator
        or len(args.revision) != 40
        or any(c not in "0123456789abcdef" for c in args.revision)
    ):
        parser.error("Explicit approval must match a full candidate Git SHA")
    with tempfile.TemporaryDirectory() as tmp:
        output = build(Path(tmp), None, args.revision)
        old = (
            json.dumps(
                {"revision": REVISION, "sha256": SHA256}, indent=2, sort_keys=True
            )
            + "\n"
        )
        new = (
            json.dumps(
                {"revision": args.revision, "sha256": inventory(output)},
                indent=2,
                sort_keys=True,
            )
            + "\n"
        )
        print(
            "".join(
                difflib.unified_diff(
                    old.splitlines(keepends=True),
                    new.splitlines(keepends=True),
                    fromfile="approved-release",
                    tofile="candidate-release",
                )
            ),
            end="",
        )
