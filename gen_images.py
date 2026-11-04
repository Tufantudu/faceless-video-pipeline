"""Generate documentary-style illustrations from a prompt list via Pollinations (free).

Usage:
    python gen_images.py --prompts prompts.txt --out images

prompts.txt: one prompt per line; blank lines and lines starting with # are skipped.
Files are saved as images/01.png, images/02.png, ... in order.
A consistent style suffix is appended to every prompt so a whole video looks uniform.
"""
import argparse
import time
import urllib.parse
import urllib.request
from pathlib import Path

STYLE = "flat 2D illustration, old Hollywood golden age, muted sepia and navy palette, cinematic, no text"


def fetch(prompt: str, seed: int) -> bytes:
    full = f"{prompt}, {STYLE}"
    url = (
        "https://image.pollinations.ai/prompt/"
        + urllib.parse.quote(full)
        + f"?width=1280&height=720&seed={seed}&nologo=true&model=flux"
    )
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=180) as r:
        return r.read()


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--prompts", default="prompts.txt")
    ap.add_argument("--out", default="images")
    args = ap.parse_args()

    out_dir = Path(args.out)
    out_dir.mkdir(parents=True, exist_ok=True)

    lines = [
        ln.strip()
        for ln in Path(args.prompts).read_text(encoding="utf-8").splitlines()
        if ln.strip() and not ln.strip().startswith("#")
    ]
    for i, prompt in enumerate(lines, start=1):
        out_path = out_dir / f"{i:02d}.png"
        if out_path.exists() and out_path.stat().st_size > 10_000:
            print(f"skip {out_path} (exists)")
            continue
        for attempt in range(3):
            try:
                data = fetch(prompt, seed=1000 + i)
                out_path.write_bytes(data)
                print(f"OK {out_path}  {len(data) // 1024} KB")
                break
            except Exception as e:  # rate limits happen; back off and retry
                print(f"retry {i} ({e})")
                time.sleep(20 * (attempt + 1))
        time.sleep(3)


if __name__ == "__main__":
    main()
