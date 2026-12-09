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

The sequence is consistent with a session cleanup race during client exit. The exact cause has not been reproduced or isolated. In MCP, DELETE terminates a session, and GET can carry a Server-Sent Events stream. The DELETE concerns the MCP session.

The earlier successful note retrieval and closed-tunnel connection failure remain observed. Clean server session teardown is an open robustness issue. The supplied server excerpt does not establish whether the server continued accepting new sessions afterward.

Protocol reference: [MCP Streamable HTTP session management](https://modelcontextprotocol.io/specification/2025-06-18/basic/transports#session-management).
