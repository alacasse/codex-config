"""Build the four Architect links from the reviewed Skills generator."""

from __future__ import annotations

import hashlib
import os
import stat
import subprocess
import sys
import tempfile
from pathlib import Path

FEATURE = "architecture-profile"
REPOSITORY = "https://github.com/alacasse/skills.git"
# A manifest can select this reviewed generator, never authorize new code.
REVISION = "efbfead450e398763da4f39f9b319716c1a5a23e"
LAUNCHER = "bin/codex-architect"
TARGETS = ("architect.config.toml", "prompts/architect.md", LAUNCHER, "skills/architect")
SHA256 = {
    "architect.config.toml": "46c38d3910c23452170d12b294d560ce08037859d71e8601b21b889b2c91055a",
    "prompts/architect.md": "b04d708421e2d4525f8091b12491368eac2fc97489d1a15c081f89a89231936a",
    LAUNCHER: "37c64f53f1659c083c8abe523b1c2dfc4e01e8e8130ebbb99d99e0e3220427de",
    "skills/architect/SKILL.md": "8406392bc999dec1798c286f31d49a6d7187a0230b95a3e70f297e8328515c71",
}


def location(revision: str) -> Path:
    return Path(".skill-sources") / f"architect-{revision}"


def verify(bundle: Path) -> None:
    """Validate before publication and on every reuse, including the skill directory."""
    pending = [bundle]
    found: set[str] = set()
    while pending:
        path = pending.pop()
        info = path.lstat()
        name = path.relative_to(bundle).as_posix()
        if stat.S_ISDIR(info.st_mode):
            if name != "." and not any(key.startswith(name + "/") for key in SHA256):
                raise ValueError(f"unexpected Architect directory: {path}")
            pending.extend(path.iterdir())
        elif (
            name in SHA256
            and stat.S_ISREG(info.st_mode)
            and info.st_nlink == 1
            and (name != LAUNCHER or os.access(path, os.X_OK))
            and hashlib.sha256(path.read_bytes()).hexdigest() == SHA256[name]
        ):
            found.add(name)
        else:
            raise ValueError(f"unsafe or modified Architect bundle entry: {path}")
    if found != SHA256.keys():
        raise ValueError(f"incomplete Architect bundle: {bundle}")


def generate(work: Path, local_repo: Path | None) -> Path:
    # Never execute from a persistent Git cache, existing worktree or caller's
    # Python path. A clean Git environment also excludes user hooks and filters.
    checkout = work / "checkout"
    checkout.mkdir()
    home = work / "home"
    home.mkdir()
    output = home / ".codex"
    source = local_repo.expanduser().resolve(strict=True).as_uri() if local_repo else REPOSITORY
    env = {
        "HOME": str(home), "CODEX_HOME": str(output), "PATH": os.defpath,
        "GIT_CONFIG_NOSYSTEM": "1", "GIT_ALLOW_PROTOCOL": "file" if local_repo else "https",
        "GIT_TERMINAL_PROMPT": "0",
    }

    def run(*command: str) -> None:
        subprocess.run(command, cwd=checkout, env=env, check=True, capture_output=True, text=True)

    run("git", "init", "--quiet", "--template=")
    run("git", "fetch", "--no-tags", "--depth=1", source, REVISION)
    run("git", "checkout", "--quiet", "--detach", REVISION)
    run(
        sys.executable, "-E", "-s", "-S", "-B", "skills/agent-role-setup/scripts/install.py",
        "--scope", "user", "--builtin", "architect", "--no-action",
        "--skills-dir", str(output / "skills"), "--apply",
    )
    launcher = output / LAUNCHER
    if not stat.S_ISREG(launcher.lstat().st_mode) or launcher.stat().st_nlink != 1:
        raise ValueError("invalid generated Architect launcher")
    launcher.chmod(0o755)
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
