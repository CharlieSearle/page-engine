"""Dave and Priya episode renderer.

Usage:
  python episodes/episode.py episodes/example_santa_rally.json out.mp4
  python episodes/episode.py episode.json stills_dir --stills 3 12 25
Voices are generated (and Whisper-checked) automatically into <episode>_vo/ if missing.
"""
import sys, os, math, random, subprocess, re, json
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "voices"))
import lipsync
import numpy as np, soundfile as sf
import cairocffi as cairo
from PIL import Image, ImageDraw, ImageFont

W, H, FPS = 1080, 1920, 30
FD = "/usr/share/fonts/opentype/inter/"
F_BLACK = FD + "InterDisplay-Black.otf"
F_XB = FD + "InterDisplay-ExtraBold.otf"
F_SEMI = FD + "Inter-SemiBold.otf"
F_MED = FD + "Inter-Medium.otf"
F_ANTON = "/usr/share/fonts/truetype/google-fonts/ofl/anton/Anton-Regular.ttf"
ACC = (212, 255, 58)  # replaced from episode JSON "accent"
_fc = {}


def F(p, s):
    k = (p, int(s))
    if k not in _fc:
        _fc[k] = ImageFont.truetype(p, int(s))
    return _fc[k]


def clamp(x, a=0.0, b=1.0):
    return max(a, min(b, x))


def eo(x):
    x = clamp(x); return 1 - (1 - x) ** 3


def eb(x):
    x = clamp(x); c1, c3 = 1.70158, 2.70158
    return 1 + c3 * (x - 1) ** 3 + c1 * (x - 1) ** 2


def rgb(cr, c, a=1.0):
    cr.set_source_rgba(c[0] / 255, c[1] / 255, c[2] / 255, a)


def rrect(cr, x0, y0, x1, y1, r):
    r = min(r, (x1 - x0) / 2, (y1 - y0) / 2)
    cr.new_sub_path()
    cr.arc(x1 - r, y0 + r, r, -math.pi / 2, 0)
    cr.arc(x1 - r, y1 - r, r, 0, math.pi / 2)
    cr.arc(x0 + r, y1 - r, r, math.pi / 2, math.pi)
    cr.arc(x0 + r, y0 + r, r, math.pi, 3 * math.pi / 2)
    cr.close_path()


def ellipse(cr, x, y, rx, ry):
    cr.save(); cr.translate(x, y); cr.scale(rx, ry); cr.arc(0, 0, 1, 0, 2 * math.pi); cr.restore()


# ---------------- background (static) ----------------
def make_bg():
    s = cairo.ImageSurface(cairo.FORMAT_RGB24, W, H)
    cr = cairo.Context(s)
    g = cairo.LinearGradient(0, 0, 0, H)
    g.add_color_stop_rgb(0, 0.20, 0.10, 0.08)
    g.add_color_stop_rgb(0.6, 0.14, 0.07, 0.05)
    g.add_color_stop_rgb(1, 0.08, 0.04, 0.03)
    cr.set_source(g); cr.paint()
    # wood panelling lower wall
    rgb(cr, (58, 30, 20)); cr.rectangle(0, 1000, W, H); cr.fill()
    for x in range(0, W, 120):
        rgb(cr, (40, 20, 13)); cr.rectangle(x, 1000, 6, H); cr.fill()
    rgb(cr, (90, 52, 30)); cr.rectangle(0, 990, W, 18); cr.fill()
    # back bar shelves + bottles
    rnd = random.Random(7)
    cols = [(70, 120, 60), (150, 90, 30), (180, 140, 60), (90, 130, 150), (120, 40, 40), (200, 200, 190)]
    for sy in (520, 760):
        x = 70
        while x < 1000:
            bw = rnd.randint(46, 64); bh = rnd.randint(120, 175)
            c = rnd.choice(cols)
            rgb(cr, c, 0.85); rrect(cr, x, sy - bh, x + bw, sy, 10); cr.fill()
            rgb(cr, c, 0.85); cr.rectangle(x + bw / 2 - 9, sy - bh - 40, 18, 44); cr.fill()
            rgb(cr, (255, 240, 210), 0.18); cr.rectangle(x + 8, sy - bh + 12, 7, bh - 30); cr.fill()
            rgb(cr, (240, 230, 200), 0.8); rrect(cr, x + 8, sy - bh * 0.6, x + bw - 8, sy - bh * 0.3, 4); cr.fill()
            x += bw + rnd.randint(14, 30)
        rgb(cr, (95, 55, 32)); cr.rectangle(40, sy, W - 80, 22); cr.fill()
        rgb(cr, (60, 32, 20)); cr.rectangle(40, sy + 22, W - 80, 8); cr.fill()
    # pendant lamps with glow
    for lx in (230, 850):
        glow = cairo.RadialGradient(lx, 330, 10, lx, 330, 520)
        glow.add_color_stop_rgba(0, 1, 0.78, 0.45, 0.42)
        glow.add_color_stop_rgba(1, 1, 0.6, 0.3, 0)
        cr.set_source(glow); cr.paint()
        rgb(cr, (20, 12, 10)); cr.set_line_width(4); cr.move_to(lx, 0); cr.line_to(lx, 250); cr.stroke()
        rgb(cr, (30, 60, 45)); cr.move_to(lx - 40, 250); cr.line_to(lx + 40, 250); cr.line_to(lx + 85, 320)
        cr.line_to(lx - 85, 320); cr.close_path(); cr.fill()
        rgb(cr, (255, 225, 160)); ellipse(cr, lx, 322, 60, 12); cr.fill()
    return s


