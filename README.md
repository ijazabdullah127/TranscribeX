# 🎙️ TranscribeX — Free Video to Text Transcription

**100% Free · Open Source · Offline · No API Keys · All English Accents**

Powered by [faster-whisper](https://github.com/SYSTRAN/faster-whisper) — a 4× faster reimplementation of OpenAI Whisper. Trained on 680,000 hours of audio, handles all English accents (British, American, Australian, Indian, Scottish, Irish, South African, and more).

---

## ✨ Features

- **Beautiful Web UI** — drag-and-drop, easy controls, live progress
- **Batch Transcription** — drop an entire folder, process all at once
- **All English Accents** — trained on massive diverse data
- **Multiple Output Formats** — TXT, SRT (subtitles), VTT, JSON
- **Timestamped Subtitles** — SRT/VTT ready for YouTube, VLC, Premiere
- **GPU Acceleration** — auto-detects NVIDIA GPU for 10–20× speed
- **CLI Mode** — use from terminal for scripting/automation
- **100% Offline** — your audio never leaves your machine
- **No API key** — completely free, forever

---

## 🚀 Quick Start

### Windows
```
Double-click: start_windows.bat
```
Then open **http://localhost:5000** in your browser.

### Mac / Linux
```bash
chmod +x start_mac_linux.sh
./start_mac_linux.sh
```
Browser opens automatically at **http://localhost:5000**.

### Manual (any OS)
```bash
pip install -r requirements.txt
python server.py
# Open http://localhost:5000
```

---

## 💻 CLI Usage

### Single file
```bash
python transcribe_engine.py video.mp4
```

### Multiple output formats
```bash
python transcribe_engine.py video.mp4 --formats txt srt vtt json
```

### Batch multiple files
```bash
python transcribe_engine.py video1.mp4 video2.mkv lecture.m4a --batch --output-dir ./out
```

### Choose model
```bash
python transcribe_engine.py video.mp4 --model large-v3
```

### Auto-detect language
```bash
python transcribe_engine.py video.mp4 --language auto
```

### List models
```bash
python transcribe_engine.py --list-models
```

---

## 🧠 Model Guide

| Model | Size | Speed | Accuracy | Best For |
|-------|------|-------|----------|----------|
| `tiny` | 75MB | ⚡⚡⚡⚡ | ★★☆☆☆ | Quick drafts |
| `base` | 145MB | ⚡⚡⚡ | ★★★☆☆ | General use |
| `small` | 465MB | ⚡⚡ | ★★★★☆ | Good accents |
| `medium` | 1.5GB | ⚡ | ★★★★☆ | High accuracy |
| `distil-large-v3` ⭐ | 1.5GB | ⚡⚡ | ★★★★★ | **Best for English** |
| `large-v3` | 3GB | slow | ★★★★★ | Maximum accuracy |

**Recommendation:** `distil-large-v3` — best balance of speed and accuracy for English.

---

## 📁 Supported Formats

**Video:** MP4, MKV, AVI, MOV, WEBM, FLV, M4V, WMV, 3GP, TS, MTS, M2TS

**Audio:** MP3, WAV, FLAC, M4A, OGG, WMA, AAC

---

## ⚡ GPU Acceleration (Optional)

If you have an NVIDIA GPU:

```bash
# CUDA 12 (recommended)
pip install nvidia-cublas-cu12 nvidia-cudnn-cu12

# Then set library path (Linux/Mac):
export LD_LIBRARY_PATH=$(python3 -c 'import nvidia.cublas.lib, nvidia.cudnn.lib, os; print(os.path.dirname(nvidia.cublas.lib.__file__) + ":" + os.path.dirname(nvidia.cudnn.lib.__file__))')
```

Windows: Download the CUDA Toolkit from [nvidia.com](https://developer.nvidia.com/cuda-downloads) and install it — faster-whisper will auto-detect your GPU.

---

## 📤 Output File Locations

Transcriptions are saved to `./transcriptions/` next to `server.py`, named:

```
{original_filename}_{timestamp}.txt
{original_filename}_{timestamp}.srt
...
```

---

## 🏗️ Architecture

```
TranscribeX/
├── transcribe_engine.py   # Core AI engine (faster-whisper wrapper)
├── server.py              # Flask web server + REST API
├── static/
│   └── index.html         # Single-page web UI
├── requirements.txt       # Python dependencies
├── start_windows.bat      # Windows launcher
├── start_mac_linux.sh     # Mac/Linux launcher
├── uploads/               # Temp uploaded files (auto-created)
└── transcriptions/        # Output files (auto-created)
```

---

## 🔌 REST API

The web server exposes a simple API if you want to integrate:

| Endpoint | Method | Description |
|----------|--------|-------------|
| `POST /api/upload` | multipart | Upload files → returns file IDs |
| `POST /api/transcribe` | JSON | Start job → returns job_id |
| `GET /api/job/{id}` | — | Poll job progress & results |
| `GET /api/download/{file}` | — | Download output file |
| `GET /api/models` | — | List available models |

---

## 🛠️ Troubleshooting

**Slow transcription?**
→ Use a smaller model (`base` or `small`) or install GPU support.

**Out of memory?**
→ Use `tiny` or `base` model.

**First run is slow?**
→ The model downloads once (~150MB–3GB depending on model). Subsequent runs are fast.

**"Module not found" error?**
→ Run: `pip install -r requirements.txt`

---

## 📜 License

MIT License — free for personal and commercial use.

- [faster-whisper](https://github.com/SYSTRAN/faster-whisper) — MIT
- [OpenAI Whisper](https://github.com/openai/whisper) — MIT
- [Flask](https://flask.palletsprojects.com/) — BSD
