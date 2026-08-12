#!/usr/bin/env python3
"""
MCP Server: Bilibili Video Transcription with Local GPU
========================================================
A JSON-RPC 2.0 MCP server that lets any MCP-compatible AI agent
(Claude Code, Cursor, Continue, Zed, etc.) transcribe videos
using a local faster-whisper GPU pipeline.

No API key needed — everything runs locally.

Usage (register in your MCP config):
  {
    "mcpServers": {
      "bilibili-transcribe": {
        "command": "python",
        "args": ["/path/to/transcribe_server.py"]
      }
    }
  }

Or with CUDA PATH on Windows:
  {
    "mcpServers": {
      "bilibili-transcribe": {
        "command": "cmd",
        "args": ["/c", "set PATH=C:\\...\\CUDA\\bin;%PATH% && python /path/to/transcribe_server.py"]
      }
    }
  }

Pure stdlib — no external MCP SDK needed.
"""
import sys
import json
import os
from pathlib import Path

os.environ["PYTHONIOENCODING"] = "utf-8"

# Import from the same directory — works both as standalone script
# and as an installed package (pip/uvx).
try:
    from transcribe import transcribe_url  # installed package mode
except ImportError:
    sys.path.insert(0, str(Path(__file__).parent.absolute()))
    from transcribe import transcribe_url  # standalone script mode

TOOLS = [
    {
        "name": "transcribe_video",
        "description": (
            "Download audio from a video URL (Bilibili, YouTube, or any yt-dlp "
            "supported site) and transcribe it locally using faster-whisper on GPU. "
            "Returns timestamped transcript text. No API key required — everything "
            "runs on your machine."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "url": {
                    "type": "string",
                    "description": "Video URL — Bilibili, YouTube, or any yt-dlp supported site."
                },
                "model": {
                    "type": "string",
                    "enum": ["tiny", "small", "medium", "large-v3"],
                    "default": "small",
                    "description": "Whisper model size. small is a good balance of speed and accuracy."
                },
                "language": {
                    "type": "string",
                    "default": "zh",
                    "description": "Language code: zh, en, ja, etc. Use 'auto' for auto-detection."
                },
            },
            "required": ["url"],
        },
    }
]

SERVER_NAME = "bilibili-transcribe"
SERVER_VERSION = "0.1.0"


def _send(data: dict):
    """Send a JSON-RPC message to stdout."""
    sys.stdout.write(json.dumps(data, ensure_ascii=False) + "\n")
    sys.stdout.flush()


def _log(msg: str):
    """Log to stderr (stdout is reserved for the MCP protocol)."""
    print(f"[{SERVER_NAME}] {msg}", file=sys.stderr, flush=True)


def handle_request(req: dict) -> dict | None:
    """Route a JSON-RPC request, return a result or None for notifications."""
    method = req.get("method", "")

    # ── Lifecycle ──
    if method == "initialize":
        return {
            "protocolVersion": "2024-11-05",
            "capabilities": {"tools": {}},
            "serverInfo": {"name": SERVER_NAME, "version": SERVER_VERSION},
        }

    if method == "notifications/initialized":
        _log("MCP client initialized")
        return None

    # ── Tools ──
    if method == "tools/list":
        return {"tools": TOOLS}

    if method == "tools/call":
        params = req.get("params", {})
        tool_name = params.get("name", "")
        arguments = params.get("arguments", {})

        if tool_name == "transcribe_video":
            url = arguments.get("url", "")
            model = arguments.get("model", "small")
            language = arguments.get("language", "zh")
            if language == "auto":
                language = None

            _log(f"Transcribing: {url} (model={model}, lang={language or 'auto'})")
            try:
                result = transcribe_url(url, model_size=model, language=language, keep_audio=False)
                header = (
                    f"Duration: {result['duration']}s | "
                    f"Segments: {result['segment_count']} | "
                    f"Language: {result['language']} (confidence: {result['language_prob']})\n\n"
                )
                return {
                    "content": [
                        {
                            "type": "text",
                            "text": header + result["text"],
                        }
                    ]
                }
            except Exception as e:
                _log(f"Error: {e}")
                return {
                    "content": [
                        {"type": "text", "text": f"Transcription failed: {e}"}
                    ],
                    "isError": True,
                }

        return {
            "content": [{"type": "text", "text": f"Unknown tool: {tool_name}"}],
            "isError": True,
        }

    # ── Unknown ──
    return {"error": {"code": -32601, "message": f"Method not found: {method}"}}


def main():
    _log(f"Starting {SERVER_NAME} v{SERVER_VERSION}...")

    req = {}
    for line in sys.stdin:
        try:
            req = json.loads(line.strip())
            resp = handle_request(req)
            if resp is not None:
                _send({"jsonrpc": "2.0", "id": req.get("id"), "result": resp})
        except json.JSONDecodeError:
            _log(f"Invalid JSON received: {line.strip()[:200]}")
        except Exception as e:
            _log(f"Fatal: {e}")
            _send(
                {
                    "jsonrpc": "2.0",
                    "id": req.get("id"),
                    "error": {"code": -32603, "message": str(e)},
                }
            )


if __name__ == "__main__":
    main()