# ---------------- characters ----------------
DAVE = dict(x=300, skin=(238, 196, 165), shirt=(214, 160, 40), hair=(92, 58, 34), style="short", facing=1)
PRIYA = dict(x=780, skin=(170, 112, 82), shirt=(36, 136, 148), hair=(26, 20, 22), style="long", facing=-1)
HEAD_Y = 800


LIP, DARK, TEETH, TONGUE = (110, 45, 40), (88, 28, 32), (250, 248, 240), (205, 95, 95)


def _mouth_hole(cr, mx, my, rx, ry, teeth=True, tongue=True, tongue_up=False):
    rgb(cr, DARK); ellipse(cr, mx, my, rx, ry); cr.fill()
    cr.save(); ellipse(cr, mx, my, rx, ry); cr.clip()
    if teeth:
        rgb(cr, TEETH); cr.rectangle(mx - rx, my - ry, 2 * rx, max(4, ry * 0.45)); cr.fill()
    if tongue:
        rgb(cr, TONGUE)
        if tongue_up:
            ellipse(cr, mx, my - ry * 0.15, rx * 0.55, ry * 0.45)
        else:
            ellipse(cr, mx, my + ry * 0.75, rx * 0.65, ry * 0.5)
        cr.fill()
    cr.restore()
    rgb(cr, LIP); cr.set_line_width(3); ellipse(cr, mx, my, rx, ry); cr.stroke()


def draw_mouth(cr, mx, my, m):
    """m: Rhubarb shape letter (A-H, X) or a 0-1 loudness float (fallback)."""
    if not isinstance(m, str):
        m = "X" if m < 0.12 else ("B" if m < 0.35 else ("C" if m < 0.7 else "D"))
    cr.set_line_cap(cairo.LINE_CAP_ROUND)
    if m == "X":  # resting smile
        rgb(cr, LIP); cr.set_line_width(6)
        cr.move_to(mx - 22, my - 2); cr.curve_to(mx - 8, my + 10, mx + 8, my + 10, mx + 22, my - 2); cr.stroke()
    elif m == "A":  # closed lips: P, B, M
        rgb(cr, LIP); cr.set_line_width(8)
        cr.move_to(mx - 18, my + 2); cr.curve_to(mx - 6, my + 5, mx + 6, my + 5, mx + 18, my + 2); cr.stroke()
    elif m == "B":  # slightly open, teeth: most consonants
        _mouth_hole(cr, mx, my + 2, 21, 8, teeth=True, tongue=False)
    elif m == "C":  # open: EH, AE
        _mouth_hole(cr, mx, my + 4, 23, 14)
    elif m == "D":  # wide open: AA
        _mouth_hole(cr, mx, my + 7, 26, 22)
    elif m == "E":  # slightly rounded: AO, ER
        _mouth_hole(cr, mx, my + 5, 16, 15, teeth=False)
    elif m == "F":  # puckered: OO, W
        _mouth_hole(cr, mx + 2, my + 4, 10, 11, teeth=False, tongue=False)
        rgb(cr, LIP); cr.set_line_width(6); ellipse(cr, mx + 2, my + 4, 12, 13); cr.stroke()
    elif m == "G":  # F, V: top teeth on lower lip
        _mouth_hole(cr, mx, my + 3, 20, 10, teeth=False, tongue=False)
        rgb(cr, TEETH); cr.rectangle(mx - 14, my - 6, 28, 10); cr.fill()
    elif m == "H":  # L: tongue raised
        _mouth_hole(cr, mx, my + 5, 22, 16, teeth=True, tongue=True, tongue_up=True)
    else:
        draw_mouth(cr, mx, my, "X")


