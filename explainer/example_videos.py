import sys
from engine import *

MW = W - 2 * M


def counter(c, t, start, dur, target, y, suffix="", size=330):
    p = ease_out(clamp((t - start) / dur))
    val = int(round(target * p))
    s = f"{val}{suffix}"
    sc = 1 + 0.08 * (1 - ease_out(prog(t, start + dur, 0.3))) if p >= 1 else 1
    c.text((M - 6, y), s, F(ANTON, size * sc), ACC, a=prog(t, start, 0.2))


# ---------- VIDEO 1: Gemini Titanium ----------
def a1(c):
    t = c.t
    p = ease_back(prog(t, 0.0, 0.5))
    size = 330 * (1.35 - 0.35 * p)
    c.text((M - 6, 640), "48 HRS", F(ANTON, size), ACC, a=prog(t, 0, 0.25))
    c.rich(M, 1040, "5 researchers. One new AI.", F(BLACK, 88), 100, MW, 0.6)


def a2(c):
    t = c.t
    counter(c, t, 0.1, 1.3, 100, 560, "+")
    c.rich(M, 960, "security holes *nobody knew existed.*", F(BLACK, 88), 100, MW, 0.9)


def a3(c):
    t = c.t
    c.rich(M, 640, "It's Google's new AI:", F(XBOLD, 66), 80, MW, 0.0)
    p = ease_back(prog(t, 0.5, 0.5))
    c.text((M, 760 + (1 - p) * 60), "Gemini", F(BLACK, 150), ACC, a=prog(t, 0.5, 0.3))
    c.text((M, 920 + (1 - p) * 60), "Titanium", F(BLACK, 150), ACC, a=prog(t, 0.6, 0.3))
    c.rich(M, 1160, "Built to find weak spots in software *before hackers do.*", F(MED, 48), 64, MW, 1.2, step=0.04)


def a4(c):
    t = c.t
    c.text((M, 500), "IN GOOGLE'S OWN TESTS", F(SEMI, 36), GREY, a=prog(t, 0, 0.3))
    counter(c, t, 0.2, 1.2, 140, 560)
    c.rich(M, 960, "unknown flaws in Chromium.", F(BLACK, 80), 92, MW, 1.0)
    c.rich(M, 1170, "The code Chrome is built on.", F(MED, 48), 64, MW, 1.6, step=0.04)


def lock(c, cx, cy, s, open_p, a):
    col = mix(ACC, a * c.fade)
    d = c.d
    # shackle (lifts when opening)
    lift = open_p * 70 * s
    d.arc([cx - 95 * s, cy - 230 * s - lift, cx + 95 * s, cy - 40 * s - lift], 180, 360, fill=col, width=int(34 * s))
    d.line([cx - 95 * s, cy - 135 * s - lift, cx - 95 * s, cy - 40 * s], fill=col, width=int(34 * s))
    if open_p < 0.5:
        d.line([cx + 95 * s, cy - 135 * s - lift, cx + 95 * s, cy - 40 * s], fill=col, width=int(34 * s))
    d.rounded_rectangle([cx - 150 * s, cy - 50 * s, cx + 150 * s, cy + 170 * s], int(36 * s), fill=col)
    d.ellipse([cx - 22 * s, cy + 30 * s, cx + 22 * s, cy + 74 * s], fill=mix(BG, 1))


def a5(c):
    t = c.t
    p = ease_back(prog(t, 0.0, 0.5))
    lock(c, W / 2, 560, 0.6 + 0.4 * p, 0, prog(t, 0, 0.3))
    c.rich(M, 860, "The catch? *You can't use it.*", F(BLACK, 92), 104, MW, 0.5, align="center")
    c.rich(M, 1110, "Google is keeping it for vetted security teams and governments only.", F(MED, 48), 64, MW, 1.3, step=0.04, align="center")


def a6(c):
    t = c.t
    # lock wiggles open and shut
    o = (math.sin(t * 4) + 1) / 2 if t > 0.4 else 0
    lock(c, W / 2, 560, 0.85, o, prog(t, 0, 0.3))
    c.rich(M, 860, "Lock it away, or *give everyone the key?*", F(BLACK, 92), 104, MW, 0.3, align="center")
    c.rich(M, 1170, "Comment LOCK or OPEN", F(XBOLD, 60), 72, MW, 1.4, align="center")


V1 = [(2.6, a1), (3.0, a2), (3.4, a3), (3.4, a4), (3.4, a5), (3.8, a6)]


# ---------- VIDEO 2: Santa rally ----------
def b1(c):
    t = c.t
    c.rich(M, 700, "Everyone's calling this a *Santa rally.*", F(BLACK, 104), 116, MW, 0.0)
    c.rich(M, 1080, "Technically, Santa hasn't turned up yet.", F(XBOLD, 64), 78, MW, 1.1)


