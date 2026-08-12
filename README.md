# 🎬 Bilibili Video Transcription with Local GPU

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![Python 3.10+](https://img.shields.io/badge/Python-3.10%2B-blue)](https://www.python.org/)

> Download Bilibili/YouTube videos and transcribe them **locally on your GPU** — no API key, no cloud. After the initial model download, everything runs offline.

**实测中文准确率约 92%（small 模型，RTX 4070 Laptop 8GB）**。精度因视频音质和口音而异。  
支持英语、日语等 99 种语言。

---

## ✨ Features

- 🔒 **100% Local** — Audio never leaves your machine. No API key, no cloud service
- ⚡ **GPU Accelerated** — NVIDIA CUDA via CTranslate2. Auto-falls back to CPU if no GPU
- 🎯 **High Accuracy** — faster-whisper with VAD (voice activity detection) filtering
- 🌐 **1000+ Sites** — Bilibili, YouTube, and everything yt-dlp supports
- ⏱️ **Timestamped Output** — Every segment with start/end time
- 🧩 **Three Interfaces** — CLI for humans, Python API for scripts, MCP Server for AI agents

---

## 📦 Quick Start

### 零安装（推荐）

安装 [uv](https://docs.astral.sh/uv/) 后，一行命令直接跑——自动下载依赖、模型、转录：

```bash
# 安装 uv（如果还没有）:
# Windows:
powershell -c "irm https://astral.sh/uv/install.ps1 | iex"
# macOS / Linux:
curl -LsSf https://astral.sh/uv/install.sh | sh

# 然后直接转录：
uvx --from git+https://github.com/ga0m1/bilibili-transcribe.git transcribe "https://www.bilibili.com/video/BV..."

# 也支持本地运行：
uvx --from git+https://github.com/ga0m1/bilibili-transcribe.git transcribe-server  # MCP server
```

首次运行会自动下载 Whisper 模型（~1GB），之后都在本地跑，无需联网。

### 传统安装

```bash
# 1. 从 GitHub 安装
pip install git+https://github.com/ga0m1/bilibili-transcribe.git

# 或者克隆后本地安装
git clone https://github.com/ga0m1/bilibili-transcribe.git
cd bilibili-transcribe
pip install -r requirements.txt

# 2. 转录（首次运行下载模型 ~1GB）
python transcribe.py "https://www.bilibili.com/video/BV..."

# 3. 查看转录结果
# Windows:
type output\*.txt
# macOS / Linux:
cat output/*.txt
```

That's it! 🎉

---

## 🔧 Installation

### Requirements

| What | Why |
|------|-----|
| Python 3.10+ | Runtime |
| NVIDIA GPU + CUDA 12+ | GPU acceleration (optional — CPU fallback works too) |
| ~1GB disk | Model cache (downloaded on first run) |

### Step by Step

```bash
# Clone or download this repo
git clone https://github.com/ga0m1/bilibili-transcribe.git
cd bilibili-transcribe

# Create virtual environment (recommended)
python -m venv venv
source venv/bin/activate      # macOS/Linux
venv\Scripts\activate         # Windows

# Option A: Install as a package (registers `transcribe` and `transcribe-server` commands)
pip install .

# Option B: Just install dependencies (use python transcribe.py to run)
pip install -r requirements.txt

# Test it
python transcribe.py "https://www.bilibili.com/video/BV..."
```

### CUDA Setup (Windows)

If you see `cublas64_12.dll not found`:

1. Install [CUDA Toolkit 12.x](https://developer.nvidia.com/cuda-downloads)
2. Make sure CUDA `bin` is in your PATH:
   ```bash
   set PATH=C:\Program Files\NVIDIA GPU Computing Toolkit\CUDA\v12.x\bin;%PATH%
   ```
3. If you have CUDA 13.x and can't downgrade, a workaround is to copy the v13 DLLs
   with v12 names (CUDA is backward-compatible at the API level):
   ```powershell
   # ⚠️ This is a hack, not an official solution. Run as Administrator.
   # Adjust the CUDA version path to match your installation.
   cd "C:\Program Files\NVIDIA GPU Computing Toolkit\CUDA\v13.x\bin\x64"
   copy cublas64_13.dll cublas64_12.dll
   copy cublasLt64_13.dll cublasLt64_12.dll
   copy cudart64_13.dll cudart64_12.dll
   ```
   To undo: delete the three `*_12.dll` files.

---

## 📖 Usage

### CLI (Command Line)

```bash
# Basic — transcribe a Bilibili video
python transcribe.py "https://www.bilibili.com/video/BV..."

# Use a larger model for better accuracy
python transcribe.py "https://..." --model medium

# Auto-detect language (instead of forcing Chinese)
python transcribe.py "https://..." --language auto

# Force CPU (if GPU has issues)
python transcribe.py "https://..." --device cpu

# JSON output (for scripts)
python transcribe.py "https://..." --json

# Custom output directory
python transcribe.py "https://..." --output ./my-subtitles/

# Don't save to file (print only)
python transcribe.py "https://..." --no-save

# Auto-delete audio after transcription to save disk space
python transcribe.py "https://..." --no-keep-audio
```

### Python API

```python
from transcribe import transcribe_url, transcribe
from pathlib import Path

# One-liner — download + transcribe
result = transcribe_url(
    "https://www.bilibili.com/video/BV...",
    model_size="small",   # tiny / small / medium / large-v3
    language="zh",        # zh, en, ja, None=auto
    device="auto",        # auto / cuda / cpu
)

print(result["text"])           # Full timestamped transcript
print(result["duration"])       # Video duration in seconds
print(result["segment_count"])  # Number of transcribed segments

# Transcribe an existing audio file
result = transcribe(Path("audio.m4a"), model_size="small", language="zh")
```

### MCP Server (for AI Agents)

**方式一：uvx 一行安装（推荐）**

```json
{
  "mcpServers": {
    "bilibili-transcribe": {
      "command": "uvx",
      "args": ["--from", "git+https://github.com/ga0m1/bilibili-transcribe.git", "transcribe-server"]
    }
  }
}
```

`uvx` 会自动 clone 仓库、安装依赖、启动服务。首次启动下载模型可能需要 1-2 分钟。

**方式二：手动安装**

如果你已经 clone 了仓库并 `pip install .`，直接用已注册的命令：

```json
{
  "mcpServers": {
    "bilibili-transcribe": {
      "command": "python",
      "args": ["-m", "transcribe_server"]
    }
  }
}
```

**方式三：传统路径**

```json
{
  "mcpServers": {
    "bilibili-transcribe": {
      "command": "python",
      "args": ["/absolute/path/to/transcribe_server.py"]
    }
  }
}
```

**Windows 注意**：如果用 `cmd /c` 包装且需要 CUDA PATH：

```json
{
  "mcpServers": {
    "bilibili-transcribe": {
      "command": "cmd",
      "args": ["/c", "set PATH=C:\\Program Files\\NVIDIA GPU Computing Toolkit\\CUDA\\v12.x\\bin;%PATH% && python D:\\path\\to\\transcribe_server.py"]
    }
  }
}
```

注册后，任何 MCP 兼容的 AI 工具（Claude Code、Cursor、Continue 等）都能自动调用：

```
You: "帮我看看这个视频讲了什么 https://www.bilibili.com/video/BV..."
AI: [auto-calls transcribe_video] → reads transcript → answers your question
```

---

## 🧠 Model Sizes

> ⚠️ **仅 small 为实测数据**（RTX 4070 Laptop 8GB），其余为基于模型参数量的估算值，仅供参考。

| Model | VRAM (估算) | Speed (估算, RTX 4070) | Accuracy (估算) | Best For |
|-------|------------|------------------------|----------------|----------|
| `tiny` | ~1GB | ~5s / 10min audio | ~85% | Quick preview |
| `small` | ~2GB ✅ | ~15s / 10min audio ✅ | ~92% ✅ | **Daily use** ⭐ |
| `medium` | ~5GB | ~40s / 10min audio | ~95% | Important content |
| `large-v3` | ~10GB | ~90s / 10min audio | ~97% | Maximum accuracy |

> 💡 `small` hits the sweet spot for most use cases. Start there.

---

## 📁 Output

```
output/
├── BV1xx411c7mD.m4a    # Downloaded audio
└── BV1xx411c7mD.txt    # Timestamped transcript
```

Transcript format:
```
[0000.0s - 0005.3s] 大家好今天我们来聊一聊
[0005.3s - 0012.1s] 关于这个最新的技术发展
...
```

---

## 🏗️ How It Works

```
Video URL ──► yt-dlp downloads audio (.m4a) ──► faster-whisper transcribes on GPU ──► .txt file
```

- **yt-dlp**: Downloads the best audio stream directly as `.m4a` (no ffmpeg needed)
- **faster-whisper**: OpenAI Whisper reimplemented with CTranslate2 for 4x faster GPU inference
- **CTranslate2**: NVIDIA-optimized inference engine using cuBLAS for matrix operations
- **VAD (Voice Activity Detection)**: Filters out silence for cleaner output

---

## ❓ FAQ

### Do I need an API key?
No. Everything runs locally on your machine.

### Does it need internet?
Yes for two things: downloading the audio from the video site, and downloading the
Whisper model on first run (~1GB). After the model is cached, only the audio download
needs network — the transcription itself is fully offline.

### Does it work without a GPU?
Yes — add `--device cpu`. We haven't benchmarked CPU performance, but expect
roughly 5-10x slower than GPU.

### Can it transcribe live streams?
Not yet. This is designed for recorded videos.

### Does it work on macOS / Linux?
The Python code is cross-platform and should work. However, we have only tested on
Windows 11 with an NVIDIA GPU. If you hit platform-specific issues, please file a bug.

### What if Bilibili blocks the download?
yt-dlp handles cookies and headers automatically. If it fails, try passing browser
cookies (requires yt-dlp on PATH or use `python -m yt_dlp`):
```bash
python -m yt_dlp --cookies-from-browser chrome <URL>
```

### How is this different from Bilibili's built-in CC subtitles?
- Many Bilibili videos don't have official subtitles
- Works for any video on any platform, not just Bilibili
- Transcription quality depends on audio clarity — we haven't done a systematic
  comparison with Bilibili's auto-generated CC

---

## 📄 License

MIT — see [LICENSE](LICENSE).

This project uses:
- [faster-whisper](https://github.com/SYSTRAN/faster-whisper) (MIT)
- [yt-dlp](https://github.com/yt-dlp/yt-dlp) (Unlicense)

Both are permissive licenses — you can freely use, modify, and redistribute this project.

---

## 🙏 Acknowledgments

- [OpenAI Whisper](https://github.com/openai/whisper) — the original model
- [faster-whisper](https://github.com/SYSTRAN/faster-whisper) — CTranslate2 reimplementation
- [yt-dlp](https://github.com/yt-dlp/yt-dlp) — video downloading

---

> Built with ❤️ using [Claude Code](https://claude.ai/code)
