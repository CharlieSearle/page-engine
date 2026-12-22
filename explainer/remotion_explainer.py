"""Vertical (1080x1920) explainer videos with Remotion. Main explainer engine; falls back to Manim if anything fails.

Usage:
  python explainer/remotion_explainer.py spec.json "out.mp4"
  python explainer/remotion_explainer.py spec.json stills --stills 1 6 12     # quick frame check
  options: --engine manim   (skip Remotion)     --no-fallback   (show the error instead of using Manim)

Reads the same spec.json and <spec>_vo/ voice files as manim_explainer.py. Optional extras are listed in the README.
"""
import argparse, difflib, hashlib, json, os, re, shutil, subprocess, sys, tempfile, wave
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
PROJ = os.path.join(HERE, "remotion")
sys.path.insert(0, os.path.join(HERE, "..", "voices"))
sys.path.insert(0, HERE)

BASE = dict(bg="#0D0E12", fg="#F4F4F0", accent="#D4FF3A", muted="#969CA8")
# The page's weekly looks. scene_colours gives each scene its own background (Thursday's colour blocks).
DAYS = dict(
    mon=dict(),
    tue=dict(bg="#F3EFE6", fg="#161412", accent="#E63B2E", muted="#6B645A", font="Gelasio"),
    wed=dict(bg="#E9EBEF", fg="#15171C", accent="#2D6BFF", muted="#626976"),
    thu=dict(bg="#2D4BFF", fg="#FFFFFF", accent="#FFE14D", muted="#FFFFFF", font="Archivo Black", number_font="Anton", scene_colours=[
        dict(bg="#2D4BFF", fg="#FFFFFF", accent="#FFE14D"), dict(bg="#FF7A1A", fg="#0D0E12", accent="#FFFFFF"),
        dict(bg="#FF3D8B", fg="#0D0E12", accent="#FFFFFF"), dict(bg="#0F7B5F", fg="#FFFFFF", accent="#FFE14D")]),
    fri=dict(bg="#000000", fg="#D9FFE6", accent="#39FF88", muted="#5FA87A", font="DejaVu Sans Mono", body_font="DejaVu Sans Mono", number_font="DejaVu Sans Mono"),
    sat=dict(bg="#3B3029", fg="#FFF8E7", accent="#FFD43B", muted="#CDBFAE"),
    sun=dict(bg="#FBF7EE", fg="#14213D", accent="#E0A100", muted="#5C6680"))
TAG = re.compile(r"\[[a-z ]+\]")
NEEDS = dict(hook=["text"], number=["number"], text=["title"], bars=["bars"], compare=["left", "right"],
             steps=["items"], question=["text"])


def check(spec):
    """Catch script mistakes early. These raise, because Manim couldn't make the video either."""
    if not spec.get("scenes"):
        raise SystemExit("spec has no scenes")
    for i, sc in enumerate(spec["scenes"]):
        if sc.get("type") not in NEEDS:
            raise SystemExit(f"scene {i}: unknown type {sc.get('type')!r}")
        missing = [k for k in ["say"] + NEEDS[sc["type"]] if sc.get(k) in (None, "", [])]
        if missing:
            raise SystemExit(f"scene {i} ({sc['type']}): missing {', '.join(missing)}")


def theme_of(spec):
    th = dict(BASE)
    if spec.get("day"):
        th.update(DAYS[spec["day"][:3].lower()])
    th.update(spec.get("theme", {}))
    return th


# ---------- captions: script spelling + Whisper timing ----------
UNITS = {w: i for i, w in enumerate("zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen "
                                    "fifteen sixteen seventeen eighteen nineteen".split())}
TENS = {w: (i + 2) * 10 for i, w in enumerate("twenty thirty forty fifty sixty seventy eighty ninety".split())}


