"""Exercise repeated HTTP discovery, tool calls, and clean client exits."""

import asyncio
import socket
import subprocess
import sys
import tempfile
import time
import unittest
from contextlib import AsyncExitStack
from pathlib import Path

from agent_with_mcp import load_http_tools

SERVER = Path(__file__).resolve().parents[1] / "mcp_server.py"


class HttpTests(unittest.IsolatedAsyncioTestCase):
    async def test_repeated_connections_and_cleanup(self) -> None:
        with socket.socket() as listener:
            listener.bind(("127.0.0.1", 0))
            port = listener.getsockname()[1]

        with tempfile.TemporaryFile(mode="w+b") as log:
            process = subprocess.Popen(
                [sys.executable, str(SERVER), "--http", "--port", str(port)],
                stdout=log,
                stderr=log,
            )
            try:
                deadline = time.monotonic() + 15
                while True:
                    if process.poll() is not None:
                        self.fail("HTTP server exited during startup")
                    try:
                        with socket.create_connection(("127.0.0.1", port), timeout=0.2):
                            break
                    except OSError:
                        if time.monotonic() >= deadline:
                            self.fail("HTTP server did not start within 15 seconds")
                        await asyncio.sleep(0.1)

                url = f"http://127.0.0.1:{port}/mcp"
                for cycle in range(3):
                    async with asyncio.timeout(20):
                        async with AsyncExitStack() as sessions:
                            tools = {
                                tool.name: tool
                                for tool in await load_http_tools(sessions, "local", url)
                            }
                            self.assertEqual(
                                set(tools),
                                {"current_time", "word_count", "get_build_evidence", "read_note"},
                            )
                            count = await tools["word_count"].ainvoke(
                                {"text": "Cedar needs a smoke test."}
                            )
                            self.assertEqual(count[0]["text"], "5")
                            note = await tools["read_note"].ainvoke({"name": "cedar"})
                            self.assertIn("Cedar needs a CI smoke test.", str(note))
                            found = await tools["get_build_evidence"].ainvoke(
                                {"run_id": "21890541227"}
                            )
                            self.assertIn('"status":"found"', str(found))
                            missing = await tools["get_build_evidence"].ainvoke(
                                {"run_id": "99999999999"}
                            )
                            self.assertIn('"status":"missing"', str(missing))
                    self.assertIsNone(process.poll(), f"Server stopped after cycle {cycle}")
            finally:
                process.terminate()
                try:
                    process.wait(timeout=10)
                except subprocess.TimeoutExpired:
                    process.kill()
                    process.wait(timeout=5)
            log.seek(0)
            output = log.read().decode("utf-8", errors="replace")
            self.assertNotIn("Error in standalone SSE writer", output)
            self.assertNotIn("ClosedResourceError", output)
            self.assertNotIn("Traceback", output)
