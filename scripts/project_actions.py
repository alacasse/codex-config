"""Opt-in distribution of the shared Desktop environment to local projects."""

from __future__ import annotations

import asyncio
import json
import os
import shlex
import tempfile
from collections import Counter
from dataclasses import asdict, dataclass
from pathlib import Path

from .project_discovery import desktop_roots
from .project_exclude import TARGET, GitExclude, inspect_git


STATE = Path("codex-config/project-actions.json")


@dataclass(frozen=True)
class Record:
    source: str
    version: str
    exclude: str | None = None


def inventory(home: Path) -> dict[Path, Record]:
    path = home / STATE
    if not path.exists():
        return {}
    data = json.loads(path.read_text(encoding="utf-8"))
    if data["schema_version"] != 1:
        raise ValueError(f"Unsupported project action state: {path}")
    result: dict[Path, Record] = {}
    for key, value in data["projects"].items():
        root = Path(key)
        record = Record(**value)
        if (
            not root.is_absolute()
            or ".." in root.parts
            or not Path(record.source).is_absolute()
        ):
            raise ValueError(f"Invalid project action record: {key}")
        result[root] = record
    return result


def save(home: Path, records: dict[Path, Record]) -> None:
    path = home / STATE
    path.parent.mkdir(parents=True, exist_ok=True)
    data: dict[str, object] = {
        "schema_version": 1,
        "projects": {str(k): asdict(v) for k, v in records.items()},
    }
    with tempfile.NamedTemporaryFile("w", dir=path.parent, delete=False) as out:
        json.dump(data, out, sort_keys=True, indent=2)
        out.write("\n")
    Path(out.name).replace(path)


def existing_environment(root: Path) -> bool:
    # Desktop can inherit setup and actions up to the Git boundary. Don't
    # change which environment it selects, even for a different TOML filename.
    for folder in (root, *root.parents):
        environments = folder / TARGET.parent
        if environments.is_dir() and any(
            p.suffix == ".toml" for p in environments.iterdir()
        ):
            return True
        if (folder / ".git").exists():
            break
    return False


def exclude_key(git: GitExclude) -> str:
    return f"{git.path}\n{git.pattern}"


def sync(
    home: Path,
    source: Path,
    version: str,
    *,
    dry_run: bool,
    status: bool,
    prune: bool,
) -> int:
    records = inventory(home)
    roots = asyncio.run(desktop_roots(home))
    if not roots and records and prune:
        raise ValueError("Desktop returned no roots. Refusing to prune all projects.")
    counts: Counter[str] = Counter()

    def report(label: str, root: Path, detail: str = "") -> None:
        counts[label] += 1
        print(f"{label:<10} {root} {detail}".rstrip())

    # Link nested projects first so a newly installed parent cannot shadow them.
    for root in sorted(roots.keys() | records.keys(), key=lambda p: (-len(p.parts), p)):
        target = root / TARGET
        prior = records.get(root)
        try:
            if (
                not root.is_dir()
                or root.resolve() != root
                or root in (Path.home(), home, Path("/"))
            ):
                report("skip", root, "missing, redirected or reserved root")
                continue
            if any(
                parent.is_symlink() for parent in (target.parent, target.parent.parent)
            ):
                report("skip", root, "redirected environment directory")
                continue
            if root in roots and len(roots[root]) != 1:
                report("skip", root, "ambiguous Desktop project")
                continue
            linked = target.is_symlink()
            if linked or target.exists():
                if prior is None or not linked or os.readlink(target) != prior.source:
                    report("preserve", root, "existing environment or changed link")
                    continue
            if root in roots and not linked and existing_environment(root):
                report("preserve", root, "another environment is available")
                continue
            git = inspect_git(root)
            if git and git.tracked:
                report("preserve", root, "environment path is in the Git index")
                continue
            if prior and prior.source != str(source):
                report("preserve", root, "recorded source differs")
                continue
            if root not in roots:
                assert prior is not None
                if not prune:
                    report("stale", root)
                    continue
                if prior.exclude and (not git or prior.exclude != exclude_key(git)):
                    report("preserve", root, "Git repository changed")
                    continue
                if not dry_run:
                    if linked:
                        target.unlink()
                    if (
                        git
                        and prior.exclude
                        and not any(
                            other != root and rec.exclude == prior.exclude
                            for other, rec in records.items()
                        )
                    ):
                        git.remove()
                    del records[root]
                    save(home, records)
                report("prune", root)
                continue
            if prune:
                continue
            need_exclude = git is not None and not git.ignored
            exclusion = (
                exclude_key(git) if git and (need_exclude or git.managed) else None
            )
            record = Record(str(source), version, exclusion)
            detail = "+ Git exclude" if need_exclude else ""
            if git is None:
                detail = "(no Git repository detected, Run may be hidden)"
            if linked and prior == record and not need_exclude:
                report("ok", root, detail)
                continue
            if not (dry_run or status):
                added = False
                created = False
                try:
                    if git and need_exclude:
                        added = git.add()
                        checked = inspect_git(root)
                        if not checked or not checked.ignored:
                            raise ValueError("Git does not honor the local exclusion")
                    if not linked:
                        target.parent.mkdir(parents=True, exist_ok=True)
                        target.symlink_to(source)
                        created = True
                    save(home, {**records, root: record})
                    records[root] = record
                except (OSError, ValueError):
                    if (
                        created
                        and target.is_symlink()
                        and os.readlink(target) == str(source)
                    ):
                        target.unlink()
                    if added and git:
                        git.remove()
                    raise
            label = (
                ("update" if linked else "link")
                if not status
                else ("drift" if linked else "missing")
            )
            report(label, root, detail)
        except (OSError, ValueError) as error:
            report("error", root, str(error))
    print(
        "Desktop roots:",
        len(roots),
        " ".join(f"{k}={v}" for k, v in sorted(counts.items())),
    )
    if not dry_run and not prune and any(counts[k] for k in ("ok", "link", "update")):
        quoted_home = shlex.quote(str(home))
        print(
            "Menu visibility is unverified. In an existing local chat, use Ctrl+Shift+P "
            "and search for Run: Architect.\n"
            "If missing, wait a few seconds, switch to another project and return "
            "to the chat.\n"
            f"Or run CODEX_HOME={quoted_home} {quoted_home}/bin/codex-architect "
            "from the project root to open a new Architect chat."
        )
    return int(bool(counts["error"]))