def draw_char(cr, c, t, mouth, blink, brow, arm, nod):
    x, f = c["x"], c["facing"]
    y = HEAD_Y + math.sin(t * 2.1 + x) * 4 + nod
    # long hair behind
    if c["style"] == "long":
        rgb(cr, c["hair"]); rrect(cr, x - 118, y - 105, x + 118, y + 190, 80); cr.fill()
    # body
    rgb(cr, c["shirt"]); rrect(cr, x - 150, y + 120, x + 150, y + 520, 80); cr.fill()
    if c["style"] == "short":  # hoodie zip
        rgb(cr, tuple(int(v * 0.85) for v in c["shirt"])); cr.rectangle(x - 3, y + 140, 6, 360); cr.fill()
    # back arm (resting towards table)
    rgb(cr, tuple(int(v * 0.9) for v in c["shirt"])); cr.set_line_width(48); cr.set_line_cap(cairo.LINE_CAP_ROUND)
    cr.move_to(x - f * 120, y + 190); cr.line_to(x - f * 150, y + 400); cr.stroke()
    # neck + head
    rgb(cr, tuple(int(v * 0.92) for v in c["skin"])); cr.rectangle(x - 30, y + 70, 60, 70); cr.fill()
    rgb(cr, c["skin"]); ellipse(cr, x - 96, y + 5, 16, 24); cr.fill(); ellipse(cr, x + 96, y + 5, 16, 24); cr.fill()
    ellipse(cr, x, y, 96, 108); cr.fill()
    # hair on top
    rgb(cr, c["hair"])
    if c["style"] == "short":
        cr.save(); cr.rectangle(x - 120, y - 140, 240, 95); cr.clip()
        ellipse(cr, x, y - 30, 102, 90); cr.fill(); cr.restore()
        for dx, h in ((-60, 30), (-20, 42), (25, 36), (65, 26)):
            cr.move_to(x + dx - 26, y - 92); cr.line_to(x + dx + 6, y - 92 - h); cr.line_to(x + dx + 26, y - 88); cr.close_path(); cr.fill()
    else:
        cr.save(); cr.rectangle(x - 120, y - 140, 240, 100); cr.clip()
        ellipse(cr, x, y - 28, 104, 92); cr.fill(); cr.restore()
        cr.move_to(x - 100, y - 50); cr.curve_to(x - 40, y - 120, x + 40, y - 110, x + 70, y - 40)
        cr.curve_to(x + 20, y - 70, x - 40, y - 60, x - 100, y - 50); cr.fill()
    # eyes
    for side in (-1, 1):
        ex, ey = x + side * 36 + f * 8, y - 2
        if blink:
            rgb(cr, (40, 25, 20)); cr.set_line_width(5); cr.move_to(ex - 16, ey); cr.line_to(ex + 16, ey); cr.stroke()
        else:
            rgb(cr, (252, 250, 245)); ellipse(cr, ex, ey, 19, 23); cr.fill()
            rgb(cr, (35, 25, 20)); ellipse(cr, ex + f * 6, ey + 2, 10, 12); cr.fill()
            rgb(cr, (255, 255, 255)); ellipse(cr, ex + f * 6 + 3, ey - 3, 3, 3); cr.fill()
        # brows
        rgb(cr, tuple(int(v * 0.8) for v in c["hair"])); cr.set_line_width(9); cr.set_line_cap(cairo.LINE_CAP_ROUND)
        by = ey - 36 - brow * 14
        cr.move_to(ex - 18, by + (3 if side == -1 else -3) * (1 - brow)); cr.line_to(ex + 18, by - (3 if side == -1 else -3) * (1 - brow)); cr.stroke()
    # nose
    rgb(cr, tuple(int(v * 0.85) for v in c["skin"])); cr.set_line_width(5)
    cr.move_to(x + f * 10, y + 10); cr.curve_to(x + f * 22, y + 28, x + f * 14, y + 34, x + f * 2, y + 33); cr.stroke()
    # mouth
    draw_mouth(cr, x + f * 8, y + 60, mouth)
    # gesturing front arm + hand
    hx = x + f * (175 + arm * 25)
    hy = y + 380 - arm * 200 + math.sin(t * 7) * 18 * arm
    rgb(cr, c["shirt"]); cr.set_line_width(48)
    cr.move_to(x + f * 125, y + 180); cr.line_to(hx, hy); cr.stroke()
    rgb(cr, c["skin"]); ellipse(cr, hx, hy - 6, 28, 30); cr.fill()


