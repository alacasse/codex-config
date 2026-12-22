#!/usr/bin/env python3
"""Install versioned Codex config features from codex-features.json."""

from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from dataclasses import dataclass
from pathlib import Path
from typing import NotRequired, TypedDict, cast
from urllib.parse import urlsplit


if __name__ == "__main__" and not __package__:
    sys.dont_write_bytecode = True
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from scripts import architect_bundle


STATE_RELATIVE_PATH = Path("codex-config/installed-features.json")
MANIFEST_NAME = "codex-features.json"


class InstallError(RuntimeError):
    """Raised for user-correctable install failures."""


@dataclass(frozen=True)
class StaleLink:
    """One previously managed link absent from the current manifest."""

    feature: str
    source: Path | None
    target: Path
    remove_target: bool


@dataclass(frozen=True)
class PlannedLink:
    """One fully classified source-to-target installation action."""

    source: Path
    target: Path
    action: str
    backup: Path | None = None


class LinkRecord(TypedDict):
    """One source-to-target link in the manifest or installed state."""

    source: str
    target: str


class FeatureRecord(TypedDict, total=False):
    """Validated feature fields used by the installer."""

    version: str
    description: str
    default_enabled: bool
    owner: str
    requires: list[str]
    links: list[LinkRecord]


class SkillDistribution(TypedDict):
    repository: str
    revision: str
    skills: list[str]
    architect: NotRequired[bool]


class ProjectAction(LinkRecord):
    version: str
    requires: str


class Manifest(TypedDict):
    """Validated installer manifest."""

    schema_version: int
    features: dict[str, FeatureRecord]
    skill_distribution: NotRequired[SkillDistribution]
    project_action: NotRequired[ProjectAction]


class InstalledFeatureRecord(TypedDict, total=False):
    """Persisted state for one installed feature."""

    version: str
    description: str
    links: list[LinkRecord]


class InstallState(TypedDict, total=False):
    """Persisted installer state."""

    schema_version: int
    installed_at: str
    reconciled_at: str
    repo_root: str
    manifest: str
    features: dict[str, InstalledFeatureRecord]


class Arguments(argparse.Namespace):
    """Typed command-line arguments."""

    architect_repo: Path | None
    repo_root: str | None
    manifest: str
    codex_home: str
    feature: list[str]
    all_features: bool
    project_actions: bool
    list: bool
    status: bool
    prune: bool
    dry_run: bool
    force: bool


def parse_args() -> Arguments:
    parser = argparse.ArgumentParser(
        description="Install versioned Codex features from this repository."
    )
    parser.add_argument(
        "--architect-repo", type=Path,
        help="Fetch the pinned role generator from this local Git repository.",
    )
    parser.add_argument(
        "--repo-root",
        default=None,
        help="Repository root. Defaults to the parent of this script directory.",
    )
    parser.add_argument(
        "--manifest",
        default=MANIFEST_NAME,
        help=f"Feature manifest path, relative to repo root by default. Default: {MANIFEST_NAME}",
    )
    parser.add_argument(
        "--codex-home",
        default=os.environ.get("CODEX_HOME", "~/.codex"),
        help="Codex home directory. Default: CODEX_HOME or ~/.codex.",
    )
    parser.add_argument(
        "--feature",
        action="append",
        default=[],
        help="Feature to install. May be repeated or comma-separated. Defaults to default-enabled features.",
    )
    parser.add_argument(
        "--project-actions",
        action="store_true",
        help="Manage the Architect action in local Desktop projects only.",
    )
    parser.add_argument(
        "--all",
        action="store_true",
        dest="all_features",
        help="Install all manifest features.",
    )
    parser.add_argument(
        "--list",
        action="store_true",
        help="List manifest features and exit.",
    )
    parser.add_argument(
        "--status",
        action="store_true",
        help="Show installed feature versions and stale managed links, then exit.",
    )
    parser.add_argument(
        "--prune",
        action="store_true",
        help="Remove stale links that still match their recorded managed sources.",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Print planned actions without changing files.",
    )
    parser.add_argument(
        "--force",
        action="store_true",
        help="Replace conflicting targets after backing up non-symlink files.",
    )
    return cast(Arguments, parser.parse_args())


def repo_root_from_args(value: str | None) -> Path:
    if value:
        return Path(value).expanduser().resolve()
    return Path(__file__).resolve().parents[1]


def resolve_manifest(repo_root: Path, manifest_arg: str) -> Path:
    manifest = Path(manifest_arg).expanduser()
    if not manifest.is_absolute():
        manifest = repo_root / manifest
    return manifest.resolve()


