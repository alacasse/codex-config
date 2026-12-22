#!/usr/bin/env python3
"""Resolve whether a path is owned by this codex-config repository."""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
from pathlib import Path
from typing import Any

# The home symlink and direct script must resolve the same package as tests.
if __name__ == "__main__" and not __package__:
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from scripts import architect_bundle
from scripts.install_codex_config import (
    load_manifest as load_install_manifest,
    load_state,
    previous_source_for_link,
)


MANIFEST_NAME = "codex-features.json"


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Report whether paths resolve into this codex-config repo."
    )
    parser.add_argument("paths", nargs="+", help="Paths to inspect.")
    parser.add_argument(
        "--repo-root",
        default=None,
        help="Repository root. Defaults to the parent of this script directory.",
    )
    parser.add_argument(
        "--codex-home",
        default=os.environ.get("CODEX_HOME", "~/.codex"),
        help="Codex home directory. Default: CODEX_HOME or ~/.codex.",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="Emit machine-readable JSON.",
    )
    return parser.parse_args()


def repo_root_from_args(value: str | None) -> Path:
    if value:
        return Path(value).expanduser().resolve()
    return Path(__file__).resolve().parents[1]


def load_manifest(repo_root: Path) -> dict[str, Any]:
    return dict(load_install_manifest(repo_root / MANIFEST_NAME))


def resolve_loose(path: Path) -> Path:
    return path.expanduser().resolve(strict=False)


def absolute_loose(path: Path) -> Path:
    return Path(os.path.abspath(os.fspath(path.expanduser())))


def contains_path(parent: Path, child: Path) -> bool:
    try:
        child.relative_to(parent)
    except ValueError:
        return False
    return True


def installed_status(target: Path, source: Path) -> tuple[str, str]:
    if target.is_symlink():
        link_target = Path(os.readlink(target))
        if not link_target.is_absolute():
            link_target = target.parent / link_target
        try:
            resolved_link = link_target.resolve(strict=True)
            resolved_source = source.resolve(strict=True)
        except FileNotFoundError:
            return (
                "wrong_symlink",
                "Target is a symlink, but it does not resolve to the declared source.",
            )
        if resolved_link == resolved_source:
            return "linked", "Target is linked to the declared source."
        return (
            "wrong_symlink",
            "Target is a symlink, but it resolves somewhere other than the declared source.",
        )

    if not target.exists():
        return "missing", "Target does not exist."

    if target.is_file() and source.is_dir():
        return (
            "conflict_file",
            "Target exists as a file, but the declared source is a directory.",
        )
    if target.is_dir() and source.is_file():
        return (
            "conflict_directory",
            "Target exists as a directory, but the declared source is a file.",
        )
    if target.is_file() or target.is_dir():
        return (
            "unlinked_copy",
            "Target exists and matches a managed feature path, but is not linked to the declared source.",
        )
    return (
        "unlinked_copy",
        "Target exists and matches a managed feature path, but is not linked to the declared source.",
    )


def build_owned_links(
    repo_root: Path, codex_home: Path, manifest: dict[str, Any]
) -> list[dict[str, Any]]:
    links: list[dict[str, Any]] = []
    state = load_state(codex_home)
    for feature_name, feature in manifest.get("features", {}).items():
        for link in feature.get("links", []):
            source = resolve_loose(repo_root / link["source"])
            target = absolute_loose(codex_home / link["target"])
            previous_owner = feature.get("owner")
            previous_source = None
            previous_version = None
            if feature.get("owner") and state.get("repo_root") == str(repo_root):
                recorded = previous_source_for_link(state, feature_name, Path(link["target"]))
                record = state.get("features", {}).get(feature_name, {})
                version = record.get("version", "")
                if recorded is not None and recorded != source:
                    role_features = architect_bundle.FEATURES
                    if feature_name in role_features:
                        legacy = {
                            "architect.config.toml": "profiles/architect.config.toml",
                            "prompts/architect.md": "profiles/prompts/architect.md",
                            "bin/codex-architect": "scripts/codex_architect.py",
                        }
                        cache = repo_root / ".skill-sources"
                        if (feature_name == architect_bundle.FEATURE
                                and link["target"] in legacy
                                and recorded == repo_root / legacy[link["target"]]):
                            previous_source = recorded
                            previous_owner = "codex-config"
                        elif cache in recorded.parents:
                            folder = recorded.relative_to(cache).parts[0]
                            if (
                                re.fullmatch(r"architect-[a-f0-9]{40}", folder)
                                and link["target"] in role_features[feature_name]
                                and recorded == cache / folder / link["target"]
                            ):
                                previous_source = recorded
                    elif (
                        re.fullmatch(r"[a-f0-9]{40}", version)
                        and recorded == repo_root / ".skill-sources" / version / "skills" / feature_name
                    ):
                        previous_source = recorded
                    previous_version = version
            links.append(
                {
                    "feature": feature_name,
                    "version": feature.get("version", "unversioned"),
                    "content_owner": feature.get("owner", "codex-config"),
                    "previous_owner": previous_owner,
                    "previous_source": previous_source,
                    "previous_version": previous_version,
                    "source": source,
                    "target": target,
                }
            )
    action = manifest.get("project_action")
    if action:
        from scripts.project_actions import inventory
        from scripts.project_exclude import TARGET

        for root, record in inventory(codex_home).items():
            if Path(record.source) != (repo_root / action["source"]).resolve():
                continue
            links.append({
                "feature": "project-action", "version": record.version,
                "content_owner": "codex-config",
                "source": Path(record.source), "target": root / TARGET,
            })
    return links


