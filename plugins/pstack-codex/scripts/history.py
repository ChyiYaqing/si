#!/usr/bin/env python3
"""List or read Codex threads whose starting directory matches an explicit workspace."""

import argparse
import json
import os
import queue
import subprocess
import threading
import time
from contextlib import suppress
from pathlib import Path


class AppServer:
    def __init__(self, cwd, args=(), env=None):
        self.process = subprocess.Popen(
            ["codex", "app-server", "--stdio", *args],
            cwd=cwd,
            env=env,
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            text=True,
        )
        self.messages = queue.Queue()
        self.stopped = threading.Event()
        self.sequence = 0
        self.reader = threading.Thread(target=self.read_messages, daemon=True)
        self.reader.start()

    def read_messages(self):
        try:
            with self.process.stdout as stdout:
                fd = stdout.fileno()
                os.set_blocking(fd, False)
                pending = bytearray()
                while not self.stopped.is_set():
                    try:
                        chunk = os.read(fd, 65536)
                    except BlockingIOError:
                        self.stopped.wait(0.05)
                        continue
                    if not chunk:
                        if pending:
                            self.publish_message(pending)
                        break
                    offset = len(pending)
                    pending.extend(chunk)
                    consumed = 0
                    while (end := pending.find(b"\n", offset)) != -1:
                        self.publish_message(pending[consumed:end])
                        consumed = offset = end + 1
                    del pending[:consumed]
        except (OSError, ValueError) as error:
            self.messages.put(error)
        finally:
            self.messages.put(None)

    def publish_message(self, line):
        message = json.loads(line)
        if not isinstance(message, dict):
            raise ValueError("invalid Codex App Server message")
        self.messages.put(message)

    def send(self, message):
        self.process.stdin.write(json.dumps(message) + "\n")
        self.process.stdin.flush()

    def receive(self, matches, timeout=15):
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            try:
                message = self.messages.get(timeout=max(0, deadline - time.monotonic()))
            except queue.Empty:
                break
            if isinstance(message, (OSError, ValueError)):
                raise message
            if message is None:
                raise RuntimeError("Codex App Server exited before responding")
            if matches(message):
                return message
        raise RuntimeError("timed out waiting for Codex App Server")

    def request(self, method, params):
        self.sequence += 1
        self.send({"id": self.sequence, "method": method, "params": params})
        response = self.receive(lambda message: message.get("id") == self.sequence)
        if "error" in response:
            error = response["error"]
            message = error.get("message") if isinstance(error, dict) else None
            raise RuntimeError(f"{method}: {message if isinstance(message, str) else 'invalid error response'}")
        if "result" not in response:
            raise RuntimeError(f"{method}: missing result")
        return response["result"]

    def __enter__(self):
        try:
            self.request("initialize", {"clientInfo": {"name": "pstack_codex", "version": "1.0.0"}})
            self.send({"method": "initialized"})
        except BaseException:
            with suppress(Exception):
                self.close()
            raise
        return self

    def __exit__(self, exc_type, *_):
        if exc_type is None:
            self.close()
        else:
            with suppress(Exception):
                self.close()

    def close(self):
        try:
            with suppress(BrokenPipeError):
                self.process.stdin.close()
        finally:
            try:
                if self.process.poll() is None:
                    self.process.terminate()
                try:
                    self.process.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    self.process.kill()
                    self.process.wait()
            finally:
                self.stopped.set()
                self.reader.join(timeout=5)


def matches_workspace(thread, cwd):
    path = thread.get("cwd") if isinstance(thread, dict) else None
    if not isinstance(path, str) or not Path(path).is_absolute():
        return False
    try:
        return Path(path).resolve() == cwd
    except (OSError, ValueError, RuntimeError):
        return False


def history(server, cwd, thread_id, limit, cursor, archived):
    cwd = cwd.resolve()
    if thread_id:
        result = server.request("thread/read", {"threadId": thread_id, "includeTurns": False})
        thread = result.get("thread") if isinstance(result, dict) else None
        if not matches_workspace(thread, cwd):
            raise ValueError("the thread belongs to a different workspace")
        return server.request(
            "thread/turns/list",
            {"threadId": thread_id, "itemsView": "full", "limit": limit, "cursor": cursor},
        )

    result = server.request(
        "thread/list",
        {
            "cwd": str(cwd),
            "limit": limit,
            "cursor": cursor,
            "archived": archived,
            "modelProviders": [],
            "sourceKinds": ["cli", "vscode", "exec", "appServer"],
        },
    )
    if not isinstance(result, dict) or not isinstance(result.get("data"), list):
        raise RuntimeError("thread/list: invalid result")
    result["data"] = [
        {key: thread[key] for key in ("id", "cwd", "name", "preview", "updatedAt") if key in thread}
        for thread in result["data"]
        if matches_workspace(thread, cwd)
    ]
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cwd", type=Path, required=True)
    parser.add_argument("--thread", help="read turns for a thread in this workspace")
    parser.add_argument("--limit", type=int, default=20)
    parser.add_argument("--cursor", help="nextCursor from the previous page")
    parser.add_argument("--archived", action="store_true", help="list archived threads")
    args = parser.parse_args()
    if not 1 <= args.limit <= 100:
        parser.error("--limit must be between 1 and 100")
    if args.thread and args.archived:
        parser.error("--archived applies only when listing threads")
    cwd = args.cwd.resolve(strict=True)
    if not cwd.is_dir():
        parser.error("--cwd must be a directory")
    with AppServer(cwd) as server:
        print(json.dumps(history(server, cwd, args.thread, args.limit, args.cursor, args.archived), indent=2))


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, RuntimeError) as error:
        raise SystemExit(f"pstack history: {error}") from None
