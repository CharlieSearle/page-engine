"""Vertical (1080x1920) animated explainer videos with Manim + narrator voice.

Usage:
  python explainer/manim_explainer.py spec.json "out.mp4"

spec.json:
{
  "theme": {"bg": "#0D0E12", "fg": "#F4F4F0", "accent": "#D4FF3A", "muted": "#969CA8",
            "font": "Inter Display", "body_font": "Inter", "number_font": "Anton"},
  "scenes": [
    {"type": "hook",     "say": "...", "text": "Five researchers. *100+ security holes.*"},
    {"type": "number",   "say": "...", "label": "IN GOOGLE'S OWN TESTS", "number": 140, "prefix": "", "suffix": "", "caption": "unknown flaws in Chromium"},
    {"type": "bars",     "say": "...", "title": "Distance from record", "bars": [{"label": "Last week", "value": "nearly 12%", "frac": 1.0, "color": "#FF5C5C"}, {"label": "Now", "value": "within 6%", "frac": 0.5}]},
    {"type": "compare",  "say": "...", "left": {"label": "2016", "value": "£1,000"}, "right": {"label": "2026", "value": "£9,400"}, "caption": "..."},
    {"type": "steps",    "say": "...", "title": "...", "items": ["one", "two", "three"]},
    {"type": "text",     "say": "...", "title": "The catch? *You can't use it.*", "body": "..."},
    {"type": "question", "say": "...", "text": "Lock it away, or *give everyone the key?*", "cta": "Comment LOCK or OPEN", "disclaimer": null}
  ]
}
Text in *asterisks* is coloured with the accent. Voices are made with voices/voice.py (narrator) and Whisper-checked.
"""
import os, sys, json, re, subprocess, tempfile
import numpy as np, soundfile as sf

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "voices"))


def parse_accent(s):
    """'a *b c* d' -> ('a b c d', ['b c'])"""
    parts = re.split(r"\*", s)
    acc = [p for i, p in enumerate(parts) if i % 2 == 1 and p.strip()]
    return "".join(parts), acc