def draw_table(cr, t, chips_left):
    rgb(cr, (70, 38, 22)); cr.rectangle(0, 1235, W, H); cr.fill()
    rgb(cr, (120, 70, 40)); rrect(cr, -20, 1195, W + 20, 1250, 10); cr.fill()
    rgb(cr, (150, 95, 55)); cr.rectangle(0, 1195, W, 8); cr.fill()
    # pints
    for px in (DAVE["x"] + 130, PRIYA["x"] - 130):
        rgb(cr, (200, 120, 30), 0.92); cr.move_to(px - 38, 1060); cr.line_to(px + 38, 1060); cr.line_to(px + 32, 1200)
        cr.line_to(px - 32, 1200); cr.close_path(); cr.fill()
        rgb(cr, (250, 240, 220)); rrect(cr, px - 40, 1045, px + 40, 1075, 12); cr.fill()
        rgb(cr, (255, 230, 170), 0.35); cr.rectangle(px - 26, 1085, 8, 100); cr.fill()
    # chips basket
    rnd = random.Random(3)
    for i in range(chips_left):
        cx = 540 + rnd.randint(-55, 55); ang = rnd.uniform(-0.5, 0.5)
        cr.save(); cr.translate(cx, 1150); cr.rotate(ang)
        rgb(cr, (240, 200, 90)); rrect(cr, -8, -55, 8, 10, 4); cr.fill(); cr.restore()
    rgb(cr, (200, 40, 40)); cr.move_to(450, 1140); cr.line_to(630, 1140); cr.line_to(610, 1200); cr.line_to(470, 1200)
    cr.close_path(); cr.fill()
    rgb(cr, (240, 235, 225))
    for i in range(4):
        cr.rectangle(462 + i * 44, 1140, 18, 60); cr.fill()



# ================= episode from JSON =================
def hexrgb(h):
    h = h.lstrip("#"); return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


EP = None
events, TITLE, END, GAP, TOTAL = [], 2.2, 3.6, 0.28, 0


def env(path):
    a, sr = sf.read(path, dtype="float32")
    a = a.mean(1) if a.ndim > 1 else a
    hop = sr // FPS
    n = len(a) // hop + 1
    r = np.array([np.sqrt(np.mean(a[i * hop:(i + 1) * hop] ** 2) + 1e-9) if len(a[i * hop:(i + 1) * hop]) else 0.0
                  for i in range(n)])
    r = r / (np.percentile(r, 92) + 1e-6)
    r = np.nan_to_num(np.clip((r - 0.12) / 0.88, 0, 1))
    return a, sr, np.convolve(r, [0.25, 0.5, 0.25], mode="same")


