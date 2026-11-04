# Faceless Video Pipeline 🎬

A free, local pipeline for making faceless YouTube documentary videos end-to-end:
**research → script → AI voice → images → FFmpeg assembly → upload-ready MP4 with burned-in captions.**

This is the exact workflow behind my channel **The Hidden Archive** — built with open tools, running on a normal machine, at **₹0 tool cost**.

## 📺 Made with this pipeline

- [12 MORE FAMOUS WOMEN Who Had NO CLUE Their Husbands Were GAY](https://youtu.be/DbQatIMkde8) — 17:38, archival photos + illustrations
- [12 FAMOUS STARS Who Hid a SECRET CHILD](https://youtu.be/wbw5Swsj5Bo) — 18:50, 24 public-domain/CC photos + 11 illustrations

## 🧩 How it works

| Step | Script | What it does |
|------|--------|--------------|
| 1. Voice | `gen_voice.py` | Turns per-section script files (`text/s00.txt`, `s01.txt`, …) into narration WAVs with [Kokoro TTS](https://huggingface.co/hexgrad/Kokoro-82M) — free, local, no API key |
| 2. Images | `gen_images.py` | Generates 2D documentary-style illustrations from a prompt list via Pollinations (free) — used only where no public-domain photo exists |
| 3. Build | `build_video.py` | Assembles everything with FFmpeg: slow Ken Burns zoom on stills, crossfades, a low dark music bed, and white bold captions burned in from an SRT file |

Photos come first from **public-domain / CC sources** (Wikimedia Commons, PICRYL, Library of Congress, Archive.org) — illustrations fill the gaps. Every video ships with a `photo-sources.md` listing each shot's source and licence.

## 🚀 Quick start

```bash
# 1) Narration — one .txt file per section in text/
python gen_voice.py --text-dir text --out audio --voice bm_george --lang en-gb --speed 0.95

# 2) Illustrations — one prompt per line in prompts.txt
python gen_images.py --prompts prompts.txt --out images

# 3) Final video — shots.json lists images in order; captions.srt on the voice timeline
python build_video.py --shots shots.json --audio-dir audio --captions captions.srt --out final.mp4
```

## 🛠️ Tools

- **Kokoro TTS** (Apache-2.0) — local text-to-speech, English + Hindi voices
- **FFmpeg** — video assembly, zoompan/xfade, caption burn-in
- **Pollinations** — free AI illustrations
- **Wikimedia Commons / PICRYL / LOC** — public-domain archival photos

## 📝 Notes

- Documentary pace ≈ 135 wpm: generate the voice slightly fast, then slow it with pitch-preserving `atempo` for a calm narration feel.
- Small archival photos look best centred over a blurred, enlarged copy of themselves.
- Always attribute: contested claims are narrated with "biographers report…", never as bare fact.

---

*Built and used by [Tufan Tudu](https://tufantudu.github.io) — Creator • Storyteller • Builder*