def load_manifest(path: Path) -> Manifest:
    try:
        raw: object = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError as exc:
        raise InstallError(f"manifest not found: {path}") from exc
    except json.JSONDecodeError as exc:
        raise InstallError(f"manifest is not valid JSON: {path}: {exc}") from exc

    if not isinstance(raw, dict):
        raise InstallError("manifest root must be an object")
    data = cast(dict[str, object], raw)
    if data.get("schema_version") != 1:
        raise InstallError("unsupported manifest schema_version; expected 1")
    features = data.get("features")
    if not isinstance(features, dict):
        raise InstallError("manifest must contain a features object")
    expand_skill_distribution(data)
    if not features:
        raise InstallError("manifest must contain a non-empty features object")
    return cast(Manifest, data)


def expand_skill_distribution(data: dict[str, object]) -> None:
    """Expand the pinned skill inventory without touching its Git cache."""
    distribution = data.get("skill_distribution")
    if distribution is None:
        return
    if not isinstance(distribution, dict):
        raise InstallError("skill_distribution must be an object")
    distribution = cast(dict[str, object], distribution)
    repository = distribution.get("repository")
    revision = distribution.get("revision")
    names = distribution.get("skills")
    if not isinstance(repository, str):
        raise InstallError("skill_distribution repository must be an HTTPS URL")
    try:
        parsed_repository = urlsplit(repository)
        valid_repository = parsed_repository.scheme == "https" and bool(parsed_repository.hostname)
    except ValueError:
        valid_repository = False
    if not valid_repository:
        raise InstallError("skill_distribution repository must be an HTTPS URL")
    if not isinstance(revision, str) or re.fullmatch(r"[0-9a-f]{40}", revision) is None:
        raise InstallError(
            "skill_distribution revision must be a 40-character lowercase commit SHA"
        )
    if not isinstance(names, list) or not all(
        isinstance(name, str) and re.fullmatch(r"[a-z0-9][a-z0-9-]*", name)
        for name in cast(list[object], names)
    ):
        raise InstallError("skill_distribution skills must be a list of simple skill names")
    names = cast(list[str], names)
    if len(names) != len(set(names)):
        raise InstallError("skill_distribution contains duplicate skill names")
    features = cast(dict[str, FeatureRecord], data["features"])
    if "architect" in distribution:
        if repository != architect_bundle.REPOSITORY or distribution["architect"] is not True:
            raise InstallError("invalid or unreviewed Architect distribution")
        base = architect_bundle.location(architect_bundle.REVISION)
        for name, targets in architect_bundle.FEATURES.items():
            feature = features.get(name)
            expected = [] if name == architect_bundle.SHARED else [architect_bundle.SHARED]
            if (not isinstance(feature, dict) or "links" in feature
                    or feature.get("requires", []) != expected):
                raise InstallError(f"invalid role feature or dependencies: {name}")
            feature["owner"] = repository
            feature["links"] = [
                {"source": str(base / target), "target": target} for target in targets
            ]
    for name in names:
        generated: FeatureRecord = {
            "version": revision,
            "owner": repository,
            "description": f"Upstream skill {name}.",
            "links": [{
                "source": f".skill-sources/{revision}/skills/{name}",
                "target": f"skills/{name}",
            }],
        }
        if name in features:
            raise InstallError(f"duplicate skill feature: {name}")
        features[name] = generated


def distributed_names(manifest: Manifest) -> list[str]:
    distribution = manifest.get("skill_distribution")
    if not distribution:
        return []
    if "architect" in distribution:
        return [*distribution["skills"], *architect_bundle.FEATURES]
    return distribution["skills"]


