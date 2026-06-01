"""
TranscribeX Engine — Powered by faster-whisper
Free, open-source, offline video-to-text transcription.
Supports all English accents. No API keys needed.
"""

import os
import sys
import json
import time
import argparse
import threading
from pathlib import Path
from datetime import datetime

# ── Dependency check ────────────────────────────────────────────────────────
def check_and_install():
    """Auto-install missing packages."""
    required = {
        "faster_whisper": "faster-whisper",
        "av": "av",
    }
    missing = []
    for module, pkg in required.items():
        try:
            __import__(module)
        except ImportError:
            missing.append(pkg)

    if missing:
        print(f"[Setup] Installing: {', '.join(missing)}")
        import subprocess
        subprocess.check_call([sys.executable, "-m", "pip", "install", "--quiet"] + missing)
        print("[Setup] Done. Reloading...")

check_and_install()

from faster_whisper import WhisperModel, BatchedInferencePipeline

# ── Constants ────────────────────────────────────────────────────────────────
SUPPORTED_FORMATS = {
    ".mp4", ".mkv", ".avi", ".mov", ".webm", ".flv",
    ".m4v", ".wmv", ".3gp", ".ts", ".mts", ".m2ts",
    ".mp3", ".wav", ".flac", ".m4a", ".ogg", ".wma", ".aac"
}

MODEL_SIZES = {
    "tiny":   "~75MB  | Fastest | Good for clear audio",
    "base":   "~145MB | Fast    | Good for most uses",
    "small":  "~465MB | Medium  | Great accent handling",
    "medium": "~1.5GB | Slower  | Excellent accuracy",
    "large-v3": "~3GB | Slowest | Best accuracy & accents",
    "distil-large-v3": "~1.5GB | Fast + Accurate | English optimized ⭐",
}

