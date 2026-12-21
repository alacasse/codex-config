"""Read the complete Linux Desktop project inventory before changing any actions."""

from __future__ import annotations

import asyncio
import json
import os
from pathlib import Path
from typing import Any, cast
from uuid import uuid4

ENGINE = "/usr/lib/chatgpt/resources/codex"


def _items(value: object) -> list[Any]:
    if not isinstance(value, list):
        raise ValueError("Invalid Desktop project list or roots")
    return cast(list[Any], value)


class _ProjectClient:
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
        seen: set[str] = set()
        cursor = None
        while True:
            page = await self.request("project/list", cursor=cursor, limit=100)
            for project in _items(page["data"]):
                project_id = project["id"]
                if not isinstance(project_id, str) or not project_id:
                    raise ValueError("Invalid Desktop project ID")
                for root in _items(project["roots"]):
                    path = Path(root["path"])
                    if not path.is_absolute():
                        raise ValueError(f"Invalid Desktop root: {path}")
                    roots.setdefault(path.resolve(), set()).add(project_id)
            cursor = page.get("nextCursor")
            if cursor is None or cursor == "":
                return roots
            if not isinstance(cursor, str) or cursor in seen:
                raise ValueError("Invalid or repeated Desktop project cursor")
            seen.add(cursor)


async def desktop_roots(home: Path) -> dict[Path, set[str]]:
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
        stderr=asyncio.subprocess.DEVNULL,
        limit=16 * 1024**2,
    )
    try:
        assert process.stdout and process.stdin
        async with asyncio.timeout(60):
            server = _ProjectClient(process.stdout, process.stdin)
            await server.request(
                "initialize",
                clientInfo={"name": "codex_config", "version": "1"},
                capabilities={"experimentalApi": True},
            )
            server.send({"method": "initialized"})
            roots = await server.project_roots()
            process.stdin.close()
            await process.communicate()
    finally:
        if process.returncode is None:
            process.kill()
            await process.wait()
    if process.returncode != 0:
        raise RuntimeError(f"app-server exited with status {process.returncode}")
    return roots