def build_and_render(spec, durs, out_mp4):
    from manim import (Scene, Text, VGroup, RoundedRectangle, Rectangle, Line, Dot, ValueTracker, DecimalNumber,
                       FadeIn, FadeOut, Write, GrowFromEdge, LaggedStart, AnimationGroup, Create, ReplacementTransform,
                       UP, DOWN, LEFT, RIGHT, ORIGIN, config, tempconfig, smooth, rate_functions, always_redraw)
    th = dict(bg="#0D0E12", fg="#F4F4F0", accent="#D4FF3A", muted="#969CA8", font="Inter Display",
              body_font="Inter", number_font="Anton")
    th.update(spec.get("theme", {}))
    FG, ACC, MUT = th["fg"], th["accent"], th["muted"]
    W_UNITS = 9.0
    TOP, BOT = 8 - 1.9, -8 + 3.6  # TikTok safe area in scene units
    MID = (TOP + BOT) / 2

    from manim import MarkupText
    from xml.sax.saxutils import escape
    WEIGHTS = {"HEAVY": "HEAVY", "BOLD": "BOLD", "SEMIBOLD": "SEMIBOLD", "MEDIUM": "MEDIUM", "NORMAL": "NORMAL"}

    def txt(s, size=60, weight="HEAVY", font=None, width=7.8, color=None):
        """Wrapped text; words inside *asterisks* get the accent colour, even across line breaks."""
        font = font or th["font"]
        toks, hl = [], False
        for i, part in enumerate(re.split(r"\*", s)):
            for w in part.split(" "):
                if w:
                    toks.append((w, i % 2 == 1))
        measure = lambda line: Text(" ".join(w for w, _ in line), font=font, weight=weight, font_size=size).width
        lines, cur = [], []
        for tk in toks:
            if cur and measure(cur + [tk]) > width:
                lines.append(cur); cur = [tk]
            else:
                cur.append(tk)
        if cur: lines.append(cur)
        markup = "\n".join(" ".join(f'<span foreground="{ACC}">{escape(w)}</span>' if a else escape(w)
                                      for w, a in ln) for ln in lines)
        t = MarkupText(markup, font=font, weight=WEIGHTS.get(weight, "BOLD"), font_size=size, color=color or FG,
                       line_spacing=0.9)
        if t.width > width:
            t.scale_to_fit_width(width)
        return t

    class Explainer(Scene):
        def construct(self):
            self.camera.background_color = th["bg"]
            for sc, dur in zip(spec["scenes"], durs):
                used = getattr(self, "scene_" + sc["type"])(sc, dur)
                self.wait(max(0.05, dur - used - 0.35))
                self.play(*[FadeOut(m, shift=UP * 0.3) for m in self.mobjects], run_time=0.35)

        def scene_hook(self, sc, dur):
            t = txt(sc["text"], 78).move_to([0, MID + 0.4, 0])
            self.play(LaggedStart(*[FadeIn(l, shift=UP * 0.4, scale=1.15) for l in t], lag_ratio=0.06), run_time=1.2)
            return 1.2

        def scene_text(self, sc, dur):
            g = VGroup(txt(sc["title"], 70))
            if sc.get("body"):
                g.add(txt(sc["body"], 40, weight="MEDIUM", font=th["body_font"], color="#D6D8DE"))
            g.arrange(DOWN, buff=0.5, aligned_edge=LEFT).move_to([0, MID + 0.3, 0])
            self.play(FadeIn(g[0], shift=UP * 0.5), run_time=0.6)
            if len(g) > 1:
                self.play(FadeIn(g[1], shift=UP * 0.3), run_time=0.5)
            return 1.1 if len(g) > 1 else 0.6

        def scene_number(self, sc, dur):
            label = Text(sc.get("label", ""), font=th["body_font"], weight="SEMIBOLD", font_size=30, color=MUT)
            tr = ValueTracker(0)
            pre, suf = sc.get("prefix", ""), sc.get("suffix", "")
            target = float(sc["number"])
            dec = 1 if target != int(target) else 0

            NUM_Y = MID + 1.1

            def make():
                v = tr.get_value()
                s_ = f"{pre}{v:,.{dec}f}{suf}"
                m = Text(s_, font=th["number_font"], font_size=260, color=ACC)
                if m.width > 7.8: m.scale_to_fit_width(7.8)
                return m.move_to([0, NUM_Y, 0])
            final = Text(f"{pre}{target:,.{dec}f}{suf}", font=th["number_font"], font_size=260)
            nh = final.height
            num = always_redraw(make)
            cap = txt(sc.get("caption", ""), 56)
            label.move_to([0, NUM_Y + nh / 2 + 0.45, 0])
            cap.next_to([0, NUM_Y - nh / 2, 0], DOWN, buff=0.55)
            self.add(num)
            self.play(FadeIn(label), tr.animate(rate_func=rate_functions.ease_out_cubic).set_value(target),
                      run_time=1.6)
            self.play(FadeIn(cap, shift=UP * 0.3), run_time=0.5)
            num.clear_updaters()
            return 2.1

        def scene_bars(self, sc, dur):
            title = txt(sc.get("title", ""), 56).move_to([0, MID + 2.4, 0])
            self.play(FadeIn(title, shift=UP * 0.3), run_time=0.5)
            used, y = 0.5, MID + 1.0
            for b in sc["bars"][:4]:
                col = b.get("color", ACC)
                lab = Text(b["label"], font=th["body_font"], weight="SEMIBOLD", font_size=36, color=FG)
                val = Text(b["value"], font=th["body_font"], weight="BOLD", font_size=36, color=col)
                lab.move_to([-3.9, y, 0], aligned_edge=LEFT); val.move_to([3.9, y, 0], aligned_edge=RIGHT)
                track = RoundedRectangle(corner_radius=0.22, width=7.8, height=0.44, fill_color="#2A2C34",
                                         fill_opacity=1, stroke_width=0).move_to([0, y - 0.6, 0])
                fw = max(0.45, 7.8 * float(b.get("frac", 1)))
                bar = RoundedRectangle(corner_radius=0.22, width=fw, height=0.44, fill_color=col, fill_opacity=1,
                                       stroke_width=0).move_to([-3.9 + fw / 2, y - 0.6, 0])
                self.play(FadeIn(lab), FadeIn(val), FadeIn(track), run_time=0.3)
                self.play(GrowFromEdge(bar, LEFT), run_time=0.7, rate_func=rate_functions.ease_out_cubic)
                used += 1.0; y -= 1.6
            return used

        def scene_compare(self, sc, dur):
            cards = VGroup()
            for side, colr in ((sc["left"], MUT), (sc["right"], ACC)):
                box = RoundedRectangle(corner_radius=0.3, width=3.7, height=3.2, fill_color="#1E2028",
                                       fill_opacity=1, stroke_color=colr, stroke_width=4)
                lab = Text(side["label"], font=th["body_font"], weight="SEMIBOLD", font_size=34, color=MUT)
                val = Text(side["value"], font=th["number_font"], font_size=110, color=colr)
                if val.width > 3.3: val.scale_to_fit_width(3.3)
                VGroup(lab, val).arrange(DOWN, buff=0.35).move_to(box)
                cards.add(VGroup(box, lab, val))
            cards.arrange(RIGHT, buff=0.4).move_to([0, MID + 1.0, 0])
            cap = txt(sc.get("caption", ""), 50).move_to([0, MID - 1.6, 0])
            self.play(FadeIn(cards[0], shift=RIGHT * 0.4), run_time=0.5)
            self.play(FadeIn(cards[1], shift=LEFT * 0.4, scale=1.1), run_time=0.6)
            if sc.get("caption"):
                self.play(FadeIn(cap, shift=UP * 0.3), run_time=0.5)
            return 1.6

        def scene_steps(self, sc, dur):
            title = txt(sc.get("title", ""), 60).move_to([0, MID + 2.5, 0])
            items = VGroup()
            for i, it in enumerate(sc["items"][:5], 1):
                n = Text(str(i), font=th["number_font"], font_size=70, color=ACC)
                t = txt(it, 44, weight="BOLD", width=6.6)
                items.add(VGroup(n, t).arrange(RIGHT, buff=0.4, aligned_edge=UP))
            items.arrange(DOWN, buff=0.45, aligned_edge=LEFT).next_to(title, DOWN, buff=0.7)
            items.align_to(title, LEFT) if title.width > 1 else None
            self.play(FadeIn(title, shift=UP * 0.3), run_time=0.5)
            for it in items:
                self.play(FadeIn(it, shift=RIGHT * 0.5), run_time=0.4)
            return 0.5 + 0.4 * len(items)

        def scene_question(self, sc, dur):
            q = txt(sc["text"], 80).move_to([0, MID + 1.0, 0])
            cta = Text(sc.get("cta", ""), font=th["font"], weight="BOLD", font_size=46, color=FG)
            cta.next_to(q, DOWN, buff=0.8)
            self.play(LaggedStart(*[FadeIn(l, shift=UP * 0.4) for l in q], lag_ratio=0.05), run_time=1.0)
            self.play(FadeIn(cta, scale=1.2), run_time=0.5)
            if sc.get("disclaimer"):
                dis = Text(sc["disclaimer"], font=th["body_font"], font_size=26, color=MUT).next_to(cta, DOWN, buff=1.0)
                self.add(dis)
            return 1.5

    tmpdir = tempfile.mkdtemp()
    with tempconfig({"pixel_width": 1080, "pixel_height": 1920, "frame_width": W_UNITS, "frame_height": 16.0,
                     "frame_rate": 30, "media_dir": tmpdir, "output_file": "explainer", "quality": "high_quality",
                     "disable_caching": True, "verbosity": "WARNING", "progress_bar": "none"}):
        config.pixel_width, config.pixel_height = 1080, 1920
        config.frame_width, config.frame_height = W_UNITS, 16.0
        scene = Explainer()
        scene.render()
        return str(scene.renderer.file_writer.movie_file_path)