def _value(ws):
    """['a','hundred','and','forty'] -> '140'; None if the words aren't one clean number."""
    if "point" in ws:
        k = ws.index("point")
        whole, frac = (_value(ws[:k]) if k else "0"), ws[k + 1:]
        return f"{whole}.{''.join(str(UNITS[w]) for w in frac)}" if whole and frac and all(UNITS.get(w, 99) < 10 for w in frac) else None
    if len(ws) >= 2 and (ws[0] in TENS or 13 <= UNITS.get(ws[0], 0)) and (ws[1] in TENS or UNITS.get(ws[1], 0) >= 10):
        rest = _value(ws[1:])  # years: twenty twenty-six, nineteen ninety
        return f"{TENS.get(ws[0], UNITS.get(ws[0]))}{rest}" if rest and len(rest) == 2 else None
    total = cur = 0
    prev = None
    for w in ws:
        if w == "and":
            if prev not in ("hundred", "thousand"): return None
        elif w == "a": cur = 1
        elif w in UNITS:
            if prev in UNITS: return None
            cur += UNITS[w]
        elif w in TENS:
            if prev in UNITS or prev in TENS: return None
            cur += TENS[w]
        elif w == "hundred": cur = max(1, cur) * 100
        elif w == "thousand": total += max(1, cur) * 1000; cur = 0
        prev = w
    return None if prev in ("and", "a") else f"{total + cur:,}"


def display_words(words):
    """Turn spoken numbers into figures for captions: 'zero point seven percent' -> '0.7%'. Timings are merged."""
    clean = lambda w: re.sub(r"[^a-z]", "", w.lower())
    isnum = lambda w: w in UNITS or w in TENS or w in ("hundred", "thousand")
    ends = lambda w: re.search(r"[.,?!:;]$", w)
    out, i = [], 0
    while i < len(words):
        w, j, best = clean(words[i]["w"]), i, None
        if isnum(w) or (w == "a" and i + 1 < len(words) and clean(words[i + 1]["w"]) in ("hundred", "thousand")):
            while j < len(words) and j - i < 10 and (isnum(clean(words[j]["w"])) or clean(words[j]["w"]) in ("and", "point") or j == i):
                j += 1
                v = _value([clean(x["w"]) for x in words[i:j]])
                if v: best = (j, v)
                if ends(words[j - 1]["w"]): break
        if best:
            j, v = best
            nxt = clean(words[j]["w"]) if j < len(words) and not ends(words[j - 1]["w"]) else ""
            if j - i == 1 and UNITS.get(w, 99) < 10 and nxt not in ("percent", "pounds", "dollars", "million", "billion", "trillion"):
                out.append(words[i]); i += 1; continue      # leave "one new AI" as words
            pre = suf = ""
            if nxt in ("million", "billion", "trillion"):
                suf = " " + nxt; j += 1
                nxt = clean(words[j]["w"]) if j < len(words) and not ends(words[j - 1]["w"]) else ""
            if nxt == "percent": suf += "%"; j += 1
            elif nxt in ("pounds", "dollars"): pre = "£" if nxt == "pounds" else "$"; j += 1
            tail = ends(words[j - 1]["w"])
            out.append(dict(w=pre + v + suf + (tail.group(0) if tail else ""), s=words[i]["s"], e=words[j - 1]["e"]))
            i = j; continue
        if words[i]["w"] == "S" and i + 2 < len(words) and clean(words[i + 1]["w"]) == "and" and clean(words[i + 2]["w"]) == "p":
            out.append(dict(w="S&P" + words[i + 2]["w"][1:], s=words[i]["s"], e=words[i + 2]["e"])); i += 3; continue
        out.append(words[i]); i += 1
    return out


def timed_words(say, wav, dur):
    """Script words with timings from Whisper; words it heard differently are spaced between their neighbours."""
    want = [w for w in re.sub(r"[-–—]", " ", TAG.sub(" ", say)).split() if re.search(r"\w", w)]
    n = lambda s: re.sub(r"[^a-z0-9]", "", s.lower())
    try:
        import lipsync
        heard = lipsync.word_times(wav)
    except Exception as e:
        print("  word timing failed, spacing captions evenly:", e); heard = []
    t = [None] * len(want)
    for b in difflib.SequenceMatcher(None, [n(w) for w in want], [n(h["w"]) for h in heard], autojunk=False).get_matching_blocks():
        for k in range(b.size): t[b.a + k] = (heard[b.b + k]["start"], heard[b.b + k]["end"])
    i = 0
    while i < len(t):
        if t[i]: i += 1; continue
        j = i
        while j < len(t) and t[j] is None: j += 1
        a, z = (t[i - 1][1] if i else 0.0), (t[j][0] if j < len(t) else dur)
        step = max(0.04, (z - a) / (j - i))
        for k in range(i, j): t[k] = (a + (k - i) * step, a + (k - i + 1) * step)
        i = j
    return display_words([dict(w=w, s=round(float(a), 3), e=round(float(b), 3)) for w, (a, b) in zip(want, t)])


