#!/usr/bin/env python3
"""Prepare one Architect conversation in the current Linux Desktop project."""

from __future__ import annotations

import argparse
import asyncio
import json
import os
import subprocess
import sys
import tomllib
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Any
from uuid import UUID, uuid4

ENGINE = "/usr/lib/chatgpt/resources/codex"
TITLE = "Architect"


def load_profile(home: Path) -> dict[str, str]:
    with (home / "architect.config.toml").open("rb") as file:
        profile = tomllib.load(file)
    # app-server does not implement --profile. Only translate the fields whose
    # precedence and paths we understand. Never fall back to the default prompt.
    if set(profile) != {"model_instructions_file", "sandbox_mode"} or (
        profile["sandbox_mode"] != "workspace-write"
    ):
        raise ValueError("Unsupported architect.config.toml settings")
    prompt = (home / profile["model_instructions_file"]).resolve(strict=True)
    if not prompt.read_text(encoding="utf-8").strip():
        raise ValueError(f"Empty architect prompt: {prompt}")
    return {**profile, "model_instructions_file": str(prompt)}


class AppServer:
    def __init__(self, reader: asyncio.StreamReader, writer: asyncio.StreamWriter):
        self.reader = reader
        self.writer = writer

    def send(self, message: dict[str, Any]) -> None:
        self.writer.write((json.dumps(message) + "\n").encode())

    async def request(self, method: str, **params: Any) -> dict[str, Any]:
        key = str(uuid4())
        self.send({"id": key, "method": method, "params": params})
        await self.writer.drain()
        while line := await self.reader.readline():
            data = json.loads(line)
            if "method" in data:
                if "id" in data or data["method"] == "turn/started":
                    raise RuntimeError(
                        f"Unexpected server request or turn: {data['method']}"
                    )
                continue  # Notifications may arrive before the response.
            if data["id"] != key:
                raise RuntimeError(f"Unexpected response to {method}")
            if "error" in data:
                raise RuntimeError(f"{method}: {data['error']['message']}")
            return data["result"]
        raise RuntimeError(f"app-server stopped during {method}")

    async def project_roots(self) -> dict[Path, set[str]]:
        roots: dict[Path, set[str]] = {}
        cursor = None
        while True:
            page = await self.request("project/list", cursor=cursor, limit=100)
            for project in page["data"]:
                for root in project["roots"]:
                    path = Path(root["path"])
                    if not path.is_absolute():
                        raise ValueError(f"Invalid Desktop root: {path}")
                    roots.setdefault(path.resolve(), set()).add(project["id"])
            cursor = page.get("nextCursor")
            if not cursor:
                return roots

    async def prepare(self, cwd: Path, profile: dict[str, str]) -> str:
        matches = (await self.project_roots()).get(cwd, set())
        if len(matches) != 1:
            raise ValueError(
                f"Expected one Desktop project rooted at {cwd}, found {len(matches)}"
            )
        project_id = matches.pop()
        config = await self.request("config/read", cwd=str(cwd), includeLayers=True)
        # RPC overrides outrank project configuration, unlike native CLI profiles.
        for layer in config["layers"]:
            if layer["name"]["type"] == "project" and not layer.get("disabledReason"):
                for key in (*profile, "default_permissions"):
                    if key in layer["config"] and layer["config"][key] != profile.get(
                        key
                    ):
                        raise ValueError(
                            f"Project overrides {key}. Resolve the conflict first."
                        )

        # Match Desktop's catalog format from creation, without overriding an
        # explicit opt-out in the effective local configuration. Keep this RPC
        # setting separate from the strict, two-field Architect profile.
        thread_config: dict[str, Any] = dict(profile)
        features = config["config"].get("features", {})
        if features.get("skill_catalog_deltas") is not False:
            thread_config["features.skill_catalog_deltas"] = True

        result = await self.request(
            "thread/start",
            cwd=str(cwd),
            projectId=project_id,
            threadSource="user",
            config=thread_config,
            ephemeral=False,
        )
        thread = result["thread"]
        tid = str(UUID(thread["id"]))
        if (
            thread["projectId"] != project_id
            or Path(thread["cwd"]) != cwd
            or thread["turns"]
            or thread["ephemeral"]
            or result["sandbox"]["type"] != "workspaceWrite"
        ):
            raise RuntimeError(f"Unexpected project, history or sandbox for {tid}")

        await self.request("thread/name/set", threadId=tid, name=TITLE)
        # Naming alone leaves an empty resume without the initial turn context
        # (notably effort and V2 subagents). Persist it without starting a turn.
        marker = {"type": "input_text", "text": "Configuration profile: architect"}
        await self.request(
            "thread/inject_items",
            threadId=tid,
            items=[{"type": "message", "role": "developer", "content": [marker]}],
        )
        return f"codex://threads/{tid}"


@asynccontextmanager
async def app_server(home: Path, *, verbose: bool = False) -> AsyncIterator[AppServer]:
    env = {**os.environ, "CODEX_HOME": str(home)}
    for key in (
        "CODEX_THREAD_ID",
        "CODEX_SESSION_ID",
        "CODEX_TURN_ID",
        "CODEX_TOOL_CALL_ID",
    ):
        env.pop(key, None)
    process = await asyncio.create_subprocess_exec(
        ENGINE,
        "app-server",
        "--listen",
        "stdio://",
        env=env,
        stdin=asyncio.subprocess.PIPE,
        stdout=asyncio.subprocess.PIPE,
        stderr=None if verbose else asyncio.subprocess.DEVNULL,
        limit=16 * 1024**2,
    )
    try:
        assert process.stdout and process.stdin
        async with asyncio.timeout(60):
            server = AppServer(process.stdout, process.stdin)
            await server.request(
                "initialize",
                clientInfo={"name": "codex_architect", "version": "1"},
                capabilities={"experimentalApi": True},
            )
            server.send({"method": "initialized"})
            yield server
            process.stdin.close()
            # Drain final notifications and release the writer lock before Desktop opens.
            await process.communicate()
    finally:
        if process.returncode is None:
            process.kill()
            await process.wait()
    if process.returncode != 0:
        raise RuntimeError(f"app-server exited with status {process.returncode}")


async def create_thread(*, verbose: bool) -> str:
    home = Path(os.environ.get("CODEX_HOME") or "~/.codex").expanduser().resolve()
    profile = load_profile(home)
    async with app_server(home, verbose=verbose) as server:
        return await server.prepare(Path.cwd(), profile)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--verbose", action="store_true", help="Show app-server diagnostics"
    )
    args = parser.parse_args()
    try:
        link = asyncio.run(create_thread(verbose=args.verbose))
        print(f"Architect — {link}")
        print(
            "Send your first message before switching chats, or reopen the link above.",
            flush=True,
        )
        subprocess.run(["xdg-open", link], check=True, timeout=15)
    except TimeoutError:
        print("codex-architect: app-server timed out", file=sys.stderr)
        return 1
    except (
        OSError,
        ValueError,
        RuntimeError,
        KeyError,
        TypeError,
        subprocess.SubprocessError,
    ) as exc:
        print(f"codex-architect: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