def main(spec_path, out, spec=None):
    import voice
    spec = spec or json.load(open(spec_path))
    vo = os.path.splitext(spec_path)[0] + "_vo"
    os.makedirs(vo, exist_ok=True)
    durs, wavs = [], []
    for i, sc in enumerate(spec["scenes"]):
        p = os.path.join(vo, f"scene_{i:02d}.wav")
        if not os.path.exists(p):
            ok, heard, score = voice.generate_checked(sc["say"], p, "narrator")
            print(i, "OK " if ok else "BAD", score, "|", heard)
        a, sr = sf.read(p, dtype="float32")
        a = a.mean(1) if a.ndim > 1 else a
        wavs.append((a, sr))
        durs.append(len(a) / sr + 0.75)  # 0.2s lead-in + 0.55s tail
    silent = build_and_render(spec, durs, out)
    sr = wavs[0][1]
    total = np.zeros(int((sum(durs) + 1) * sr), dtype=np.float32)
    t = 0.0
    for (a, _), d in zip(wavs, durs):
        s0 = int((t + 0.2) * sr); total[s0:s0 + len(a)] += a; t += d
    wav = out + ".voice.wav"
    sf.write(wav, total, sr)
    tmp = out[:-4] + ".tmp.mp4"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", silent, "-i", wav, "-filter_complex",
                    "[1:a]aresample=48000,highpass=f=80,acompressor=threshold=-18dB:ratio=3,loudnorm=I=-14:TP=-1.5[a]",
                    "-map", "0:v", "-map", "[a]", "-c:v", "libx264", "-preset", "veryfast", "-crf", "18",
                    "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "160k", "-shortest", "-movflags", "+faststart", tmp],
                   check=True)
    os.replace(tmp, out); os.remove(wav)
    print("done", out, round(sum(durs), 1), "s")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