def inspect_path(path: Path, links: list[dict[str, Any]], repo_root: Path) -> dict[str, Any]:
    original = path.expanduser()
    original_absolute = absolute_loose(original)
    resolved = resolve_loose(original_absolute)

    for link in links:
        source = link["source"]
        target = link["target"]
        installed_source = source
        installed_version = link["version"]
        status, reason = installed_status(target, source)
        previous_source = link.get("previous_source")
        if status != "linked" and previous_source is not None:
            previous_status, _ = installed_status(target, previous_source)
            if previous_status == "linked":
                installed_source = previous_source
                installed_version = link["previous_version"]
                status = "linked_previous_revision"
                reason = "Target is linked to its recorded installed revision; the manifest pin has changed."
        path_in_source = contains_path(source, original_absolute) or (
            link["feature"] != "project-action" and contains_path(source, resolved)
        )
        path_in_target = contains_path(target, original_absolute)
        if status == "linked_previous_revision":
            path_in_source = path_in_source or contains_path(installed_source, resolved)
        if path_in_source or path_in_target:
            installed_owner = (
                "codex-config" if status in ("linked", "linked_previous_revision")
                and contains_path(installed_source, resolved) else None
            )
            content_owner = link["content_owner"]
            if status == "linked_previous_revision" and contains_path(installed_source, resolved):
                content_owner = link["previous_owner"]
            owner = content_owner if path_in_source or installed_owner else None
            local_content = owner == "codex-config"
            upstream = content_owner != "codex-config"
            if owner is None:
                guidance = "Inspect the target before editing. Its installed owner is unknown."
            elif upstream:
                guidance = f"Edit the skill in the upstream repository {content_owner} and update the distribution pin in codex-config."
                if link["feature"] in architect_bundle.FEATURES:
                    guidance += " Generated role artifacts must be regenerated through the reviewed bundle; do not edit installed files."
            else:
                guidance = f"Edit the repository source in {repo_root}."
            return {
                "path": str(original),
                "resolved_path": str(resolved),
                "owned": owner is not None,
                "owner": owner,
                "manifest_owner": "codex-config",
                "installed_owner": installed_owner,
                "status": status,
                "reason": reason,
                "repo_root": str(repo_root) if not upstream else None,
                "management_repo_root": str(repo_root),
                "content_owner": content_owner,
                "edit_guidance": guidance,
                "feature": link["feature"],
                "version": link["version"],
                "source": str(source),
                "installed_source": str(installed_source) if installed_owner else None,
                "installed_version": installed_version if installed_owner else None,
                "target": str(target),
                "changelog_required": local_content,
                "git_status_required": local_content,
            }

    return {
        "path": str(original),
        "resolved_path": str(resolved),
        "owned": False,
        "owner": None,
        "manifest_owner": None,
        "installed_owner": None,
        "status": "unmanaged",
        "reason": "Path does not match a codex-config manifest link.",
        "repo_root": None,
        "management_repo_root": None,
        "content_owner": None,
        "edit_guidance": None,
        "feature": None,
        "version": None,
        "source": None,
        "installed_source": None,
        "installed_version": None,
        "target": None,
        "changelog_required": False,
        "git_status_required": False,
    }


def print_text(results: list[dict[str, Any]]) -> None:
    for result in results:
        print(f"path: {result['path']}")
        print(f"resolved_path: {result['resolved_path']}")
        if result["manifest_owner"]:
            print(f"manifest_owner: {result['manifest_owner']}")
            print(f"installed_owner: {result['installed_owner'] or 'none'}")
            print(f"status: {result['status']}")
            print(f"reason: {result['reason']}")
            print(f"owner: {result['owner'] or 'external-or-unmanaged'}")
            print(f"repo_root: {result['repo_root'] or 'none'}")
            print(f"management_repo_root: {result['management_repo_root']}")
            print(f"content_owner: {result['content_owner']}")
            print(f"edit_guidance: {result['edit_guidance']}")
            print(f"feature: {result['feature']} {result['version']}")
            print(f"source: {result['source']}")
            print(f"installed_source: {result['installed_source'] or 'none'}")
            print(f"installed_version: {result['installed_version'] or 'none'}")
            print(f"target: {result['target']}")
            print(f"changelog_required: {str(result['changelog_required']).lower()}")
            print(f"git_status_required: {str(result['git_status_required']).lower()}")
        else:
            print("owner: external-or-unmanaged")
            print(f"status: {result['status']}")
            print(f"reason: {result['reason']}")
        print()


def main() -> int:
    args = parse_args()
    repo_root = repo_root_from_args(args.repo_root)
    codex_home = Path(args.codex_home).expanduser()
    manifest = load_manifest(repo_root)
    links = build_owned_links(repo_root, codex_home, manifest)
    results = [inspect_path(Path(path), links, repo_root) for path in args.paths]

    if args.json:
        print(json.dumps(results, indent=2, sort_keys=True))
    else:
        print_text(results)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
