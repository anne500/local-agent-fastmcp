# 🖥️ Project 7 physical-machine verification

**🟢 Observed on December 8, 2026**

The user ran the experiment on two physical machines and supplied the terminal transcripts in the project conversation. This report preserves the relevant results as excerpts and records the observed scope.

## 🧪 Environment and evidence

| Item | Recorded value |
| --- | --- |
| Tested Arch repository commit | `d9cb993afca4bfa83e586145fa132873d26c691b` |
| Client | Windows laptop, Python 3.12.10 reported during setup, Ollama `qwen3.5:4b` installed |
| Tool server | Separate Arch Linux machine, Python 3.14.10 reported during setup |
| Network | Both machines connected to the same Wi-Fi |
| MCP transport | Streamable HTTP carried through SSH |
| Server endpoint | Arch loopback port `18000` |
| Forwarded client endpoint | `http://127.0.0.1:18001/mcp` |
| Arch automated tests | 3 tests passed in 4.416 seconds |

The source revision above was printed on Arch after its tests. A separate Windows commit SHA was not supplied. Version strings were reported during setup. A full package freeze was not captured for this run.

## 🟢 Arch tests

The supplied test output reported these three passing checks:

- `test_fastmcp_tool_contract`
- `test_langchain_adapter_discovers_and_calls_tools`
- `test_note_lookup_and_path_validation`

```text
Ran 3 tests in 4.416s

OK
d9cb993afca4bfa83e586145fa132873d26c691b
```

## 🔐 Tunnel open

FastMCP ran on Arch with `--http --port 18000`. The Windows SSH client forwarded local port `18001` to Arch loopback port `18000`. The user then launched the Windows agent with `--http-url http://127.0.0.1:18001/mcp`.

Relevant transcript excerpts:

```text
Loaded tools: current_time, word_count, get_build_evidence, read_note

You (exit to quit): Read the local note named physical-host and quote its contents.
[tool call c7621790-b20f-4f22-b715-64e1625b1f91] read_note {'name': 'physical-host'}
```

The result with the matching call ID contained:

```json
{"status":"found","name":"physical-host","text":"This note lives on the separate Arch Linux machine.\n"}
```

The final answer quoted:

> This note lives on the separate Arch Linux machine.

**🟢 Pass.** The Windows agent discovered the MCP tools, requested the correct note name, and used the returned Arch note in its final answer.

## 🔌 Tunnel closed

Following the instruction to exit the agent, stop the SSH tunnel, and leave FastMCP running on Arch, the user restarted the Windows agent at the same forwarded URL. The supplied traceback ended with:

```text
httpx.ConnectError: All connection attempts failed
```

The failure occurred in `load_http_tools` while opening the HTTP session, before `Loaded tools` appeared.

**🟢 Expected failure observed.** The paired runs support that the successful retrieval depended on the forwarded connection. The closed-tunnel transcript records a startup exception. It also shows that the CLI currently exposes a full exception-group traceback for this connection failure.

## 🟪 Research scope

This checkpoint demonstrates a local Ollama agent discovering and calling an MCP tool on a separate physical host, together with the behavior when that connection becomes unavailable. The earlier Home Assistant CI evidence checks are documented in the README. This two-machine run specifically exercised note retrieval.

The evidence consists of one successful note lookup and one failed startup after tunnel closure. It provides a reproducible deployment example for Build Release and Integration Engineering tools. Load capacity, repeated recovery, and remote CI diagnosis accuracy require their own measurements.

## 🟠 Additional Arch server cleanup observation

A subsequently supplied server transcript showed successful `POST /mcp` requests, an open `GET /mcp` stream, and `DELETE /mcp HTTP/1.1` returning `200 OK`. Immediately after the DELETE, the standalone Server-Sent Events writer logged `anyio.ClosedResourceError` while receiving from an internal memory stream.

The sequence is consistent with a session cleanup race during client exit. A later local regression test reproduced this cleanup error on Python 3.12 with the pinned FastMCP and MCP versions. In MCP, DELETE terminates a session, and GET can carry a Server-Sent Events stream. The DELETE concerns the MCP session.

The earlier successful note retrieval and closed-tunnel connection failure remain observed. A subsequent Windows lookup succeeded with call ID `b51888e4-a408-4d9c-8807-47d1bca29779`, and its Arch server log showed the same cleanup exception after DELETE. The user did not separately confirm the server process identity between those runs.