def load(ep_path, vo_dir):
    global EP, ACC, events, TOTAL
    EP = json.load(open(ep_path))
    if EP.get("accent"):
        ACC = hexrgb(EP["accent"])
    events, t = [], TITLE
    for i, ln in enumerate(EP["lines"]):
        a, sr, e = env(os.path.join(vo_dir, f"line_{i:02d}.wav"))
        d = len(a) / sr
        wav = os.path.join(vo_dir, f"line_{i:02d}.wav")
        try:
            cues = lipsync.mouth_cues(wav, ln["say"])
        except Exception as ex:
            print("rhubarb failed, using loudness mouths:", ex); cues = None
        try:
            words = lipsync.word_times(wav)
        except Exception as ex:
            print("word timings failed, using static caption:", ex); words = None
        events.append(dict(i=i, who=ln["who"], cap=ln["caption"], pop=ln.get("popup"), start=t, dur=d + GAP,
                           audio=a, sr=sr, env=e, cues=cues, words=words))
        t += d + GAP
    TOTAL = t + END


def current(t):
    for ev in events:
        if ev["start"] <= t < ev["start"] + ev["dur"]:
            return ev
    return None


def camera_for(ev):
    if ev is None or ev["pop"] or ev["i"] == 0:
        return None
    return DAVE if ev["who"] == "dave" else PRIYA


def rich(d, x, y, text, font, lh, maxw, color=(255, 255, 255), align="center"):
    words, hl = [], False
    for ch in re.split(r"(\*)", text):
        if ch == "*":
            hl = not hl; continue
        for w in ch.split(" "):
            if w: words.append((w, hl))
    lines, cur = [], []
    for w in words:
        tr = " ".join(a for a, _ in cur + [w])
        if cur and d.textlength(tr, font=font) > maxw:
            lines.append(cur); cur = [w]
        else:
            cur.append(w)
    if cur: lines.append(cur)
    for ln in lines:
        s = " ".join(a for a, _ in ln)
        cx = x + (maxw - d.textlength(s, font=font)) / 2 if align == "center" else x
        for w, h in ln:
            d.text((cx, y), w, font=font, fill=ACC if h else color)
            cx += d.textlength(w + " ", font=font)
        y += lh
    return y, len(lines)