# ── SRT / VTT / TXT formatters ───────────────────────────────────────────────
def fmt_time_srt(seconds: float) -> str:
    h = int(seconds // 3600)
    m = int((seconds % 3600) // 60)
    s = int(seconds % 60)
    ms = int((seconds % 1) * 1000)
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"

def fmt_time_vtt(seconds: float) -> str:
    return fmt_time_srt(seconds).replace(",", ".")

def segments_to_srt(segments) -> str:
    lines = []
    for i, seg in enumerate(segments, 1):
        lines.append(f"{i}")
        lines.append(f"{fmt_time_srt(seg.start)} --> {fmt_time_srt(seg.end)}")
        lines.append(seg.text.strip())
        lines.append("")
    return "\n".join(lines)

def segments_to_vtt(segments) -> str:
    lines = ["WEBVTT", ""]
    for i, seg in enumerate(segments, 1):
        lines.append(f"{i}")
        lines.append(f"{fmt_time_vtt(seg.start)} --> {fmt_time_vtt(seg.end)}")
        lines.append(seg.text.strip())
        lines.append("")
    return "\n".join(lines)

def segments_to_txt(segments) -> str:
    return "\n".join(seg.text.strip() for seg in segments)

def segments_to_json(segments, info) -> str:
    data = {
        "language": info.language,
        "duration": info.duration,
        "segments": [
            {
                "id": i,
                "start": round(seg.start, 3),
                "end": round(seg.end, 3),
                "text": seg.text.strip(),
                "avg_logprob": round(seg.avg_logprob, 4),
                "no_speech_prob": round(seg.no_speech_prob, 4),
            }
            for i, seg in enumerate(segments)
        ]
    }
    return json.dumps(data, indent=2, ensure_ascii=False)

# ── Main Transcriber ─────────────────────────────────────────────────────────
class TranscribeX:
    def __init__(self, model_size="distil-large-v3", device="auto", compute_type="auto"):
        self.model_size = model_size
        self._model = None
        self._lock = threading.Lock()

        # Auto-detect device
        if device == "auto":
            try:
                import ctranslate2
                providers = ctranslate2.get_supported_compute_types("cuda")
                device = "cuda" if providers else "cpu"
            except Exception:
                device = "cpu"

        if compute_type == "auto":
            compute_type = "float16" if device == "cuda" else "int8"

        self.device = device
        self.compute_type = compute_type
        print(f"[TranscribeX] Device: {device.upper()} | Compute: {compute_type} | Model: {model_size}")

    def _load_model(self):
        if self._model is None:
            print(f"[TranscribeX] Loading model '{self.model_size}'... (first run downloads it)")
            self._model = WhisperModel(
                self.model_size,
                device=self.device,
                compute_type=self.compute_type,
            )
            print("[TranscribeX] Model ready!")
        return self._model

    def transcribe(
        self,
        input_path: str,
        output_formats=("txt", "srt"),
        output_dir: str = None,
        language="en",
        task="transcribe",
        beam_size=5,
        vad_filter=True,
        progress_callback=None,
    ) -> dict:
        """
        Transcribe a single video/audio file.
        Returns dict with paths of generated output files.
        """
        input_path = Path(input_path)
        if not input_path.exists():
            raise FileNotFoundError(f"File not found: {input_path}")

        suffix = input_path.suffix.lower()
        if suffix not in SUPPORTED_FORMATS:
            raise ValueError(f"Unsupported format: {suffix}. Supported: {SUPPORTED_FORMATS}")

        out_dir = Path(output_dir) if output_dir else input_path.parent / "transcriptions"
        out_dir.mkdir(parents=True, exist_ok=True)

        stem = input_path.stem
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        out_base = out_dir / f"{stem}_{timestamp}"

        model = self._load_model()

        if progress_callback:
            progress_callback(0, f"Transcribing: {input_path.name}")

        t0 = time.time()
        segments_gen, info = model.transcribe(
            str(input_path),
            language=language if language != "auto" else None,
            task=task,
            beam_size=beam_size,
            vad_filter=vad_filter,
            vad_parameters=dict(min_silence_duration_ms=500),
        )

        # Materialise the generator (with optional progress)
        segments = []
        total = info.duration if info.duration else 1
        for seg in segments_gen:
            segments.append(seg)
            if progress_callback:
                pct = min(99, int(seg.end / total * 100))
                progress_callback(pct, f"Processing {seg.end:.0f}s / {total:.0f}s")

        elapsed = time.time() - t0
        speed = info.duration / elapsed if elapsed > 0 else 0

        if progress_callback:
            progress_callback(100, "Writing output files...")

        # Write outputs
        written = {}
        if "txt" in output_formats:
            p = str(out_base) + ".txt"
            Path(p).write_text(segments_to_txt(segments), encoding="utf-8")
            written["txt"] = p

        if "srt" in output_formats:
            p = str(out_base) + ".srt"
            Path(p).write_text(segments_to_srt(segments), encoding="utf-8")
            written["srt"] = p

        if "vtt" in output_formats:
            p = str(out_base) + ".vtt"
            Path(p).write_text(segments_to_vtt(segments), encoding="utf-8")
            written["vtt"] = p

        if "json" in output_formats:
            p = str(out_base) + ".json"
            Path(p).write_text(segments_to_json(segments, info), encoding="utf-8")
            written["json"] = p

        result = {
            "input": str(input_path),
            "language": info.language,
            "duration_s": round(info.duration, 1),
            "elapsed_s": round(elapsed, 1),
            "speed_x": round(speed, 1),
            "outputs": written,
            "segments": segments,
            "plain_text": segments_to_txt(segments),
        }

        if progress_callback:
            progress_callback(100, f"Done! {speed:.1f}x realtime")

        return result

    def batch_transcribe(
        self,
        input_paths: list,
        output_formats=("txt", "srt"),
        output_dir: str = None,
        language="en",
        task="transcribe",
        progress_callback=None,
    ) -> list:
        """
        Batch-transcribe multiple files. Returns list of result dicts.
        """
        results = []
        total = len(input_paths)

        for idx, path in enumerate(input_paths):
            def file_progress(pct, msg, idx=idx, total=total):
                if progress_callback:
                    overall = int((idx / total) * 100 + pct / total)
                    progress_callback(overall, f"[{idx+1}/{total}] {msg}")

            try:
                file_progress(0, f"Starting {Path(path).name}")
                result = self.transcribe(
                    input_path=path,
                    output_formats=output_formats,
                    output_dir=output_dir,
                    language=language,
                    task=task,
                    progress_callback=file_progress,
                )
                result["status"] = "success"
            except Exception as e:
                result = {
                    "input": str(path),
                    "status": "error",
                    "error": str(e),
                }
            results.append(result)

        return results


# ── CLI Interface ────────────────────────────────────────────────────────────
def cli():
    parser = argparse.ArgumentParser(
        description="TranscribeX — Free video-to-text transcription using faster-whisper",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python transcribe_engine.py video.mp4
  python transcribe_engine.py video.mp4 --formats txt srt vtt json
  python transcribe_engine.py *.mp4 --batch --output-dir ./transcriptions
  python transcribe_engine.py video.mp4 --model large-v3 --language en
        """
    )
    parser.add_argument("inputs", nargs="+", help="Video/audio file(s) to transcribe")
    parser.add_argument("--model", default="distil-large-v3",
                        choices=list(MODEL_SIZES.keys()),
                        help="Whisper model size (default: distil-large-v3)")
    parser.add_argument("--formats", nargs="+", default=["txt", "srt"],
                        choices=["txt", "srt", "vtt", "json"],
                        help="Output formats (default: txt srt)")
    parser.add_argument("--output-dir", default=None,
                        help="Output directory (default: ./transcriptions next to input)")
    parser.add_argument("--language", default="en",
                        help="Language code (default: en). Use 'auto' for detection.")
    parser.add_argument("--batch", action="store_true",
                        help="Batch mode — process all inputs together")
    parser.add_argument("--list-models", action="store_true",
                        help="List available models and exit")

    args = parser.parse_args()

    if args.list_models:
        print("\nAvailable models:")
        for name, desc in MODEL_SIZES.items():
            print(f"  {name:25s} {desc}")
        return

    tx = TranscribeX(model_size=args.model)

    def progress(pct, msg):
        bar = "█" * (pct // 5) + "░" * (20 - pct // 5)
        print(f"\r[{bar}] {pct:3d}% — {msg}", end="", flush=True)

    if args.batch or len(args.inputs) > 1:
        results = tx.batch_transcribe(
            args.inputs,
            output_formats=args.formats,
            output_dir=args.output_dir,
            language=args.language,
            progress_callback=progress,
        )
        print()
        for r in results:
            if r["status"] == "success":
                print(f"\n✅ {Path(r['input']).name}")
                print(f"   Duration: {r['duration_s']}s | Speed: {r['speed_x']}x")
                for fmt, path in r["outputs"].items():
                    print(f"   [{fmt.upper()}] {path}")
            else:
                print(f"\n❌ {Path(r['input']).name}: {r['error']}")
    else:
        result = tx.transcribe(
            args.inputs[0],
            output_formats=args.formats,
            output_dir=args.output_dir,
            language=args.language,
            progress_callback=progress,
        )
        print()
        print(f"\n✅ Done! Duration: {result['duration_s']}s | Speed: {result['speed_x']}x realtime")
        for fmt, path in result["outputs"].items():
            print(f"   [{fmt.upper()}] {path}")
        print(f"\n--- Preview ---\n{result['plain_text'][:500]}...")


if __name__ == "__main__":
    cli()