def ensure_skill_sources(repo_root: Path, manifest: Manifest, names: list[str]) -> None:
    distribution = manifest.get("skill_distribution")
    if not distribution:
        return
    selected = set(names).intersection(distribution["skills"])
    if not selected:
        return
    revision = distribution["revision"]
    cache_root = repo_root / ".skill-sources"
    checkout = cache_root / revision
    if cache_root.is_symlink() or checkout.is_symlink():
        raise InstallError(f"skill cache must not be a symlink: {checkout}")

    def git(directory: Path, *args: str) -> str:
        try:
            result = subprocess.run(
                ["git", "-C", str(directory), *args], check=True,
                text=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
            )
        except (OSError, subprocess.CalledProcessError) as exc:
            detail = exc.stderr if isinstance(exc, subprocess.CalledProcessError) else str(exc)
            raise InstallError(f"cannot prepare pinned skills: {detail.strip()}") from exc
        return result.stdout.strip()

    if not checkout.exists():
        cache_root.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(prefix=".fetch-", dir=cache_root) as temporary:
            staging = Path(temporary) / "checkout"
            staging.mkdir()
            git(staging, "init", "--quiet")
            git(staging, "fetch", "--depth=1", distribution["repository"], revision)
            git(staging, "checkout", "--detach", "--quiet", revision)
            try:
                staging.rename(checkout)
            except OSError as exc:
                # A concurrent installer may have published the same immutable revision.
                if not checkout.is_dir() or checkout.is_symlink():
                    raise InstallError(f"cannot publish pinned skills: {checkout}") from exc
    if git(checkout, "rev-parse", "--show-toplevel") != str(checkout.resolve()):
        raise InstallError(f"skill cache is not an independent checkout: {checkout}")
    if git(checkout, "rev-parse", "HEAD") != revision:
        raise InstallError(f"skill cache has a different revision: {checkout}")
    if git(checkout, "status", "--porcelain", "--untracked-files=all"):
        raise InstallError(f"skill cache has working changes: {checkout}")
    for name in sorted(selected):
        skill = checkout / "skills" / name
        if not (skill / "SKILL.md").is_file():
            raise InstallError(f"pinned skill is missing SKILL.md: {skill}")
        for path in [skill, *skill.rglob("*")]:
            try:
                path.resolve().relative_to(checkout.resolve())
            except (ValueError, RuntimeError) as exc:
                raise InstallError(f"pinned skill path escapes checkout: {path}") from exc


def selected_feature_names(args: Arguments, manifest: Manifest) -> list[str]:
    available = manifest["features"]
    requested: list[str] = []
    for raw in args.feature:
        requested.extend(part.strip() for part in raw.split(",") if part.strip())

    if requested:
        names = requested
    elif args.all_features:
        names = list(available.keys())
    else:
        names = [
            name
            for name, feature in available.items()
            if feature.get("default_enabled", True) is not False
        ]

    missing = [name for name in names if name not in available]
    if missing:
        known = ", ".join(sorted(available))
        raise InstallError(f"unknown feature(s): {', '.join(missing)}. Known: {known}")
    return expand_feature_dependencies(names, available)


def expand_feature_dependencies(
    names: list[str], available: dict[str, FeatureRecord]
) -> list[str]:
    expanded: list[str] = []
    visited: set[str] = set()
    visiting: set[str] = set()

    def visit(name: str) -> None:
        if name in visited:
            return
        if name in visiting:
            raise InstallError(f"circular feature dependency involving {name}")
        feature = available[name]
        raw_requires = feature.get("requires", [])
        if not isinstance(raw_requires, list) or not all(
            isinstance(item, str) for item in raw_requires
        ):
            raise InstallError(
                f"feature {name} requires must be a list of feature names"
            )
        missing = [required for required in raw_requires if required not in available]
        if missing:
            raise InstallError(
                f"feature {name} requires unknown feature(s): {', '.join(missing)}"
            )
        visiting.add(name)
        for required in raw_requires:
            visit(required)
        visiting.remove(name)
        visited.add(name)
        expanded.append(name)

    for name in names:
        visit(name)
    return expanded


def state_path(codex_home: Path) -> Path:
    return codex_home / STATE_RELATIVE_PATH


def load_state(codex_home: Path) -> InstallState:
    path = state_path(codex_home)
    if not path.exists():
        return {"features": {}}
    try:
        raw: object = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise InstallError(f"installed state is not valid JSON: {path}: {exc}") from exc
    if not isinstance(raw, dict):
        raise InstallError(f"installed state root must be an object: {path}")
    data = cast(dict[str, object], raw)
    if not isinstance(data.get("features"), dict):
        raise InstallError(f"installed state must contain a features object: {path}")
    return cast(InstallState, data)