def popup(img, d, pp, p):
    """pp types:
    {"type":"tiles","label":"THE S&P 500","count":4,"icon":"up"|"down","caption":"..."}
    {"type":"bars","label":"...","bars":[{"label":"Last week","value":"nearly 12%","frac":1.0,"color":"#FF5C5C"}]}
    {"type":"calendar","label":"...","days":[["DEC","24"],...],"caption":"..."}
    {"type":"number","label":"...","number":140,"prefix":"","suffix":"+","caption":"..."}
    """
    if p <= 0: return
    s = eb(min(1, p / 0.35))
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    od = ImageDraw.Draw(ov)
    cx, cy, w, h = 540, 450, 920 * s, 420 * s
    od.rounded_rectangle([cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2], int(36 * s), fill=(13, 14, 18, 235),
                         outline=ACC + (255,), width=4)
    img.paste(ov, (0, 0), ov)
    if s < 0.95: return
    q = p - 0.35
    grey = (160, 165, 175)
    if pp.get("label"):
        d.text((540, 285), pp["label"], font=F(F_SEMI, 32), fill=grey, anchor="mt")
    kind = pp["type"]
    if kind == "tiles":
        n = int(pp.get("count", 4)); up = pp.get("icon", "up") == "up"
        sz0 = min(150, 760 / n - 20)
        for k in range(n):
            pk = eb(clamp((q - k * 0.18) / 0.3)); sz = sz0 * pk
            x = 540 + (k - (n - 1) / 2) * (sz0 + 25); y = 440
            if sz > 3:
                col = ACC if up else (255, 92, 92)
                d.rounded_rectangle([x - sz / 2, y - sz / 2, x + sz / 2, y + sz / 2], int(24 * pk), fill=col)
                a = sz * 0.28 * (1 if up else -1)
                d.polygon([(x, y - a), (x - abs(a), y + a * 0.3), (x + abs(a), y + a * 0.3)], fill=(13, 14, 18))
                d.rectangle([x - abs(a) * 0.35, min(y + a * 0.2, y + a), x + abs(a) * 0.35, max(y + a * 0.2, y + a)],
                            fill=(13, 14, 18))
    elif kind == "bars":
        bars = pp["bars"]
        for k, b in enumerate(bars[:3]):
            col = hexrgb(b["color"]) if b.get("color") else ACC
            y = 345 + k * 130
            a = clamp((q - k * 0.6) / 0.2)
            if a <= 0: continue
            d.text((150, y), b["label"], font=F(F_SEMI, 42), fill=(255, 255, 255))
            d.text((930, y), b["value"], font=F(F_SEMI, 42), fill=col, anchor="ra")
            d.rounded_rectangle([150, y + 62, 930, y + 108], 23, fill=(40, 42, 50))
            fw = 780 * clamp(b.get("frac", 1.0)) * eo(clamp((q - k * 0.6) / 0.7))
            if fw > 10: d.rounded_rectangle([150, y + 62, 150 + fw, y + 108], 23, fill=col)
    elif kind == "calendar":
        days = pp["days"][:8]
        tw, g = min(108, (840 - (len(days) - 1) * 12) / len(days)), 12
        x0 = 540 - (len(days) * tw + (len(days) - 1) * g) / 2
        for k, (m, dd) in enumerate(days):
            pk = eb(clamp((q - k * 0.12) / 0.3))
            if pk <= 0: continue
            x = x0 + k * (tw + g); y = 360 + (1 - pk) * 30
            d.rounded_rectangle([x, y, x + tw, y + 140], 16, fill=(30, 32, 40), outline=ACC, width=3)
            d.text((x + tw / 2, y + 22), m, font=F(F_SEMI, 24), fill=grey, anchor="mt")
            d.text((x + tw / 2, y + 58), dd, font=F(F_BLACK, 56), fill=(255, 255, 255), anchor="mt")
    elif kind == "number":
        v = int(round(pp["number"] * eo(clamp(q / 1.0))))
        d.text((540, 430), f'{pp.get("prefix", "")}{v:,}{pp.get("suffix", "")}', font=F(F_ANTON, 190), fill=ACC,
               anchor="mm")
    if pp.get("caption"):
        d.text((540, 560), pp["caption"], font=F(F_XB, 40), fill=(255, 255, 255), anchor="mt")


def chunks(words, maxw=5):
    out, cur = [], []
    for w in words:
        cur.append(w)
        if len(cur) >= maxw or w["w"][-1:] in ".?!,":
            out.append(cur); cur = []
    if cur: out.append(cur)
    return out


def caption(img, d, ev, t):
    """Word-by-word captions: shows the current chunk of spoken words, the word being said in the accent colour.
    Falls back to the static caption text if there are no word timings."""
    p = clamp((t - ev["start"]) / 0.15)
    name = ev["who"].upper()
    col = DAVE["shirt"] if ev["who"] == "dave" else (90, 200, 210)
    lt = t - ev["start"] - 0.1
    if not ev.get("words"):
        ov = Image.new("RGBA", (W, H), (0, 0, 0, 0)); od = ImageDraw.Draw(ov)
        font = F(F_XB, 50)
        _, nl = rich(d, 0, -9999, ev["cap"], font, 62, 880)
        y0 = 1490 - (70 + nl * 62 + 30)
        od.rounded_rectangle([70, y0, 1010, 1490], 30, fill=(10, 10, 12, int(215 * p)))
        img.paste(ov, (0, 0), ov)
        d.text((110, y0 + 24), name, font=F(F_SEMI, 30), fill=col)
        rich(d, 100, y0 + 66, ev["cap"], font, 62, 880)
        return
    ch = chunks(ev["words"])
    cur = ch[0]
    for c in ch:
        if lt >= c[0]["start"] - 0.05:
            cur = c
    font = F(F_BLACK, 66)
    # wrap into lines
    lines, line = [], []
    for w in cur:
        tr = " ".join(x["w"] for x in line + [w])
        if line and d.textlength(tr, font=font) > 860:
            lines.append(line); line = [w]
        else:
            line.append(w)
    if line: lines.append(line)
    h = 64 + len(lines) * 80 + 26
    y0 = 1490 - h
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0)); od = ImageDraw.Draw(ov)
    od.rounded_rectangle([70, y0, 1010, 1490], 30, fill=(10, 10, 12, int(215 * p)))
    img.paste(ov, (0, 0), ov)
    d.text((110, y0 + 22), name, font=F(F_SEMI, 30), fill=col)
    y = y0 + 62
    for ln in lines:
        s_ = " ".join(x["w"] for x in ln)
        x = 540 - d.textlength(s_, font=font) / 2
        for w in ln:
            if w["start"] - 0.03 <= lt < max(w["end"], w["start"] + 0.12):
                c_ = ACC
            elif lt >= w["end"]:
                c_ = (255, 255, 255)
            else:
                c_ = (150, 152, 160)
            d.text((x, y), w["w"], font=font, fill=c_)
            x += d.textlength(w["w"] + " ", font=font)
        y += 80

