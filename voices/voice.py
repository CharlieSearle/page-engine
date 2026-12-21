"""Free, open-source voices for the page (runs on CPU).

Kokoro makes three British reference clips (narrator, Dave, Priya);
Chatterbox Turbo speaks each line in that voice, with optional emotion tags
like [happy] [sarcastic] [sigh] [laugh] [surprised] [whispering] at the start.
Every line is checked with faster-whisper and regenerated if it comes out wrong.

CLI:
  python voices/voice.py setup                 # install-time check: models, refs, patches
  python voices/voice.py lines.json out_dir    # lines.json = [{"who": "dave", "say": "..."}, ...]
"""
import os, sys, re, json, glob, difflib, subprocess, urllib.request

CACHE = os.path.expanduser("~/.cache/page-engine")
KOKORO_URL = "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/"
REFS = {
    "narrator": ("bm_george", "Right, so here is what actually happened this week. Markets had a bit of a wobble, a few big tech names bounced back, and honestly, most people missed the interesting part. Let me explain it properly."),
    "dave": ("bm_lewis", "Honestly mate, I've been reading about this all week and I reckon I've finally cracked it. This is the one. Trust me, I know what I'm doing this time."),
    "priya": ("bf_emma", "Right, okay, so here's the thing nobody tells you. It sounds clever, but when you actually look at the numbers, it's a lot less exciting than people make out."),
}
TAG = re.compile(r"\[[a-z ]+\]")


def ensure_kokoro():
    os.makedirs(CACHE, exist_ok=True)
    for f in ("kokoro-v1.0.onnx", "voices-v1.0.bin"):
        p = os.path.join(CACHE, f)
        if not os.path.exists(p):
            print("downloading", f)
            urllib.request.urlretrieve(KOKORO_URL + f, p)


def patch_chatterbox():
    """Fix a float64/float32 bug in chatterbox 0.1.x (safe to run repeatedly)."""
    import chatterbox
    root = os.path.dirname(chatterbox.__file__)
    for name in ("tts_turbo.py", "tts.py"):
        p = os.path.join(root, name)
        s = open(p).read()
        old = "ref_16k_wav = librosa.resample(s3gen_ref_wav, orig_sr=S3GEN_SR, target_sr=S3_SR)\n"
        new = ('ref_16k_wav = librosa.resample(s3gen_ref_wav, orig_sr=S3GEN_SR, target_sr=S3_SR).astype("float32"); '
               's3gen_ref_wav = s3gen_ref_wav.astype("float32")\n')
        if old in s:
            open(p, "w").write(s.replace(old, new))
    p = os.path.join(root, "models", "s3tokenizer", "s3tokenizer.py")
    s = open(p).read()
    old = "mel_spec = self._mel_filters.to(self.device) @ magnitudes"
    if old in s:
        open(p, "w").write(s.replace(old, "mel_spec = self._mel_filters.to(self.device).float() @ magnitudes.float()"))


def ensure_refs():
    ensure_kokoro()
    import soundfile as sf
    from kokoro_onnx import Kokoro
    k = None
    for who, (voice, text) in REFS.items():
        p = os.path.join(CACHE, f"ref_{who}.wav")
        if os.path.exists(p):
            continue
        k = k or Kokoro(os.path.join(CACHE, "kokoro-v1.0.onnx"), os.path.join(CACHE, "voices-v1.0.bin"))
        samples, sr = k.create(text, voice=voice, speed=1.0, lang="en-gb")
        sf.write(p, samples, sr)


_model = None
_whisper = None


def _tts():
    global _model
    if _model is None:
        import torch
        torch.set_num_threads(2)
        patch_chatterbox()
        from chatterbox.tts_turbo import ChatterboxTurboTTS
        _model = ChatterboxTurboTTS.from_pretrained(device="cpu")
    return _model


def say(text, out, who="narrator"):
    import torchaudio
    ensure_refs()
    m = _tts()
    wav = m.generate(text, audio_prompt_path=os.path.join(CACHE, f"ref_{who}.wav"))
    torchaudio.save(out, wav, m.sr)
    return wav.shape[-1] / m.sr


def transcribe(path):
    global _whisper
    import soundfile as sf, librosa
    from faster_whisper import WhisperModel
    _whisper = _whisper or WhisperModel("small.en", device="cpu", compute_type="int8")
    a, sr = sf.read(path, dtype="float32")
    a = a.mean(1) if a.ndim > 1 else a
    segs, _ = _whisper.transcribe(librosa.resample(a, orig_sr=sr, target_sr=16000), beam_size=1)
    return " ".join(s.text.strip() for s in segs)


NUM = {"zero": "0", "one": "1", "two": "2", "three": "3", "four": "4", "five": "5", "six": "6", "seven": "7",
       "eight": "8", "nine": "9", "ten": "10", "twelve": "12"}


def _norm(s):
    s = TAG.sub(" ", s.lower()).replace("&", " and ").replace("%", " percent").replace("£", " pound ")
    words = re.findall(r"[a-z0-9']+", s)
    return [NUM.get(w, w) for w in words]


def score(expected, heard):
    return difflib.SequenceMatcher(None, _norm(expected), _norm(heard)).ratio()


def generate_checked(text, out, who="narrator", tries=3, threshold=0.8):
    """Returns (ok, transcript, score). Keeps the best attempt in `out`."""
    best = (-1, "")
    for i in range(tries):
        tmp = out + f".try{i}.wav"
        say(text, tmp, who)
        heard = transcribe(tmp)
        sc = score(text, heard)
        if sc > best[0]:
            best = (sc, heard)
            os.replace(tmp, out)
        else:
            os.remove(tmp)
        if sc >= threshold:
            break
    return best[0] >= threshold, best[1], round(best[0], 2)


if __name__ == "__main__":
    if sys.argv[1] == "setup":
        ensure_refs()
        _tts()
        print("voices ready:", sorted(glob.glob(os.path.join(CACHE, "ref_*.wav"))))
    else:
        lines = json.load(open(sys.argv[1]))
        outdir = sys.argv[2]
        os.makedirs(outdir, exist_ok=True)
        report = []
        for i, ln in enumerate(lines):
            p = os.path.join(outdir, f"line_{i:02d}.wav")
            if os.path.exists(p):
                heard = transcribe(p); ok = score(ln["say"], heard) >= 0.8; sc = score(ln["say"], heard)
            else:
                ok, heard, sc = generate_checked(ln["say"], p, ln.get("who", "narrator"))
            report.append(dict(i=i, who=ln.get("who"), ok=ok, score=round(sc, 2), heard=heard))
            print(i, ln.get("who"), "OK " if ok else "BAD", round(sc, 2), "|", heard)
        json.dump(report, open(os.path.join(outdir, "report.json"), "w"), indent=1)
