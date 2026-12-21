from PIL import Image, ImageDraw, ImageFont
import os, re

FD = "/usr/share/fonts/opentype/inter/"
BLACK = FD + "InterDisplay-Black.otf"
XBOLD = FD + "InterDisplay-ExtraBold.otf"
MED = FD + "Inter-Medium.otf"
SEMI = FD + "Inter-SemiBold.otf"
ANTON = "/usr/share/fonts/truetype/google-fonts/ofl/anton/Anton-Regular.ttf"

BG = (13, 14, 18)
PANEL = (26, 28, 35)
WHITE = (244, 244, 240)
GREY = (150, 156, 168)
ACC = (212, 255, 58)
RED = (255, 92, 92)

W = 1080
M = 96  # side margin


def font(p, s):
    return ImageFont.truetype(p, s)


def tokens(text):
    """Split text into (word, highlighted) pairs. *word* = accent."""
    out = []
    hl = False
    for part in re.split(r"(\*)", text):
        if part == "*":
            hl = not hl
            continue
        for w in part.split(" "):
            if w:
                out.append((w, hl))
    return out


def wrap(draw, text, f, maxw):
    lines, cur = [], []
    for w, hl in tokens(text):
        trial = " ".join(x for x, _ in cur + [(w, hl)])
        if cur and draw.textlength(trial, font=f) > maxw:
            lines.append(cur)
            cur = [(w, hl)]
        else:
            cur.append((w, hl))
    if cur:
        lines.append(cur)
    return lines


def text_block_h(draw, text, f, maxw, lh):
    return len(wrap(draw, text, f, maxw)) * lh


def draw_text(draw, x, y, text, f, maxw, lh, color=WHITE, align="left"):
    for line in wrap(draw, text, f, maxw):
        s = " ".join(w for w, _ in line)
        lw = draw.textlength(s, font=f)
        cx = x + (maxw - lw) / 2 if align == "center" else x
        for i, (w, hl) in enumerate(line):
            piece = w + (" " if i < len(line) - 1 else "")
            draw.text((cx, y), piece, font=f, fill=ACC if hl else color)
            cx += draw.textlength(piece, font=f)
        y += lh
    return y


def chrome(d, H, idx, n, tag):
    # no header, no slide numbers: just safe-area margins
    top = 120 if H == 1350 else 220
    bottom = H - (120 if H == 1350 else 420)
    return top, bottom


def measure(d, items):
    """items: list of (kind, payload). returns total height."""
    h = 0
    for kind, p in items:
        h += item_h(d, kind, p)
    return h


def item_h(d, kind, p):
    mw = W - 2 * M
    if kind == "h1":
        return text_block_h(d, p, font(BLACK, 92), mw, 104) + 24
    if kind == "h2":
        return text_block_h(d, p, font(XBOLD, 66), mw, 80) + 24
    if kind == "body":
        return text_block_h(d, p, font(MED, 44), mw, 60) + 24
    if kind == "small":
        return text_block_h(d, p, font(MED, 32), mw, 44) + 16
    if kind == "big":
        return 330
    if kind == "gap":
        return p
    if kind == "bars":
        return 2 * 150 + 20
    if kind == "split":
        a, b = p
        fa = font(XBOLD, 54)
        return (text_block_h(d, a, fa, mw - 80, 66) + 80) * 2 + 110
    raise ValueError(kind)


def render_item(img, d, y, kind, p):
    mw = W - 2 * M
    if kind == "h1":
        return draw_text(d, M, y, p, font(BLACK, 92), mw, 104) + 24
    if kind == "h2":
        return draw_text(d, M, y, p, font(XBOLD, 66), mw, 80) + 24
    if kind == "body":
        return draw_text(d, M, y, p, font(MED, 44), mw, 60, color=(214, 216, 222)) + 24
    if kind == "small":
        return draw_text(d, M, y, p, font(MED, 32), mw, 44, color=GREY) + 16
    if kind == "gap":
        return y + p
    if kind == "big":
        f = font(ANTON, 280)
        d.text((M - 6, y - 30), p, font=f, fill=ACC)
        return y + 330
    if kind == "bars":
        # p = [(label, value_pct, color), ...] distance-to-record bars, max 12
        for label, val, col, vt in p:
            d.text((M, y), label, font=font(SEMI, 38), fill=WHITE)
            d.text((W - M - d.textlength(vt, font=font(SEMI, 38)), y), vt,
                   font=font(SEMI, 38), fill=col)
            by = y + 60
            d.rounded_rectangle([M, by, W - M, by + 44], 22, fill=PANEL)
            bw = (W - 2 * M) * val / 12
            d.rounded_rectangle([M, by, M + bw, by + 44], 22, fill=col)
            y += 150
        return y + 20
    if kind == "split":
        a, b = p
        fa = font(XBOLD, 54)
        for i, t in enumerate((a, b)):
            h = text_block_h(d, t, fa, mw - 80, 66) + 80
            d.rounded_rectangle([M, y, W - M, y + h], 32,
                                fill=PANEL, outline=ACC if i == 0 else WHITE, width=3)
            lab = "A" if i == 0 else "B"
            d.text((M + 40, y + 40 - 8), "", font=fa)
            draw_text(d, M + 40, y + 40, t, fa, mw - 80, 66)
            y += h
            if i == 0:
                f = font(BLACK, 48)
                tw = d.textlength("OR", font=f)
                d.text(((W - tw) / 2, y + 22), "OR", font=f, fill=ACC)
                y += 110
        return y
    raise ValueError(kind)


def slide(items, H, idx, n, tag, path):
    img = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(img)
    top, bottom = chrome(d, H, idx, n, tag)
    h = measure(d, items)
    y = top + max(0, (bottom - top - h) / 2)
    if top + h > bottom:
        print("OVERFLOW", path, top + h - bottom)
    for kind, p in items:
        y = render_item(img, d, y, kind, p)
    img.save(path)


def build(name, slides, tag):
    os.makedirs(f"/home/claude/posts/out/{name}", exist_ok=True)
    n = len(slides)
    for H, plat in ((1350, "instagram"), (1920, "tiktok")):
        for i, s in enumerate(slides, 1):
            slide(s, H, i, n, tag,
                  f"/home/claude/posts/out/{name}/{plat}_{i}.png")
