import os
import subprocess

import pytest

from scripts.project_exclude import inspect_git


def git(root, *args):
    return subprocess.run(
        ["git", "-C", str(root), *args], check=True, capture_output=True, text=True
    ).stdout


@pytest.fixture
def repo(tmp_path):
    git(tmp_path, "init", "-q")
    return tmp_path


def test_non_git_is_read_only(tmp_path):
    assert inspect_git(tmp_path) is None
    assert not list(tmp_path.iterdir())


@pytest.mark.parametrize("existing", [b"", b"# unrelated", b"# unrelated\n"])
def test_owned_exclusion_round_trip(repo, existing):
    path = repo / ".git/info/exclude"
    path.write_bytes(existing)
    entry = inspect_git(repo)
    assert path.read_bytes() == existing
    assert not entry.managed
    assert entry.add()
    assert not entry.add()
    assert inspect_git(repo).managed
    assert inspect_git(repo).ignored
    assert entry.remove()
    assert path.read_bytes() == existing
    assert not entry.remove()


def test_tracked_deleted_file(repo):
    target = repo / ".codex/environments/environment.toml"
    target.parent.mkdir(parents=True)
    target.write_text("hello")
    git(repo, "add", str(target))
    target.unlink()
    entry = inspect_git(repo)
    assert entry.tracked
    with pytest.raises(ValueError, match="tracked"):
        entry.add()


def test_nested_literal_project(repo):
    root = repo / "nested [x]* space"
    root.mkdir()
    inspect_git(root).add()
    assert inspect_git(root).ignored
    sibling = repo / "nested xxxxx space"
    sibling.mkdir()
    assert not inspect_git(sibling).ignored
    assert not inspect_git(repo).ignored


def test_symlink_exclude_rejected(repo, tmp_path):
    path = repo / ".git/info/exclude"
    path.unlink()
    destination = tmp_path / "unrelated"
    destination.write_text("keep")
    path.symlink_to(destination)
    with pytest.raises(ValueError, match="symlink"):
        inspect_git(repo)
    assert destination.read_text() == "keep"


def test_symlink_info_rejected(repo):
    info = repo / ".git/info"
    (info / "exclude").unlink()
    info.rmdir()
    redirected = repo / "redirected"
    redirected.mkdir()
    info.symlink_to(redirected)
    with pytest.raises(ValueError, match="symlink"):
        inspect_git(repo)


def test_foreign_block_rejected(repo):
    path = repo / ".git/info/exclude"
    entry = inspect_git(repo)
    path.write_text(entry._begin + "\n/foreign\n")
    with pytest.raises(ValueError, match="Conflicting"):
        inspect_git(repo)


def test_git_environment_does_not_redirect(repo, tmp_path, monkeypatch):
    other = tmp_path / "other"
    other.mkdir()
    git(other, "init", "-q")
    monkeypatch.setenv("GIT_DIR", str(other / ".git"))
    monkeypatch.setenv("GIT_WORK_TREE", str(other))
    assert inspect_git(repo).path == repo / ".git/info/exclude"


def test_worktree_uses_common_exclude(repo, tmp_path):
    git(
        repo,
        "-c",
        "user.name=Test",
        "-c",
        "user.email=test@example.com",
        "commit",
        "--allow-empty",
        "-qm",
        "init",
    )
    linked = tmp_path / "linked"
    git(repo, "worktree", "add", "-q", str(linked))
    entry = inspect_git(linked)
    assert entry.path == repo / ".git/info/exclude"
    entry.add()
    assert inspect_git(linked).ignored


def test_independent_blocks_preserve_each_other(repo):
    first = repo / "first"
    second = repo / "second"
    first.mkdir()
    second.mkdir()
    a, b = inspect_git(first), inspect_git(second)
    a.add()
    b.add()
    assert inspect_git(first).managed
    assert inspect_git(second).managed
    a.remove()
    assert not inspect_git(first).ignored
    assert inspect_git(second).ignored
    assert inspect_git(second).managed


def test_hardlink_exclude_rejected(repo):
    source = repo / ".git/info/exclude"
    unrelated = repo / "unrelated"
    os.link(source, unrelated)
    before = unrelated.read_bytes()
    with pytest.raises(ValueError, match="regular"):
        inspect_git(repo)
    assert unrelated.read_bytes() == before


def test_symlink_replacement_before_mutation_is_rejected(repo):
    entry = inspect_git(repo)
    unrelated = repo / "unrelated"
    unrelated.write_text("preserve")
    entry.path.unlink()
    entry.path.symlink_to(unrelated)
    with pytest.raises(ValueError, match="symlink"):
        entry.add()
    assert unrelated.read_text() == "preserve"