def write_state(codex_home: Path, state: InstallState) -> None:
    path = state_path(codex_home)
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(f"{path.suffix}.tmp")
    temporary.write_text(
        json.dumps(state, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    temporary.replace(path)


def print_feature_list(manifest: Manifest) -> None:
    for name, feature in manifest["features"].items():
        version = feature.get("version", "unversioned")
        description = feature.get("description", "")
        install_mode = "default" if feature.get("default_enabled", True) is not False else "opt-in"
        owner = feature.get("owner")
        owner_suffix = f", owner: {owner}" if owner else ""
        print(f"{name} {version} [{install_mode}{owner_suffix}] - {description}")


def print_status(codex_home: Path, manifest: Manifest) -> None:
    state = load_state(codex_home)
    installed = state.get("features", {})
    if not installed:
        print(f"No installed feature state found at {state_path(codex_home)}")
        return

    for name, details in sorted(installed.items()):
        if not isinstance(details, dict):
            raise InstallError(f"installed state for feature {name} is invalid")
        installed_version = details.get("version", "unknown")
        manifest_feature = manifest["features"].get(name)
        manifest_version = (
            manifest_feature.get("version") if manifest_feature is not None else None
        )
        suffix = ""
        if manifest_version is None:
            suffix = " [stale feature]"
        elif manifest_version != installed_version:
            suffix = f" (manifest: {manifest_version})"
        elif (
            name in architect_bundle.FEATURES and manifest_feature
            and details.get("links") != manifest_feature.get("links")
        ):
            suffix = " (role sources changed)"
        if name in architect_bundle.FEATURES and manifest_feature:
            for link in manifest_feature.get("links", []):
                target = Path(link["target"])
                source = previous_source_for_link(state, name, target)
                if (not source or not source.exists()
                        or not target_matches(codex_home / target, source)):
                    suffix += f" [missing or conflicting: {target}]"
        print(f"{name} {installed_version}{suffix}")

    stale, unresolved = stale_managed_links(codex_home, manifest, state)
    for item in stale:
        source = str(item.source) if item.source is not None else "unknown source"
        kind = "stale-link" if item.remove_target else "stale-record"
        print(f"{kind} {item.feature} {item.target} -> {source}")
    for feature in unresolved:
        print(f"stale-state {feature}: previous link inventory is unavailable")


def validate_relative_path(value: str, field_name: str) -> Path:
    path = Path(value)
    if path.is_absolute():
        raise InstallError(f"{field_name} must be relative: {value}")
    if any(part == ".." for part in path.parts):
        raise InstallError(f"{field_name} must not contain '..': {value}")
    return path


def validate_manifest(repo_root: Path, manifest: Manifest) -> None:
    features = manifest["features"]
    seen_targets: dict[Path, str] = {}
    resolved_repo_root = repo_root.resolve()

    for name, feature in features.items():
        if not isinstance(name, str) or not name:
            raise InstallError("feature names must be non-empty strings")
        if not isinstance(feature, dict):
            raise InstallError(f"feature {name} must be an object")
        version = feature.get("version")
        if not isinstance(version, str) or not version:
            raise InstallError(f"feature {name} must define a non-empty version")
        links = feature.get("links")
        if not isinstance(links, list) or not links:
            raise InstallError(f"feature {name} must define at least one link")

        for link in links:
            if not isinstance(link, dict):
                raise InstallError(f"feature {name} has an invalid link entry")
            source_value = link.get("source")
            target_value = link.get("target")
            if not isinstance(source_value, str) or not source_value:
                raise InstallError(f"feature {name} has an invalid source")
            if not isinstance(target_value, str) or not target_value:
                raise InstallError(f"feature {name} has an invalid target")
            source = validate_relative_path(source_value, "source")
            target = validate_relative_path(target_value, "target")
            source_path = repo_root / source
            if not source_path.exists() and name not in distributed_names(manifest):
                raise InstallError(f"source does not exist: {source_path}")
            resolved_source = source_path.resolve()
            try:
                resolved_source.relative_to(resolved_repo_root)
            except ValueError as exc:
                raise InstallError(
                    f"source resolves outside the repository: {source_path} -> "
                    f"{resolved_source}"
                ) from exc
            prior_owner = seen_targets.get(target)
            if prior_owner is not None:
                raise InstallError(
                    f"target {target} is declared by both {prior_owner} and {name}"
                )
            seen_targets[target] = name

    if "project_action" in manifest:
        action = manifest["project_action"]
        if not isinstance(action, dict) or not all(
            isinstance(action.get(key), str) and action.get(key)
            for key in ("version", "source", "target", "requires")
        ):
            raise InstallError("invalid project_action entry")
        if action["requires"] not in features:
            raise InstallError("unknown project_action prerequisite")
        if action["target"] != ".codex/environments/environment.toml":
            raise InstallError("invalid project_action target")
        source = repo_root / validate_relative_path(action["source"], "project_action source")
        if not source.is_file() or not source.resolve().is_relative_to(resolved_repo_root):
            raise InstallError(f"invalid project_action source: {source}")

    expand_feature_dependencies(list(features), features)


def current_manifest_targets(manifest: Manifest) -> set[Path]:
    return {
        Path(link["target"])
        for feature in manifest["features"].values()
        for link in feature.get("links", [])
    }


def manifest_targets_by_feature(manifest: Manifest) -> dict[str, set[Path]]:
    return {
        name: {Path(link["target"]) for link in feature.get("links", [])}
        for name, feature in manifest["features"].items()
    }


def stale_managed_links(
    codex_home: Path,
    manifest: Manifest,
    state: InstallState | None = None,
) -> tuple[list[StaleLink], list[str]]:
    installed_state = state if state is not None else load_state(codex_home)
    installed = installed_state.get("features", {})
    if not isinstance(installed, dict):
        raise InstallError("installed feature state is invalid")

    raw_repo_root = installed_state.get("repo_root")
    recorded_root = (
        Path(raw_repo_root).expanduser().resolve(strict=False)
        if isinstance(raw_repo_root, str) and raw_repo_root
        else None
    )
    expected_by_feature = manifest_targets_by_feature(manifest)
    expected_targets = current_manifest_targets(manifest)
    stale: list[StaleLink] = []
    unresolved: list[str] = []

    for feature_name, details in sorted(installed.items()):
        if not isinstance(details, dict):
            raise InstallError(
                f"installed state for feature {feature_name} is invalid"
            )
        recorded_links = details.get("links")
        feature_removed = feature_name not in manifest["features"]
        if not isinstance(recorded_links, list):
            if feature_removed:
                unresolved.append(feature_name)
            continue

        for link in recorded_links:
            if not isinstance(link, dict):
                raise InstallError(
                    f"installed link state for feature {feature_name} is invalid"
                )
            source_value = link.get("source")
            target_value = link.get("target")
            if not isinstance(target_value, str) or not target_value:
                raise InstallError(
                    f"installed link target for feature {feature_name} is invalid"
                )
            target_rel = validate_relative_path(target_value, "installed target")
            if target_rel in expected_by_feature.get(feature_name, set()):
                continue
            source = None
            if isinstance(source_value, str) and source_value and recorded_root:
                source_rel = validate_relative_path(source_value, "installed source")
                source = (recorded_root / source_rel).resolve(strict=False)
            stale.append(
                StaleLink(
                    feature=feature_name,
                    source=source,
                    target=codex_home / target_rel,
                    remove_target=target_rel not in expected_targets,
                )
            )

    return stale, unresolved


def resolved_symlink_target(target: Path) -> Path | None:
    link_target = symlink_target(target)
    if link_target is None:
        return None
    if not link_target.is_absolute():
        link_target = target.parent / link_target
    return link_target.resolve(strict=False)


def reconciled_features(
    installed: dict[str, InstalledFeatureRecord], manifest: Manifest
) -> dict[str, InstalledFeatureRecord]:
    expected_by_feature = manifest_targets_by_feature(manifest)
    reconciled: dict[str, InstalledFeatureRecord] = {}
    for feature_name, details in installed.items():
        if feature_name not in manifest["features"] or not isinstance(details, dict):
            continue
        links = details.get("links")
        if isinstance(links, list):
            expected_targets = expected_by_feature[feature_name]
            retained_links: list[LinkRecord] = [
                link
                for link in links
                if isinstance(link, dict)
                and isinstance(link.get("target"), str)
                and Path(link["target"]) in expected_targets
            ]
            details = cast(
                InstalledFeatureRecord,
                {**details, "links": retained_links},
            )
        reconciled[feature_name] = details
    return reconciled


def prune_stale_links(
    codex_home: Path, manifest: Manifest, *, dry_run: bool
) -> None:
    state = load_state(codex_home)
    stale, unresolved = stale_managed_links(codex_home, manifest, state)
    unsafe: list[str] = []

    for item in stale:
        if not item.remove_target:
            continue
        if item.source is None:
            unsafe.append(f"{item.target}: recorded source is unavailable")
        elif item.target.is_symlink():
            observed = resolved_symlink_target(item.target)
            if observed != item.source:
                unsafe.append(
                    f"{item.target}: symlink points to {observed}, expected {item.source}"
                )
        elif item.target.exists():
            unsafe.append(f"{item.target}: target is not a symlink")

    unsafe.extend(
        f"feature {feature}: previous link inventory is unavailable"
        for feature in unresolved
    )
    if unsafe:
        for reason in unsafe:
            print(f"preserve {reason}")
        raise InstallError("stale managed links require manual resolution")

    if not stale:
        print("No stale managed links found.")
        return

    for item in stale:
        if not item.remove_target:
            print(f"retain  {item.target}: target is claimed by the current manifest")
        elif item.target.is_symlink():
            print(f"prune   {item.target} -> {item.source}")
        else:
            print(f"missing {item.target}")

    if dry_run:
        print("dry-run: stale links and installed feature state were not changed")
        return

    for item in stale:
        if item.remove_target and item.target.is_symlink():
            item.target.unlink()

    installed = state.get("features", {})
    if not isinstance(installed, dict):
        raise InstallError("installed feature state is invalid")
    state["features"] = reconciled_features(installed, manifest)
    state["reconciled_at"] = (
        dt.datetime.now(dt.timezone.utc)
        .replace(microsecond=0)
        .isoformat()
        .replace("+00:00", "Z")
    )
    write_state(codex_home, state)
    print(f"state   {state_path(codex_home)}")


def symlink_target(path: Path) -> Path | None:
    if not path.is_symlink():
        return None
    return Path(os.readlink(path))


def target_matches(target: Path, source: Path) -> bool:
    if not target.is_symlink():
        return False
    link_target = symlink_target(target)
    if link_target is None:
        return False
    if not link_target.is_absolute():
        link_target = target.parent / link_target
    return link_target.resolve() == source.resolve()


def previous_source_for_link(
    state: InstallState, feature_name: str, target: Path
) -> Path | None:
    """Resolve the recorded source for one surviving feature target."""
    installed = state.get("features", {})
    details = installed.get(feature_name)
    if details is None:
        return None
    if not isinstance(details, dict):
        raise InstallError(f"installed state for feature {feature_name} is invalid")

    links = details.get("links")
    if links is None:
        return None
    if not isinstance(links, list):
        raise InstallError(
            f"installed link state for feature {feature_name} is invalid"
        )

    recorded_source: Path | None = None
    for link in links:
        if not isinstance(link, dict):
            raise InstallError(
                f"installed link state for feature {feature_name} is invalid"
            )
        target_value = link.get("target")
        if not isinstance(target_value, str) or not target_value:
            raise InstallError(
                f"installed link target for feature {feature_name} is invalid"
            )
        target_rel = validate_relative_path(target_value, "installed target")
        if target_rel != target:
            continue

        source_value = link.get("source")
        if not isinstance(source_value, str) or not source_value:
            raise InstallError(
                f"installed link source for feature {feature_name} is invalid"
            )
        raw_repo_root = state.get("repo_root")
        if not isinstance(raw_repo_root, str) or not raw_repo_root:
            raise InstallError(
                f"recorded source for feature {feature_name} is unavailable"
            )
        source_rel = validate_relative_path(source_value, "installed source")
        candidate = (
            Path(raw_repo_root).expanduser().resolve(strict=False) / source_rel
        ).resolve(strict=False)
        if recorded_source is not None:
            raise InstallError(
                f"installed state has duplicate target {target} for feature {feature_name}"
            )
        recorded_source = candidate

    return recorded_source


def available_backup_target(target: Path, reserved: set[Path]) -> Path:
    """Choose a backup path without changing the filesystem."""
    stamp = dt.datetime.now(dt.timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    backup = target.with_name(f"{target.name}.backup-{stamp}")
    counter = 1
    while backup.exists() or backup.is_symlink() or backup in reserved:
        backup = target.with_name(f"{target.name}.backup-{stamp}-{counter}")
        counter += 1
    return backup


def preflight_link(
    source: Path,
    target: Path,
    *,
    previous_source: Path | None,
    force: bool,
    reserved: set[Path],
    allow_missing: bool = False,
) -> PlannedLink:
    if not source.exists() and not allow_missing:
        raise InstallError(f"source does not exist: {source}")

    if target_matches(target, source):
        return PlannedLink(source=source, target=target, action="ok")

    target_exists = target.exists() or target.is_symlink()
    if target_exists:
        if previous_source is not None and target_matches(target, previous_source):
            action = "retarget"
        elif not force:
            raise InstallError(
                f"target already exists and is not managed by this manifest: {target}\n"
                "Use --force to replace symlink conflicts or back up real files."
            )
        elif target.is_symlink():
            action = "replace"
        else:
            backup = available_backup_target(target, reserved)
            reserved.add(backup)
            return PlannedLink(
                source=source,
                target=target,
                action="backup",
                backup=backup,
            )
    else:
        action = "link"

    return PlannedLink(source=source, target=target, action=action)


def describe_planned_link(link: PlannedLink) -> str:
    """Format one preflighted action using the installer's stable output style."""
    if link.action == "backup":
        return (
            f"backup  {link.target} -> {link.backup}\n"
            f"link    {link.target} -> {link.source}"
        )
    return f"{link.action:<7} {link.target} -> {link.source}"


def apply_planned_link(link: PlannedLink) -> None:
    """Apply one action after the entire installation has passed preflight."""
    if link.action == "ok":
        return
    if link.action in {"retarget", "replace"}:
        link.target.unlink()
    elif link.action == "backup":
        if link.backup is None:
            raise AssertionError("backup action must include a backup path")
        shutil.move(str(link.target), str(link.backup))
    link.target.parent.mkdir(parents=True, exist_ok=True)
    link.target.symlink_to(link.source)


def check_role_consumers(
    home: Path, manifest: Manifest, state: InstallState, names: list[str],
) -> None:
    """Never switch shared tools underneath another installed role release."""
    installed = state.get("features", {})
    for name, targets in architect_bundle.FEATURES.items():
        if name in names:
            for relative in targets:
                path = Path(relative)
                if path.parts[0] != "skills":
                    continue
                duplicate = Path.home() / ".agents" / path
                if (duplicate.absolute() != (home / path).absolute()
                        and (duplicate.exists() or duplicate.is_symlink())):
                    raise InstallError(f"move duplicate skill outside discovery first: {duplicate}")
            continue
        if name not in installed and not any((home / path).is_symlink() for path in targets):
            continue
        print(f"installed consumer: {name}")
        links = manifest["features"][name].get("links", [])
        if installed.get(name, {}).get("links") == links and all(
            (source := previous_source_for_link(state, name, Path(link["target"])))
            and source.exists() and target_matches(home / link["target"], source)
            for link in links
        ):
            continue
        raise InstallError(f"mixed or incomplete role release: include --feature {name}")


def install_features(
    repo_root: Path,
    codex_home: Path,
    manifest_path: Path,
    manifest: Manifest,
    names: list[str],
    *,
    dry_run: bool,
    force: bool,
    architect_repo: Path | None = None,
) -> None:
    previous_state = load_state(codex_home)
    previous_features = previous_state.get("features", {})
    stale, unresolved = stale_managed_links(codex_home, manifest, previous_state)
    if stale or unresolved:
        raise InstallError(
            "stale managed links are recorded; run --status and --prune before installing"
        )
    if not dry_run:
        ensure_skill_sources(repo_root, manifest, names)
    distribution = manifest.get("skill_distribution")
    if distribution and distribution.get("architect") and architect_bundle.SHARED in names:
        if (previous_features.keys() - set(names) and previous_state.get("repo_root")
                and previous_state.get("repo_root") != str(repo_root)):
            raise InstallError("use the existing installer checkout for a partial role upgrade")
        check_role_consumers(codex_home, manifest, previous_state, names)
        bundle = repo_root / architect_bundle.location(architect_bundle.REVISION)
        try:
            if not dry_run:
                architect_bundle.ensure(repo_root, architect_repo)
            elif bundle.exists() or bundle.is_symlink():
                architect_bundle.verify(bundle)
        except subprocess.CalledProcessError as exc:
            raise InstallError(f"cannot build role bundle: {exc.stderr.strip()}") from exc
        except (OSError, ValueError) as exc:
            raise InstallError(f"cannot prepare role bundle: {exc}") from exc
    installed_features: dict[str, InstalledFeatureRecord] = {}
    feature_messages: dict[str, str] = {}
    prepared_links: dict[str, list[tuple[Path, Path, Path | None]]] = {}
    reserved_paths: set[Path] = set()

    for name in names:
        feature = manifest["features"][name]
        version = str(feature.get("version", "unversioned"))
        previous_feature = previous_features.get(name, {})
        if not isinstance(previous_feature, dict):
            raise InstallError(f"installed state for feature {name} is invalid")
        previous_version = previous_feature.get("version")
        if previous_version == version:
            feature_messages[name] = f"feature {name} {version}"
        elif previous_version:
            feature_messages[name] = f"feature {name} {previous_version} -> {version}"
        else:
            feature_messages[name] = f"feature {name} {version}"

        links = feature.get("links")
        if not isinstance(links, list) or not links:
            raise InstallError(f"feature {name} must define at least one link")

        installed_links: list[LinkRecord] = []
        feature_links: list[tuple[Path, Path, Path | None]] = []
        for link in links:
            if not isinstance(link, dict):
                raise InstallError(f"feature {name} has an invalid link entry")
            source_rel = validate_relative_path(str(link.get("source", "")), "source")
            target_rel = validate_relative_path(str(link.get("target", "")), "target")
            source = (repo_root / source_rel).resolve()
            target = codex_home / target_rel
            previous_source = previous_source_for_link(
                previous_state, name, target_rel
            )
            feature_links.append((source, target, previous_source))
            reserved_paths.add(target)
            installed_links.append({"source": str(source_rel), "target": str(target_rel)})

        prepared_links[name] = feature_links
        installed_features[name] = {
            "version": version,
            "description": feature.get("description", ""),
            "links": installed_links,
        }

    installation_plan: dict[str, list[PlannedLink]] = {}
    for name in names:
        installation_plan[name] = [
            preflight_link(
                source,
                target,
                previous_source=previous_source,
                force=force,
                reserved=reserved_paths,
                allow_missing=dry_run and name in distributed_names(manifest),
            )
            for source, target, previous_source in prepared_links[name]
        ]

    for name in names:
        print(feature_messages[name])
        for link in installation_plan[name]:
            print(describe_planned_link(link))

    if dry_run:
        print("dry-run: installed feature state was not written")
        return

    state: InstallState = {
        "schema_version": 1,
        "installed_at": dt.datetime.now(dt.timezone.utc)
        .replace(microsecond=0)
        .isoformat()
        .replace("+00:00", "Z"),
        "repo_root": str(repo_root),
        "manifest": str(manifest_path),
        "features": {
            **previous_features,
            **installed_features,
        },
    }
    # Reverse dependency order on an interrupted switch. Leave concurrent edits alone.
    switched: list[tuple[PlannedLink, Path | None]] = []
    try:
        for name in names:
            for link in installation_plan[name]:
                if link.action != "ok":
                    switched.append((link, symlink_target(link.target)))
                    apply_planned_link(link)
        write_state(codex_home, state)
    except (OSError, KeyboardInterrupt):
        if load_state(codex_home) != state:
            for link, prior in reversed(switched):
                if symlink_target(link.target) == link.source:
                    link.target.unlink()
                if link.target.is_symlink() or link.target.exists():
                    continue
                if prior is not None:
                    link.target.symlink_to(prior)
                elif link.backup and link.backup.exists():
                    shutil.move(str(link.backup), str(link.target))
        raise
    print(f"state   {state_path(codex_home)}")


def main() -> int:
    args = parse_args()
    try:
        repo_root = repo_root_from_args(args.repo_root)
        manifest_path = resolve_manifest(repo_root, args.manifest)
        codex_home = Path(args.codex_home).expanduser()
        manifest = load_manifest(manifest_path)
        validate_manifest(repo_root, manifest)

        action_count = int(args.list) + int(args.status) + int(args.prune)
        if action_count > 1:
            raise InstallError("choose only one of --list, --status, or --prune")
        if (args.list or args.status or args.prune) and (
            args.feature or args.all_features or args.force
        ):
            raise InstallError(
                "--list, --status, and --prune cannot select features or use --force"
            )

        if args.project_actions:
            if args.feature or args.all_features or args.list or args.force:
                raise InstallError("--project-actions supports --dry-run, --status or --prune only")
            action = manifest.get("project_action")
            if not action:
                raise InstallError("manifest does not define a project_action")
            from scripts.project_actions import sync

            required = action["requires"]
            if not (args.status or args.prune):
                for link in manifest["features"][required].get("links", []):
                    if not target_matches(codex_home / link["target"], repo_root / link["source"]):
                        raise InstallError(f"install --feature {required} first")
            try:
                return sync(
                    codex_home.resolve(), (repo_root / action["source"]).resolve(),
                    action["version"], dry_run=args.dry_run, status=args.status, prune=args.prune,
                )
            except (OSError, ValueError, KeyError, TypeError, AttributeError, RuntimeError) as exc:
                raise InstallError(f"project actions: {exc}") from exc

        if args.list:
            print_feature_list(manifest)
            if "project_action" in manifest:
                print(f'project-action {manifest["project_action"]["version"]} [--project-actions]')
            return 0
        if args.status:
            print_status(codex_home, manifest)
            return 0
        if args.prune:
            prune_stale_links(codex_home, manifest, dry_run=args.dry_run)
            return 0

        names = selected_feature_names(args, manifest)
        install_features(
            repo_root,
            codex_home,
            manifest_path,
            manifest,
            names,
            dry_run=args.dry_run,
            force=args.force,
            architect_repo=args.architect_repo,
        )
    except (InstallError, OSError) as exc:
        print(f"install error: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