# ---------- sound effects (made here, so there's nothing to license) ----------
def make_sfx(folder):
    os.makedirs(folder, exist_ok=True)
    sr, r = 44100, np.random.default_rng(1)
    t = lambda d: np.arange(int(sr * d)) / sr

    def save(name, a):
        with wave.open(os.path.join(folder, name + ".wav"), "wb") as f:
            f.setnchannels(1); f.setsampwidth(2); f.setframerate(sr)
            f.writeframes((a / np.abs(a).max() * 0.8 * 32767).astype("<i2").tobytes())
    x = t(.35); save("thud", np.sin(2 * np.pi * (55 * x + 60 * (1 - np.exp(-x * 25)) / 25)) * np.exp(-x * 13) + .15 * r.normal(size=x.size) * np.exp(-x * 90))
    x = t(.09); save("tick", np.sin(2 * np.pi * 900 * x) * np.exp(-x * 70))
    x = t(1.1); save("ding", (np.sin(2 * np.pi * 1175 * x) + .5 * np.sin(2 * np.pi * 1760 * x)) * np.exp(-x * 5))
    x = t(.6); save("rise", np.sin(2 * np.pi * (220 * x + 500 * x * x)) * np.sin(np.pi * x / .6) ** 2)
    x = t(2.3); save("scan", np.sin(2 * np.pi * (180 * x + 60 * x * x)) * np.sin(np.pi * x / 2.3) * (.6 + .4 * np.sin(2 * np.pi * 11 * x)))
    x = t(.4); noise = np.convolve(r.normal(size=x.size), np.ones(24) / 24, "same"); save("whoosh", noise * np.sin(np.pi * x / .4) ** 2)
    a = np.zeros(int(sr * 2.4))
    for _ in range(80):
        i = int(r.uniform(0, 2.2) * sr); x = t(.05); a[i:i + x.size] += r.uniform(.3, 1) * np.sin(2 * np.pi * r.uniform(180, 520) * x) * np.exp(-x * 90)
    save("rattle", a)


# ---------- voices + render ----------
def voices(spec, spec_path):
    vo = os.path.splitext(spec_path)[0] + "_vo"
    os.makedirs(vo, exist_ok=True)
    out = []
    for i, sc in enumerate(spec["scenes"]):
        p = os.path.join(vo, f"scene_{i:02d}.wav")
        if not os.path.exists(p):
            import voice
            ok, heard, score = voice.generate_checked(sc["say"], p, "narrator")
            print(i, "OK " if ok else "BAD", score, "|", heard)
        out.append(p)
    return out


def ensure_node_modules():
    if not os.path.isdir(os.path.join(PROJ, "node_modules", "remotion")):
        subprocess.run(["npm", "ci", "--no-audit", "--no-fund"], cwd=PROJ, check=True, timeout=600)


def verify(path, expect):
    """A finished file must be the right size and length, have sound, and not be mostly black or frozen."""
    p = json.loads(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "stream=codec_type,width,height:format=duration",
                                   "-of", "json", path], capture_output=True, text=True, check=True).stdout)
    v = [s for s in p["streams"] if s["codec_type"] == "video"]
    if not v or (v[0]["width"], v[0]["height"]) != (1080, 1920): raise RuntimeError("wrong video size")
    if not any(s["codec_type"] == "audio" for s in p["streams"]): raise RuntimeError("no sound")
    if abs(float(p["format"]["duration"]) - expect) > 0.5: raise RuntimeError("wrong length")
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-vf", "fps=1,scale=54:96,format=gray", "-f", "rawvideo", "-"],
                         capture_output=True, check=True).stdout
    fr = np.frombuffer(raw, np.uint8).reshape(-1, 96 * 54).astype(float)
    if (fr.std(1) < 4).mean() > 0.2: raise RuntimeError("too many blank frames")
    if len(fr) > 4 and np.abs(np.diff(fr, axis=0)).max() < 2: raise RuntimeError("picture is frozen")


