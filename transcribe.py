#!/usr/bin/env python3
"""
Bilibili Video Transcription with GPU Acceleration
===================================================
Download audio from Bilibili (or any yt-dlp supported site)
and transcribe it locally using faster-whisper on GPU.

Usage:
    python transcribe.py "https://www.bilibili.com/video/BV..."
    python transcribe.py "https://www.bilibili.com/video/BV..." --model medium --output ./subtitles/
    python transcribe.py --help

Features:
    - GPU-accelerated (NVIDIA CUDA), auto-falls back to CPU
    - Local processing — no API key, no internet after model download
    - ~92% accuracy for Chinese with small model, supports 99 languages
    - Timestamped output with segment-level precision
    - Works with Bilibili, YouTube, and 1000+ sites (via yt-dlp)

Dependencies:
    pip install faster-whisper yt-dlp

Author: vibe-coding (with Claude Code)
License: MIT
"""
import sys
import os
import json
import argparse
import subprocess
import logging
from pathlib import Path

logging.basicConfig(level=logging.INFO, format="%(message)s")
log = logging.getLogger(__name__)


# ─── Audio Download ──────────────────────────────────────────────────

# Common audio/video extensions yt-dlp may produce across different sites
_AUDIO_EXTENSIONS = {
    ".m4a", ".mp3", ".webm", ".m4s", ".opus", ".aac", ".ogg",
    ".flac", ".wav", ".mp4", ".mkv", ".3gp", ".wma", ".wmv",
}


def download_audio(url: str, output_dir: Path) -> Path:
    """Download best audio from URL, return file path."""
    output_dir.mkdir(parents=True, exist_ok=True)
    log.info("Downloading audio from: %s", url)

    # Record files that existed before download so we can identify the new one
    before = set(output_dir.iterdir())

    result = subprocess.run(
        [sys.executable, "-m", "yt_dlp",
         "-f", "bestaudio[ext=m4a]/bestaudio",
         "-o", str(output_dir / "%(id)s.%(ext)s"),
         "--no-playlist",
         "--no-progress",
         url],
        check=True,
        capture_output=True,
        text=True,
    )
    if result.stderr:
        for line in result.stderr.strip().splitlines():
            log.debug("yt-dlp: %s", line)

    # Find the newly created file (robust against any extension)
    after = set(output_dir.iterdir())
    new_files = after - before
    for f in sorted(new_files, key=lambda x: x.stat().st_mtime, reverse=True):
        if f.suffix.lower() in _AUDIO_EXTENSIONS:
            log.info("Downloaded: %s (%.1f MB)", f.name, f.stat().st_size / 1e6)
            return f

    raise FileNotFoundError(f"No audio file found in {output_dir}")


# ─── Transcription ───────────────────────────────────────────────────

def detect_device() -> str:
    """Return 'cuda' if GPU available, else 'cpu'."""
    try:
        import ctranslate2
        if ctranslate2.get_cuda_device_count() > 0:
            return "cuda"
    except Exception:
        pass
    return "cpu"


def transcribe(
    audio_path: Path,
    model_size: str = "small",
    language: str = "zh",
    device: str = "auto",
    compute_type: str = "auto",
) -> dict:
    """
    Transcribe an audio file with faster-whisper.

    Args:
        audio_path: Path to audio file (m4a, mp3, wav, etc.)
        model_size: 'tiny', 'small', 'medium', 'large-v3'
        language: Language code or None for auto-detect
        device: 'cuda', 'cpu', or 'auto' (default)
        compute_type: 'float16', 'int8', or 'auto'

    Returns:
        dict with keys: text, segments, language, duration, audio_file
    """
    from faster_whisper import WhisperModel

    if device == "auto":
        device = detect_device()
    if compute_type == "auto":
        compute_type = "float16" if device == "cuda" else "int8"

    log.info("Loading model '%s' on %s (%s)...", model_size, device, compute_type)

    model = WhisperModel(model_size, device=device, compute_type=compute_type)
    segments, info = model.transcribe(
        str(audio_path),
        beam_size=5,
        language=language,
        vad_filter=True,  # filter out silence
    )

    log.info("Detected language: %s (confidence: %.2f)", info.language, info.language_probability)
    log.info("Duration: %.1f seconds", info.duration)

    result = {
        "language": info.language,
        "language_prob": round(info.language_probability, 2),
        "duration": round(info.duration, 1),
        "segments": [],
        "text": "",
    }

    lines = []
    for seg in segments:
        result["segments"].append({
            "start": round(seg.start, 1),
            "end": round(seg.end, 1),
            "text": seg.text.strip(),
        })
        lines.append(f"[{seg.start:06.1f}s - {seg.end:06.1f}s] {seg.text.strip()}")

    result["text"] = "\n".join(lines)
    result["segment_count"] = len(result["segments"])
    result["audio_file"] = str(audio_path)

    return result


