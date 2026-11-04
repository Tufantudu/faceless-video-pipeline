"""Generate narration WAVs from per-section text files using Kokoro TTS (local, free).

Usage:
    python gen_voice.py --text-dir text --out audio --voice bm_george --lang en-gb --speed 0.95

Expects text/s00.txt, text/s01.txt, ... and writes audio/s00.wav, audio/s01.wav, ...
Requires: kokoro + soundfile (pip install kokoro soundfile), and the Kokoro model files.
"""
import argparse
from pathlib import Path

from kokoro import KPipeline
import soundfile as sf


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--text-dir", default="text")
    ap.add_argument("--out", default="audio")
    ap.add_argument("--voice", default="bm_george", help="Kokoro voice id, e.g. bm_george (EN), hm_omega (HI)")
    ap.add_argument("--lang", default="en-gb", help="Kokoro language code, e.g. en-gb / en-us")
    ap.add_argument("--speed", type=float, default=0.95)
    args = ap.parse_args()

    text_dir = Path(args.text_dir)
    out_dir = Path(args.out)
    out_dir.mkdir(parents=True, exist_ok=True)

    pipeline = KPipeline(lang_code="en" if args.lang.startswith("en") else args.lang)

    for txt in sorted(text_dir.glob("*.txt")):
        text = txt.read_text(encoding="utf-8").strip()
        if not text:
            continue
        chunks = []
        for _, _, audio in pipeline(text, voice=args.voice, speed=args.speed):
            chunks.append(audio)
        if not chunks:
            print(f"!! no audio for {txt.name}")
            continue
        import numpy as np

        wav = np.concatenate(chunks)
        out_path = out_dir / (txt.stem + ".wav")
        sf.write(out_path, wav, 24000)
        print(f"OK {out_path}  {len(wav) / 24000:.1f}s")


if __name__ == "__main__":
    main()