BG = None
blinks = {}


def is_blink(who, t):
    return any(0 <= t - b < 0.12 for b in blinks[who])


def frame(t):
    surf = cairo.ImageSurface(cairo.FORMAT_RGB24, W, H)
    cr = cairo.Context(surf)
    ev = current(t)
    cam = camera_for(ev)
    cr.save()
    if cam:
        prog = (t - ev["start"]) / ev["dur"]
        s = 1.42 + 0.04 * prog
        half = 540 / s
        fx = min(max(cam["x"], half), W - half)
        fy = HEAD_Y + 120
        cr.translate(540, 900); cr.scale(s, s); cr.translate(-fx, -fy)
    else:
        prog = ((t - ev["start"]) / ev["dur"]) if ev else 0
        s = 1.0 + 0.02 * prog
        cr.translate(540, 960); cr.scale(s, s); cr.translate(-540, -960)
    cr.set_source_surface(BG, 0, 0); cr.paint()
    for c, who in ((DAVE, "dave"), (PRIYA, "priya")):
        speaking = ev is not None and ev["who"] == who
        mouth, arm, brow, nod = 0.0, 0.0, 0.3, 0.0
        if speaking:
            if ev.get("cues"):
                mouth = lipsync.shape_at(ev["cues"], t - ev["start"] - 0.1)
            else:
                k = int((t - ev["start"] - 0.1) * FPS)
                mouth = float(ev["env"][k]) if 0 <= k < len(ev["env"]) else 0.0
            arm = 0.85 if who == "dave" else 0.55
            brow = 0.9 if who == "dave" else 0.45
        elif ev is not None:
            nod = math.sin((t - ev["start"]) * 5) * 4
            brow = 0.6 if who == "dave" else 0.2
        draw_char(cr, c, t, mouth, is_blink(who, t), brow, arm, nod)
    chips = max(2, 14 - int(max(0, t - TITLE) / max(1, TOTAL - TITLE) * 12))
    draw_table(cr, t, chips)
    cr.restore()
    surf.flush()
    img = Image.frombuffer("RGBA", (W, H), bytes(surf.get_data()), "raw", "BGRA", surf.get_stride(), 1).convert("RGB")
    d = ImageDraw.Draw(img)
    if t < TITLE:
        a = clamp(t / 0.3) * clamp((TITLE - t) / 0.3)
        ov = Image.new("RGBA", (W, H), (0, 0, 0, int(160 * a)))
        img.paste(ov, (0, 0), ov)
        t1, t2 = (EP.get("title") or ["Down the pub.", ""])[:2] + [""] * (2 - len(EP.get("title", [])))
        d.text((540, 820), t1, font=F(F_BLACK, 96), fill=tuple(int(255 * a) for _ in range(3)), anchor="mm")
        d.text((540, 930), t2, font=F(F_BLACK, 96), fill=tuple(int(v * a) for v in ACC), anchor="mm")
    if ev:
        if ev["pop"]:
            popup(img, d, ev["pop"], t - ev["start"])
        caption(img, d, ev, t)
    if t >= TOTAL - END:
        a = clamp((t - (TOTAL - END)) / 0.4)
        ov = Image.new("RGBA", (W, H), (8, 8, 10, int(230 * a)))
        img.paste(ov, (0, 0), ov)
        end = EP.get("end", {})
        big = (end.get("big") or ["Dave or Priya:", "who's right?"]) + [""]
        col = tuple(int(255 * a) for _ in range(3))
        d.text((540, 760), big[0], font=F(F_BLACK, 96), fill=col, anchor="mm")
        d.text((540, 875), big[1], font=F(F_BLACK, 96), fill=tuple(int(v * a) for v in ACC), anchor="mm")
        d.text((540, 1010), end.get("sub", "Comment below"), font=F(F_XB, 56), fill=col, anchor="mm")
        if end.get("disclaimer"):
            d.text((540, 1300), end["disclaimer"], font=F(F_MED, 34), fill=tuple(int(160 * a) for _ in range(3)),
                   anchor="mm")
    return img


