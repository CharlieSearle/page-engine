"""Mouth shapes (Rhubarb Lip Sync) and word timings (faster-whisper) for a voice line.

Results are cached next to the wav:
  line_00.wav -> line_00.mouth.json  (Rhubarb cues: [{"start","end","value"}], values A-H and X)
              -> line_00.words.json  (word timings: [{"w","start","end"}])
"""
import os, re, json, subprocess, zipfile, urllib.request, stat

CACHE = os.path.expanduser("~/.cache/page-engine")
RH_URL = "https://github.com/DanielSWolf/rhubarb-lip-sync/releases/download/v1.13.0/Rhubarb-Lip-Sync-1.13.0-Linux.zip"
RH_DIR = os.path.join(CACHE, "Rhubarb-Lip-Sync-1.13.0-Linux")
RH_BIN = os.path.join(RH_DIR, "rhubarb")
TAG = re.compile(r"\[[a-z ]+\]")


def ensure_rhubarb():
    if os.path.exists(RH_BIN):
        return RH_BIN
    os.makedirs(CACHE, exist_ok=True)
    z = os.path.join(CACHE, "rhubarb.zip")
    print("downloading Rhubarb Lip Sync")
    urllib.request.urlretrieve(RH_URL, z)
    with zipfile.ZipFile(z) as f:
        f.extractall(CACHE)
    os.chmod(RH_BIN, os.stat(RH_BIN).st_mode | stat.S_IEXEC)
    os.remove(z)
    return RH_BIN


def mouth_cues(wav, text=None):
    out = wav[:-4] + ".mouth.json"
    if os.path.exists(out):
        return json.load(open(out))
    cmd = [ensure_rhubarb(), "-f", "json", "--extendedShapes", "GHX", "-q"]
    if text:
        tf = wav[:-4] + ".dialog.txt"
        open(tf, "w").write(TAG.sub(" ", text).strip())
        cmd += ["-d", tf]
    r = subprocess.run(cmd + [wav], capture_output=True, text=True, check=True)
    cues = json.loads(r.stdout)["mouthCues"]
    json.dump(cues, open(out, "w"))
    return cues


_wm = None


def word_times(wav):
    out = wav[:-4] + ".words.json"
    if os.path.exists(out):
        return json.load(open(out))
    global _wm
    import soundfile as sf, librosa
    from faster_whisper import WhisperModel
    _wm = _wm or WhisperModel("small.en", device="cpu", compute_type="int8")
    a, sr = sf.read(wav, dtype="float32")
    a = a.mean(1) if a.ndim > 1 else a
    segs, _ = _wm.transcribe(librosa.resample(a, orig_sr=sr, target_sr=16000), beam_size=1, word_timestamps=True)
    words = [dict(w=w.word.strip(), start=round(w.start, 3), end=round(w.end, 3)) for s in segs for w in s.words]
    json.dump(words, open(out, "w"))
    return words


def shape_at(cues, t):
    for c in cues:
        if c["start"] <= t < c["end"]:
            return c["value"]
    return "X"
