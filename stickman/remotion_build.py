"""Remotion renders the picture (camera, particles, animated subtitles, transitions); ffmpeg lays the narration under it.
Uses out/script.json, out/img/i*.png, out/audio/a*.mp3 made by run.py. On success out/final.mp4 is replaced
(the ffmpeg version is kept as out/final_ffmpeg.mp4); on any failure the ffmpeg version stays final.mp4."""
import json, os, shutil, subprocess, sys
from pathlib import Path

OUT, RM, FPS = Path("out"), Path("remotion"), 30


def dur(p):
    return float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                                          "-of", "default=nw=1:nk=1", str(p)]).strip())


def main():
    scenes = json.loads((OUT / "script.json").read_text(encoding="utf-8"))["scenes"]
    (RM / "public/img").mkdir(parents=True, exist_ok=True)
    DEBT = {5: 41000, 6: 41000, 7: 41000, 8: 38500, 9: 35000, 10: 29000, 11: 20000, 12: 0}   # illustrative story numbers
    own = bool(os.environ.get("OWN_SCRIPT"))
    data, lens, prev_debt = [], [], None
    for i, sc in enumerate(scenes):
        frames = round((dur(OUT / f"audio/a{i:03d}.mp3") + 0.35) * FPS)
        lens.append(frames)
        shutil.copy(OUT / f"img/i{i:03d}.png", RM / f"public/img/i{i:03d}.png")
        changed = i > 0 and sc.get("panel") != scenes[i - 1].get("panel")
        pn = int(sc.get("panel", 1))
        extra = {}
        if own:
            extra = {"key": sc.get("key", ""), "step": pn, "stepTotal": 45}
            if pn in DEBT:
                extra["debtFrom"] = prev_debt if prev_debt is not None else DEBT[pn]
                extra["debtTo"] = DEBT[pn]
                prev_debt = DEBT[pn]
        data.append({**extra, "img": f"img/i{i:03d}.png", "frames": frames, "text": sc["narration"],
                     "panel": (9 if int(sc.get("panel", 1)) >= 10 else 1) if os.environ.get("OWN_SCRIPT") else int(sc.get("panel", 1)), "move": (i * 5 + 1) % 6, "overlap": 14 if changed else 5})
    props = OUT / "props.json"
    import hashlib
    sid = os.environ.get("STYLE_ID", "")
    style = int(sid) if sid.isdigit() else int(hashlib.sha1(json.dumps(scenes[0]).encode()).hexdigest(), 16) % 6
    print("montage style:", style)
    props.write_text(json.dumps({"scenes": data, "style": style}, ensure_ascii=False), encoding="utf-8")
    total = sum(lens) / FPS
    print(f"remotion: {len(data)} scenes, {total:.1f}s, {sum(lens)} frames")

    # narration track, each scene padded to exactly its frame length
    ins, flt = [], []
    for i, fr in enumerate(lens):
        ins += ["-i", str(OUT / f"audio/a{i:03d}.mp3")]
        flt.append(f"[{i}:a]aresample=44100,apad,atrim=0:{fr / FPS:.4f},asetpts=N/SR/TB[a{i}]")
    cat = "".join(f"[a{i}]" for i in range(len(lens))) + f"concat=n={len(lens)}:v=0:a=1[a]"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", *ins, "-filter_complex", ";".join(flt + [cat]),
                    "-map", "[a]", "-c:a", "aac", "-b:a", "160k", str(OUT / "narration.m4a")], check=True)

    raw = OUT / "remotion_raw.mp4"
    env = dict(os.environ, REMOTION_DISABLE_TELEMETRY="1")
    subprocess.run(["npx", "remotion", "render", "src/index.ts", "StickFilm", str(Path("..") / raw),
                    f"--props={Path('..') / props}", "--concurrency=2", "--image-format=jpeg",
                    "--jpeg-quality=88", "--crf=21", "--codec=h264", "--log=info"], cwd=RM, env=env, check=True)

    final = OUT / "final_remotion.mp4"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(raw), "-i", str(OUT / "narration.m4a"),
                    "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "copy", "-movflags", "+faststart",
                    str(final)], check=True)
    d = dur(final)
    if abs(d - total) > 1.0:
        raise RuntimeError(f"bad duration {d:.1f}s, expected {total:.1f}s")
    if (OUT / "final.mp4").exists():
        shutil.copy(OUT / "final.mp4", OUT / "final_ffmpeg.mp4")
    shutil.move(str(final), str(OUT / "final.mp4"))
    raw.unlink(missing_ok=True)
    shutil.rmtree(RM / "public/img", ignore_errors=True)
    print(f"DONE remotion -> {OUT / 'final.mp4'} ({d:.1f}s)")


if __name__ == "__main__":
    try:
        main()
    except Exception as e:  # ffmpeg version stays final.mp4
        print("REMOTION FAILED, ffmpeg version kept:", repr(e))
        sys.exit(1)