def render(out):
    tmp_v = out + ".silent.tmp.mp4"
    p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
                          "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "veryfast",
                          "-crf", "18", "-pix_fmt", "yuv420p", tmp_v], stdin=subprocess.PIPE)
    for k in range(int(TOTAL * FPS)):
        p.stdin.write(frame(k / FPS).tobytes())
    p.stdin.close(); p.wait()
    sr = events[0]["sr"]
    total = np.zeros(int((TOTAL + 0.5) * sr), dtype=np.float32)
    for ev in events:
        s0 = int((ev["start"] + 0.1) * sr)
        total[s0:s0 + len(ev["audio"])] += ev["audio"]
    wav = out + ".dialogue.wav"
    sf.write(wav, total, sr)
    tmp = out[:-4] + ".tmp.mp4"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", tmp_v, "-i", wav,
                    "-f", "lavfi", "-t", f"{TOTAL:.2f}", "-i", "anoisesrc=color=brown:amplitude=0.6",
                    "-filter_complex",
                    "[2:a]lowpass=f=500,highpass=f=80,volume=0.05,aresample=48000[amb];"
                    "[1:a]aresample=48000,highpass=f=80,acompressor=threshold=-18dB:ratio=3[dlg];"
                    "[dlg][amb]amix=inputs=2:duration=first:normalize=0,loudnorm=I=-14:TP=-1.5[a]",
                    "-map", "0:v", "-map", "[a]", "-c:v", "copy", "-c:a", "aac", "-b:a", "160k",
                    "-shortest", "-movflags", "+faststart", tmp], check=True)
    os.replace(tmp, out)
    for f in (tmp_v, wav):
        os.remove(f)
    print("done", out, round(TOTAL, 1), "s")


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser(description="Render a Dave and Priya episode")
    ap.add_argument("episode", help="episode JSON")
    ap.add_argument("out", help="output .mp4 (or a folder for --stills)")
    ap.add_argument("--vo", default=None, help="folder of line_XX.wav (default: <episode>_vo)")
    ap.add_argument("--stills", nargs="*", type=float, help="save stills at these times instead of rendering")
    a = ap.parse_args()
    vo = a.vo or os.path.splitext(a.episode)[0] + "_vo"
    ep = json.load(open(a.episode))
    missing = [i for i in range(len(ep["lines"])) if not os.path.exists(os.path.join(vo, f"line_{i:02d}.wav"))]
    if missing:
        sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "voices"))
        import voice
        os.makedirs(vo, exist_ok=True)
        for i in missing:
            ln = ep["lines"][i]
            ok, heard, sc = voice.generate_checked(ln["say"], os.path.join(vo, f"line_{i:02d}.wav"), ln["who"])
            print(i, ln["who"], "OK " if ok else "BAD", sc, "|", heard)
    load(a.episode, vo)
    BG = make_bg()
    rb = random.Random(11)
    blinks = {k: sorted(rb.uniform(0, TOTAL) for _ in range(int(TOTAL / 3.2))) for k in ("dave", "priya")}
    if a.stills is not None:
        os.makedirs(a.out, exist_ok=True)
        for tt in a.stills:
            frame(tt).save(os.path.join(a.out, f"still_{tt:05.1f}.png"))
        print("TOTAL", round(TOTAL, 1), [(round(e["start"], 1), e["who"], bool(e["pop"])) for e in events])
    else:
        render(a.out)
