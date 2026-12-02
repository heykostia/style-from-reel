#!/usr/bin/env python3
"""Measure a reference video for the style-from-reel skill.

Writes into --out:
  metrics.json        size, fps, duration, cuts, shot lengths, loudness, speech pace
  sheets/sheet_NN.jpg contact sheets (one frame every --every seconds)
  shots/shot_NNN_<t>.jpg  one frame from the middle of each shot
  transcript.json/.txt    only if faster-whisper is installed and --whisper is not "none"

Needs ffmpeg and ffprobe on PATH. Standard library only (faster-whisper optional).
"""
import argparse
import json
import re
import shutil
import statistics
import subprocess
import sys
from pathlib import Path


def run(cmd):
    return subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")


def need(tool):
    if shutil.which(tool) is None:
        sys.exit(f"ERROR: {tool} not found on PATH. Install ffmpeg first (it includes ffprobe).")


def probe(path):
    r = run(["ffprobe", "-v", "error", "-print_format", "json", "-show_format", "-show_streams", str(path)])
    if r.returncode != 0:
        sys.exit(f"ERROR: ffprobe could not read the file:\n{r.stderr.strip()}")
    data = json.loads(r.stdout)
    video = next((s for s in data["streams"] if s.get("codec_type") == "video"), None)
    audio = next((s for s in data["streams"] if s.get("codec_type") == "audio"), None)
    if video is None:
        sys.exit("ERROR: no video stream found.")
    num, _, den = video.get("avg_frame_rate", "0/1").partition("/")
    fps = float(num) / float(den or 1) if float(den or 1) else 0.0
    duration = float(data["format"].get("duration") or video.get("duration") or 0)
    rotation = 0
    for sd in video.get("side_data_list", []) or []:
        if "rotation" in sd:
            rotation = int(sd["rotation"])
    w, h = int(video["width"]), int(video["height"])
    if abs(rotation) in (90, 270):
        w, h = h, w
    return {
        "width": w,
        "height": h,
        "orientation": "vertical" if h > w else ("horizontal" if w > h else "square"),
        "fps": round(fps, 3),
        "duration_s": round(duration, 2),
        "has_audio": audio is not None,
    }


def detect_cuts(path, threshold):
    r = run(["ffmpeg", "-hide_banner", "-nostats", "-i", str(path),
             "-filter:v", f"select='gt(scene,{threshold})',showinfo", "-an", "-f", "null", "-"])
    times = [float(m) for m in re.findall(r"pts_time:\s*([0-9.]+)", r.stderr)]
    cuts = []
    for t in sorted(times):
        if not cuts or t - cuts[-1] > 0.15:  # merge detections closer than ~4 frames
            cuts.append(round(t, 3))
    return cuts


def shot_stats(cuts, duration):
    bounds = [0.0] + cuts + [duration]
    shots = [(bounds[i], bounds[i + 1]) for i in range(len(bounds) - 1) if bounds[i + 1] - bounds[i] > 0.05]
    lengths = [b - a for a, b in shots]
    stats = {
        "shot_count": len(shots),
        "cut_count": len(cuts),
        "cuts_per_10s": round(len(cuts) / duration * 10, 2) if duration else 0,
        "shot_avg_s": round(statistics.mean(lengths), 2) if lengths else 0,
        "shot_median_s": round(statistics.median(lengths), 2) if lengths else 0,
        "shot_min_s": round(min(lengths), 2) if lengths else 0,
        "shot_max_s": round(max(lengths), 2) if lengths else 0,
    }
    return shots, stats


def loudness(path):
    r = run(["ffmpeg", "-hide_banner", "-nostats", "-i", str(path), "-vn",
             "-af", "ebur128=peak=true", "-f", "null", "-"])
    summary = r.stderr[r.stderr.rfind("Summary:"):] if "Summary:" in r.stderr else r.stderr
    i = re.search(r"I:\s*(-?[0-9.]+|-inf)\s*LUFS", summary)
    lra = re.search(r"LRA:\s*([0-9.]+)\s*LU", summary)
    peak = re.search(r"Peak:\s*(-?[0-9.]+|-inf)\s*dBFS", summary)
    def num(m):
        return None if not m or m.group(1) == "-inf" else float(m.group(1))
    return {"integrated_lufs": num(i), "loudness_range_lu": num(lra), "true_peak_dbtp": num(peak)}


def contact_sheets(path, out, every, cols, rows):
    out.mkdir(parents=True, exist_ok=True)
    vf = f"fps=1/{every},scale=270:-2,tile={cols}x{rows}:padding=4:color=black"
    r = run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i", str(path),
             "-vf", vf, "-q:v", "3", str(out / "sheet_%02d.jpg")])
    if r.returncode != 0:
        print(f"WARNING: contact sheets failed: {r.stderr.strip()[:300]}")
    return sorted(p.name for p in out.glob("sheet_*.jpg"))


def shot_frames(path, shots, out, limit):
    out.mkdir(parents=True, exist_ok=True)
    step = max(1, len(shots) // limit + (1 if len(shots) % limit else 0)) if len(shots) > limit else 1
    names = []
    for n, (a, b) in enumerate(shots[::step], start=1):
        t = (a + b) / 2
        name = f"shot_{n:03d}_{t:06.2f}s.jpg"
        run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-ss", f"{t:.3f}", "-i", str(path),
             "-frames:v", "1", "-vf", "scale=540:-2", "-q:v", "3", str(out / name)])
        if (out / name).exists():
            names.append(name)
    return names