def prepare(spec, spec_path):
    """Voices and word timings (both cached). Runs as its own process so the big voice models leave memory before rendering."""
    for sc, w in zip(spec["scenes"], voices(spec, spec_path)):
        import soundfile as sf
        timed_words(sc["say"], w, sf.info(w).duration)


def render(spec, spec_path, out, stills=None):
    subprocess.run([sys.executable, os.path.abspath(__file__), spec_path, "-", "--prepare"], check=True)
    wavs = voices(spec, spec_path)
    ensure_node_modules()
    tmp = tempfile.mkdtemp(prefix="explainer_")
    try:
        import soundfile as sf
        pub = os.path.join(tmp, "public"); os.makedirs(pub)
        make_sfx(os.path.join(pub, "sfx"))
        scenes = []
        for i, (sc, w) in enumerate(zip(spec["scenes"], wavs)):
            dur = sf.info(w).duration
            shutil.copy(w, os.path.join(pub, f"scene_{i:02d}.wav"))
            scenes.append({**sc, "dur": dur, "audio": f"scene_{i:02d}.wav", "words": timed_words(sc["say"], w, dur)})
        seed = spec.get("seed")
        if seed is None:
            seed = int(hashlib.sha256("".join(s["say"] for s in scenes).encode()).hexdigest()[:6], 16)
        job = dict(props=dict(theme=theme_of(spec), seed=int(seed), scenes=scenes), publicDir=pub,
                   out=os.path.join(tmp, "raw.mp4"))
        if stills: job.update(stills=stills, stillsDir=os.path.abspath(out))
        jp = os.path.join(tmp, "job.json"); json.dump(job, open(jp, "w"))
        r = subprocess.run(["node", "render.mjs", jp], cwd=PROJ, capture_output=True, text=True, timeout=1500)
        if r.returncode: raise RuntimeError("Remotion render failed:\n" + (r.stderr or r.stdout)[-1500:])
        secs = json.loads(r.stdout.strip().splitlines()[-1])["seconds"]
        if stills:
            print("stills in", out, "| video is", round(secs, 1), "s"); return
        done = os.path.join(tmp, "final.mp4")
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", job["out"], "-vf", "scale=in_range=pc:out_range=tv,format=yuv420p",
                        "-color_range", "tv", "-af", "highpass=f=60,acompressor=threshold=-18dB:ratio=3,loudnorm=I=-14:TP=-1.5",
                        "-c:v", "libx264", "-preset", "veryfast", "-crf", "17", "-c:a", "aac", "-ar", "48000", "-b:a", "160k",
                        "-movflags", "+faststart", done], check=True)
        verify(done, secs)
        shutil.move(done, out)
        print("done (Remotion)", out, round(secs, 1), "s")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("spec"); ap.add_argument("out")
    ap.add_argument("--stills", nargs="+", type=float)
    ap.add_argument("--engine", choices=["remotion", "manim"], default="remotion")
    ap.add_argument("--no-fallback", action="store_true")
    ap.add_argument("--prepare", action="store_true", help="only make voices and word timings")
    a = ap.parse_args()
    spec = json.load(open(a.spec)); check(spec)
    if a.prepare:
        return prepare(spec, a.spec)
    if a.engine == "remotion":
        try:
            return render(spec, a.spec, a.out, a.stills)
        except Exception as e:
            if a.no_fallback or a.stills: raise
            print("REMOTION FAILED, using Manim instead. Reason:", e, flush=True)
    import manim_explainer
    manim_explainer.main(a.spec, a.out, {**spec, "theme": theme_of(spec)})
    print("done (Manim)", a.out)


if __name__ == "__main__":
    main()