def b2(c):
    t = c.t
    c.text((M, 520), "THE S&P 500", F(SEMI, 36), GREY, a=prog(t, 0, 0.3))
    c.rich(M, 580, "4 up days in a row", F(BLACK, 92), 104, MW, 0.1)
    size, gap = 180, 22
    x0 = M
    for i in range(4):
        p = ease_back(prog(t, 0.6 + i * 0.25, 0.4))
        s = size * p
        cx = x0 + i * (size + gap) + size / 2
        cy = 870
        if s > 2:
            c.d.rounded_rectangle([cx - s / 2, cy - s / 2, cx + s / 2, cy + s / 2], int(28 * p),
                                  fill=mix(ACC, c.fade))
            # up arrow
            a = s * 0.28
            col = mix(BG, 1)
            c.d.polygon([(cx, cy - a), (cx - a, cy + a * 0.3), (cx + a, cy + a * 0.3)], fill=col)
            c.d.rectangle([cx - a * 0.35, cy + a * 0.2, cx + a * 0.35, cy + a], fill=col)
    c.rich(M, 1040, "Its longest winning run since the record high in *early October.*", F(MED, 50), 66, MW, 1.8, step=0.04)
    c.rich(M, 1230, "Monday: *+0.7%* to 7,349", F(XBOLD, 58), 70, MW, 2.3)


def bar(c, y, label, val_text, frac, col, a):
    c.text((M, y), label, F(SEMI, 46), WHITE, a=a)
    c.text((W - M, y), val_text, F(SEMI, 46), col, a=a, anchor="ra")
    by = y + 72
    c.d.rounded_rectangle([M, by, W - M, by + 56], 28, fill=mix(PANEL, a * c.fade))
    if frac > 0.02:
        c.d.rounded_rectangle([M, by, M + (W - 2 * M) * frac, by + 56], 28, fill=mix(col, a * c.fade))


def b3(c):
    t = c.t
    c.rich(M, 560, "How far it was from its record:", F(BLACK, 76), 88, MW, 0.0)
    bar(c, 820, "Last week", "nearly 12%", ease_out(prog(t, 0.5, 0.8)) * 1.0, RED, prog(t, 0.4, 0.3))
    bar(c, 1020, "Now", "within 6%", ease_out(prog(t, 1.4, 0.8)) * 0.5, ACC, prog(t, 1.3, 0.3))
    c.rich(M, 1240, "Half the gap closed in about a week.", F(MED, 48), 64, MW, 2.2, step=0.04)


def b4(c):
    t = c.t
    c.text((M, 480), "THE ACTUAL DEFINITION", F(SEMI, 36), GREY, a=prog(t, 0, 0.3))
    c.rich(M, 540, "Last *5* trading days of the year + first *2* of the next.", F(BLACK, 76), 88, MW, 0.1, step=0.05)
    # calendar tiles
    days = ["24", "28", "29", "30", "31", "4", "5"]
    labs = ["DEC", "DEC", "DEC", "DEC", "DEC", "JAN", "JAN"]
    tw, g = 116, 10
    for i, (dd, lb) in enumerate(zip(days, labs)):
        p = ease_back(prog(t, 1.2 + i * 0.12, 0.35))
        x = M + i * (tw + g)
        y = 900 + (1 - p) * 40
        a = prog(t, 1.2 + i * 0.12, 0.2)
        c.d.rounded_rectangle([x, y, x + tw, y + 150], 18, fill=mix(PANEL, a * c.fade),
                              outline=mix(ACC, a * c.fade), width=3)
        c.text((x + tw / 2, y + 28), lb, F(SEMI, 26), GREY, a=a, anchor="mt")
        c.text((x + tw / 2, y + 66), dd, F(BLACK, 58), WHITE, a=a, anchor="mt")
    c.rich(M, 1130, "So the real test *hasn't even started.*", F(XBOLD, 62), 76, MW, 2.4)


def b5(c):
    t = c.t
    c.rich(M, 640, "Does Santa show up, or do we get *coal?*", F(BLACK, 104), 116, MW, 0.0)
    c.rich(M, 1070, "Comment SANTA or COAL", F(XBOLD, 60), 72, MW, 1.0)
    c.text((M, 1260), "Not financial advice. For information only.", F(MED, 34), GREY, a=prog(t, 1.4, 0.4))


V2 = [(3.0, b1), (4.0, b2), (3.8, b3), (4.2, b4), (3.8, b5)]

if __name__ == "__main__":
    os.makedirs("out", exist_ok=True)
    if sys.argv[1] == "stills":
        for name, V in (("v1", V1), ("v2", V2)):
            for i, (dur, _) in enumerate(V):
                still(V, i, dur - 0.4, f"out/{name}_s{i+1}.png")
    else:
        render(V1, "out/AI story - Gemini Titanium.mp4")
        render(V2, "out/Market story - Santa rally.mp4")
