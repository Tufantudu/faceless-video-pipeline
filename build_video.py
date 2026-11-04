"""Assemble the final faceless documentary video with FFmpeg.

Inputs:
  shots.json  - list of sections; each section: {"audio": "audio/s00.wav",
                "images": ["images/hook1.png", "photos/case1.jpg", ...]}
                The section's images share its audio duration equally, with a
                slow Ken Burns zoom and crossfades between shots.
  captions.srt - subtitles on the final voice timeline (burned in, channel style)
  music.mp3    - optional dark ambient bed, mixed low under the narration

Usage:
    python build_video.py --shots shots.json --captions captions.srt --music music.mp3 --out final.mp4
    python build_video.py --shots shots.json --captions captions.srt --slow 0.90 --out final.mp4

Output: 1280x720, H.264 + AAC, 25 fps.
Small portrait photos are placed over a blurred enlarged copy of themselves
(set "fit": "blur" on a shot; default for portrait images).
"""
import argparse
import json
import subprocess
import sys
from pathlib import Path

W, H, FPS = 1280, 720, 25
XFADE = 0.6  # seconds of crossfade between shots


def probe_duration(path: str) -> float:
    out = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration",
         "-of", "csv=p=0", path],
        capture_output=True, text=True, check=True,
    )
    return float(out.stdout.strip())


def render_shot(img: str, dur: float, out: Path, blur_bg: bool) -> None:
    """One still -> a silent video clip with a slow zoom."""
    if blur_bg:
        vf = (
            f"split[a][b];[a]scale={W}:{H},gblur=sigma=40,eq=brightness=-0.08[bg];"
            f"[b]scale={W}:{H}:force_original_aspect_ratio=decrease[fgs];"
            f"[bg][fgs]overlay=(W-w)/2:(H-h)/2,"
            f"zoompan=z='min(zoom+0.0008,1.12)':d={int(dur * FPS)}:s={W}x{H}:fps={FPS},"
            "format=yuv420p"
        )
    else:
        vf = (
            f"scale={W * 2}:{H * 2},"
            f"zoompan=z='min(zoom+0.0008,1.12)':d={int(dur * FPS)}:s={W}x{H}:fps={FPS},"
            "format=yuv420p"
        )
    subprocess.run(
        ["ffmpeg", "-y", "-v", "error", "-loop", "1", "-i", img,
         "-vf", vf, "-t", f"{dur:.3f}", "-c:v", "libx264", "-preset", "medium",
         "-crf", "20", str(out)],
        check=True,
    )


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--shots", default="shots.json")
    ap.add_argument("--captions", default="captions.srt")
    ap.add_argument("--music", default="")
    ap.add_argument("--slow", type=float, default=1.0,
                    help="pitch-preserving slow-down for the voice, e.g. 0.90")
    ap.add_argument("--out", default="final.mp4")
    ap.add_argument("--tmp", default="tmp")
    args = ap.parse_args()

    tmp = Path(args.tmp)
    tmp.mkdir(parents=True, exist_ok=True)
    sections = json.loads(Path(args.shots).read_text(encoding="utf-8"))

    # 1) per-shot silent clips
    shot_files: list[Path] = []
    for si, sec in enumerate(sections):
        dur = probe_duration(sec["audio"])
        if args.slow != 1.0:
            dur = dur / args.slow
        per = dur / len(sec["images"])
        for ii, img in enumerate(sec["images"]):
            clip = tmp / f"s{si:02d}_{ii:02d}.mp4"
            render_shot(img, per + XFADE, clip, blur_bg=sec.get("fit") == "blur")
            shot_files.append(clip)
    print(f"{len(shot_files)} shot clips rendered")

    # 2) concat with crossfades
    inputs: list[str] = []
    for f in shot_files:
        inputs += ["-i", str(f)]
    filters, prev, offset = [], "[0:v]", 0.0
    total = probe_duration(str(shot_files[0]))
    for i in range(1, len(shot_files)):
        d = probe_duration(str(shot_files[i]))
        offset += total - XFADE
        total += d - XFADE
        label = f"[x{i}]"
        filters.append(
            f"{prev}[{i}:v]xfade=transition=fade:duration={XFADE}:offset={offset:.3f}{label}"
        )
        prev = label
    video_only = tmp / "video_only.mp4"
    subprocess.run(
        ["ffmpeg", "-y", "-v", "error", *inputs,
         "-filter_complex", ";".join(filters), "-map", prev,
         "-c:v", "libx264", "-preset", "medium", "-crf", "20", str(video_only)],
        check=True,
    )
    print(f"video track done: {total:.1f}s")

    # 3) voice track: sections in order, optional slow-down, 0.35s gaps
    voice_parts = []
    for si, sec in enumerate(sections):
        part = tmp / f"v{si:02d}.wav"
        cmd = ["ffmpeg", "-y", "-v", "error", "-i", sec["audio"]]
        if args.slow != 1.0:
            cmd += ["-filter:a", f"atempo={args.slow}"]
        cmd += ["-ar", "48000", str(part)]
        subprocess.run(cmd, check=True)
        voice_parts.append(part)
        gap = tmp / f"g{si:02d}.wav"
        subprocess.run(
            ["ffmpeg", "-y", "-v", "error", "-f", "lavfi",
             "-i", "anullsrc=r=48000:cl=stereo", "-t", "0.35", str(gap)],
            check=True,
        )
        voice_parts.append(gap)
    concat_list = tmp / "voice.txt"
    concat_list.write_text(
        "\n".join(f"file '{p.resolve()}'" for p in voice_parts), encoding="utf-8"
    )
    voice = tmp / "voice.wav"
    subprocess.run(
        ["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0",
         "-i", str(concat_list), "-c:a", "pcm_s16le", str(voice)],
        check=True,
    )

    # 4) final mix: voice (+ music bed low), captions burned in
    cmd = ["ffmpeg", "-y", "-v", "error", "-i", str(video_only), "-i", str(voice)]
    if args.music:
        cmd += ["-i", args.music]
        fc = (
            f"[2:a]volume=0.10[music];[1:a][music]amix=inputs=2:duration=first[aout];"
            f"[0:v]subtitles={args.captions}:force_style="
            "'FontName=DejaVu Sans,FontSize=17,Bold=1,PrimaryColour=&HFFFFFF,"
            "OutlineColour=&H000000,Outline=2,Alignment=2,MarginV=28'[vout]"
        )
        cmd += ["-filter_complex", fc, "-map", "[vout]", "-map", "[aout]"]
    else:
        fc = (
            f"[0:v]subtitles={args.captions}:force_style="
            "'FontName=DejaVu Sans,FontSize=17,Bold=1,PrimaryColour=&HFFFFFF,"
            "OutlineColour=&H000000,Outline=2,Alignment=2,MarginV=28'[vout]"
        )
        cmd += ["-filter_complex", fc, "-map", "[vout]", "-map", "1:a"]
    cmd += ["-c:v", "libx264", "-preset", "medium", "-crf", "20",
            "-c:a", "aac", "-b:a", "160k", "-shortest", args.out]
    subprocess.run(cmd, check=True)
    print(f"DONE {args.out}")


if __name__ == "__main__":
    sys.exit(main())