Protocol reference: [MCP Streamable HTTP session management](https://modelcontextprotocol.io/specification/2025-06-18/basic/transports#session-management).


## 🔧 HTTP cleanup configuration and regression test

**🟢 Automated regression passed on Linux Python 3.12 and Arch Python 3.14. 🟢 A controlled Windows lookup and exit completed cleanly. 🟠 The earlier intermittent Windows reset has an unresolved cause.**

The original HTTP configuration reproduced the standalone SSE writer error during each of three successive client exits on a single Linux Python 3.12 server process. All lookups completed, and the server accepted the subsequent connections. The regression assertion failed because the server log contained `ClosedResourceError`.

The HTTP entry point now sets `stateless_http=True` and `json_response=True`. The four tools read their inputs independently, which allows request-scoped transports and JSON responses. The configuration avoids the persistent SSE session teardown that produced the exception. This is a project configuration remedy. The underlying SDK cleanup path has not been patched.

The test in `tests/test_http.py` launches the normal HTTP CLI and uses the agent's own `load_http_tools` function for three successive client connections to the same process. Each connection checks all four tool names, a word count, a note read, and known and missing CI records. The test closes each client, checks server liveness, and scans the server log through shutdown for the SSE writer error, `ClosedResourceError`, and tracebacks.

With the new configuration, the HTTP regression and the three existing stdio tests passed:

```text
Ran 4 tests in 6.252s

OK
```

Validation used Linux Python 3.12.16, FastMCP 3.4.11, MCP 1.30.0, and the pinned project dependencies. The HTTP regression calls tools directly through the same adapter function as the agent. It does not invoke Ollama.

The later Arch transcript confirms that the updated configuration ran on the physical host. The focused follow-up below records a clean Windows exit and an Arch request log without the SSE exception.

Reference: [FastMCP stateless HTTP configuration](https://gofastmcp.com/docs/deployment/http#enabling-stateless-mode).

## 🖥️ Arch validation of the configuration change

The later supplied Arch transcript records a fast-forward from `d9cb993` to `62c35af`, followed by two passing runs:

| Arch run | Automated result | HTTP server process |
| --- | --- | --- |
| First updated run | 4 tests passed in 6.819 seconds | PID 9340 |
| Second updated run | 4 tests passed in 7.029 seconds | PID 9494 |

Both HTTP servers explicitly reported stateless mode and handled POST requests successfully. No standalone SSE writer exception appears in either updated server excerpt. Each server was then stopped manually with Ctrl+C. Uvicorn logged application shutdown completion and process exit, followed by a Python `CancelledError` / `KeyboardInterrupt` traceback from the interruption.

The original PID 5384 also handled another request sequence after its initial SSE cleanup error, before its recorded Ctrl+C shutdown. This supplies process continuity evidence for that earlier recovery observation.

The Windows follow-up supplied two new successful lookup call IDs, `ca507bcc-72c4-4cee-b749-d1617c11eb24` and `394cccab-3580-42bb-9454-2706272fd892`, each returning the Arch note accurately. After the last exit, Windows logged `ConnectionResetError: [WinError 10054]` from `_ProactorBasePipeTransport._call_connection_lost`.

The combined excerpts do not establish whether the Arch Ctrl+C shutdown happened before, during, or after that Windows exit. The cause of the Windows reset is therefore unresolved. A subsequent controlled check completed successfully, as recorded below.

## ✅ Controlled Windows exit and Arch server log

The next Windows transcript recorded a successful `physical-host` lookup with call ID `a9b2e01d-3605-4613-848e-b7536838ccc5`. The matching result contained `"status":"found"` and the exact Arch note. Qwen quoted it accurately. After `exit`, the transcript returned to PowerShell without a traceback.

The corresponding supplied Arch excerpt recorded startup in stateless mode at `12/08/26 17:48:10`, server PID `10452`, and four POST requests with statuses `200`, `202`, `200`, and `200`. No SSE cleanup error, server shutdown, or traceback appears in that excerpt.

| Check | Outcome |
| --- | --- |
| Discover four MCP tools through SSH | 🟢 Passed |
| Read the note stored on Arch | 🟢 Passed |
| Quote the returned note accurately | 🟢 Passed |
| Return to Windows PowerShell after exit | 🟢 Clean in this run |
| Supplied Arch log after the lookup | 🟢 No cleanup exception shown |

This completes the planned controlled follow-up for this checkpoint. The earlier Windows `WinError 10054` did not recur in this run. Its cause remains unresolved, and one clean run does not establish that an intermittent reset can never recur.