def transcribe(path, out, model_name):
    try:
        from faster_whisper import WhisperModel  # noqa: optional dependency
    except ImportError:
        print("NOTE: faster-whisper not installed, transcript skipped (pip install faster-whisper).")
        return None
    try:
        model = WhisperModel(model_name, device="auto", compute_type="int8")
    except Exception:
        model = WhisperModel(model_name, device="cpu", compute_type="int8")
    segments, info = model.transcribe(str(path), word_timestamps=True, vad_filter=True)
    segs, words = [], []
    for s in segments:
        ws = [{"start": round(w.start, 2), "end": round(w.end, 2), "word": w.word.strip()} for w in (s.words or [])]
        words.extend(ws)
        segs.append({"start": round(s.start, 2), "end": round(s.end, 2), "text": s.text.strip(), "words": ws})
    (out / "transcript.json").write_text(json.dumps({"language": info.language, "segments": segs}, indent=2, ensure_ascii=False), encoding="utf-8")
    (out / "transcript.txt").write_text("\n".join(f"[{s['start']:6.2f}] {s['text']}" for s in segs), encoding="utf-8")
    if not words:
        return {"language": info.language, "word_count": 0}
    talk = words[-1]["end"] - words[0]["start"]
    gaps = [words[i + 1]["start"] - words[i]["end"] for i in range(len(words) - 1)]
    return {
        "language": info.language,
        "word_count": len(words),
        "words_per_s": round(len(words) / talk, 2) if talk > 0 else None,
        "first_word_s": words[0]["start"],
        "pauses_over_0_3s": sum(1 for g in gaps if g > 0.3),
        "longest_pause_s": round(max(gaps), 2) if gaps else 0,
    }


def main():
    ap = argparse.ArgumentParser(description="Measure a reference video for the style-from-reel skill.")
    ap.add_argument("video", help="path to the reference video file")
    ap.add_argument("--out", help="output folder (default: <video folder>/work)")
    ap.add_argument("--threshold", type=float, default=0.2, help="scene-cut sensitivity 0-1 (default 0.2)")
    ap.add_argument("--every", type=float, default=2.0, help="seconds between contact-sheet frames (default 2)")
    ap.add_argument("--max-shots", type=int, default=60, help="max shot frames to save (default 60)")
    ap.add_argument("--whisper", default="small", help="faster-whisper model, or 'none' to skip (default small)")
    args = ap.parse_args()

    need("ffmpeg")
    need("ffprobe")
    video = Path(args.video).expanduser().resolve()
    if not video.is_file():
        sys.exit(f"ERROR: file not found: {video}")
    out = Path(args.out).expanduser().resolve() if args.out else video.parent / "work"
    out.mkdir(parents=True, exist_ok=True)

    print("1/5 reading file info")
    info = probe(video)
    cols, rows = (6, 3) if info["orientation"] == "vertical" else (4, 4)

    print("2/5 finding cuts")
    cuts = detect_cuts(video, args.threshold)
    shots, stats = shot_stats(cuts, info["duration_s"])

    print("3/5 measuring loudness")
    loud = loudness(video) if info["has_audio"] else None

    print("4/5 saving frames")
    sheets = contact_sheets(video, out / "sheets", args.every, cols, rows)
    frames = shot_frames(video, shots, out / "shots", args.max_shots)

    speech = None
    if args.whisper.lower() != "none" and info["has_audio"]:
        print(f"5/5 transcribing (faster-whisper {args.whisper})")
        speech = transcribe(video, out, args.whisper)
    else:
        print("5/5 transcript skipped")

    metrics = {
        "file": video.name,
        "video": info,
        "pacing": stats,
        "cut_times_s": cuts,
        "loudness": loud,
        "speech": speech,
        "contact_sheets": {"folder": "sheets", "seconds_per_frame": args.every, "grid": f"{cols}x{rows}", "files": sheets},
        "shot_frames": {"folder": "shots", "files": frames},
        "settings": {"threshold": args.threshold},
    }
    (out / "metrics.json").write_text(json.dumps(metrics, indent=2), encoding="utf-8")

    print()
    print(f"{info['width']}x{info['height']} {info['orientation']}, {info['fps']} fps, {info['duration_s']} s")
    print(f"cuts: {stats['cut_count']}  shots: avg {stats['shot_avg_s']} s, median {stats['shot_median_s']} s, "
          f"min {stats['shot_min_s']} s, max {stats['shot_max_s']} s  ({stats['cuts_per_10s']} cuts per 10 s)")
    if loud:
        print(f"loudness: {loud['integrated_lufs']} LUFS, true peak {loud['true_peak_dbtp']} dBTP, LRA {loud['loudness_range_lu']} LU")
    if speech and speech.get("word_count"):
        print(f"speech: {speech['word_count']} words, {speech['words_per_s']} words/s, "
              f"first word at {speech['first_word_s']} s, {speech['pauses_over_0_3s']} pauses over 0.3 s")
    print(f"saved: {len(sheets)} contact sheets, {len(frames)} shot frames, metrics.json -> {out}")


if __name__ == "__main__":
    main()