# ─── Main Pipeline ──────────────────────────────────────────────────

def transcribe_url(
    url: str,
    model_size: str = "small",
    language: str = "zh",
    device: str = "auto",
    output_dir: Path = None,
    save_txt: bool = True,
    keep_audio: bool = True,
) -> dict:
    """
    Download audio from URL and transcribe it.

    Args:
        url: Bilibili / YouTube / any yt-dlp supported URL
        model_size: Whisper model size
        language: Language code (None = auto-detect)
        device: 'cuda', 'cpu', or 'auto'
        output_dir: Where to save audio and transcript (default: ./output/)
        save_txt: Save transcript as .txt alongside audio
        keep_audio: Keep the downloaded audio file after transcription (default: True)

    Returns:
        dict with transcription result
    """
    if output_dir is None:
        output_dir = Path.cwd() / "output"

    audio_path = download_audio(url, output_dir)
    result = transcribe(audio_path, model_size, language, device)

    if save_txt:
        txt_path = audio_path.with_suffix(".txt")
        txt_path.write_text(result["text"], encoding="utf-8")
        result["txt_file"] = str(txt_path)
        log.info("Transcript saved to: %s", txt_path)

    if not keep_audio:
        audio_path.unlink()
        log.info("Audio deleted: %s", audio_path.name)

    return result


# ─── CLI ────────────────────────────────────────────────────────────

def main():
    parser = argparse.ArgumentParser(
        description="Bilibili video transcription with local GPU (faster-whisper).",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python transcribe.py "https://www.bilibili.com/video/BV1xr7R6yELz"
  python transcribe.py "https://www.bilibili.com/video/BV..." --model medium
  python transcribe.py "https://www.bilibili.com/video/BV..." --device cpu
  python transcribe.py "https://www.bilibili.com/video/BV..." --json --output ./subtitles/
        """,
    )
    parser.add_argument("url", help="Video URL (Bilibili, YouTube, or any yt-dlp supported site)")
    parser.add_argument("--model", default="small", choices=["tiny", "small", "medium", "large-v3"],
                        help="Whisper model size (default: small)")
    parser.add_argument("--language", default="zh", help="Language code, e.g. zh, en, ja, auto")
    parser.add_argument("--device", default="auto", choices=["auto", "cuda", "cpu"],
                        help="Compute device (default: auto-detect)")
    parser.add_argument("--output", "-o", default="./output", help="Output directory (default: ./output/)")
    parser.add_argument("--json", action="store_true", help="Output JSON instead of plain text")
    parser.add_argument("--no-save", action="store_true", help="Don't save transcript to file")
    parser.add_argument("--keep-audio", action="store_true", default=True,
                        help="Keep downloaded audio after transcription (default: keep)")
    parser.add_argument("--no-keep-audio", action="store_false", dest="keep_audio",
                        help="Delete audio after transcription to save disk space")

    args = parser.parse_args()

    try:
        result = transcribe_url(
            url=args.url,
            model_size=args.model,
            language=args.language if args.language != "auto" else None,
            device=args.device,
            output_dir=Path(args.output),
            save_txt=not args.no_save,
            keep_audio=args.keep_audio,
        )

        if args.json:
            out = {k: v for k, v in result.items() if k != "segments"}
            print(json.dumps(out, ensure_ascii=False, indent=2))
        else:
            print(result["text"])
            print(f"\n✓ Done — {result['segment_count']} segments, {result['duration']}s")
            if "txt_file" in result:
                print(f"  Saved to: {result['txt_file']}")

    except Exception as e:
        log.error("Failed: %s", e)
        sys.exit(1)


if __name__ == "__main__":
    main()
