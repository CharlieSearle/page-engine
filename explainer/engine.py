from PIL import Image, ImageDraw, ImageFont
import subprocess, math, os, functools

W, H, FPS = 1080, 1920, 30
FD = "/usr/share/fonts/opentype/inter/"
BLACK = FD + "InterDisplay-Black.otf"
XBOLD = FD + "InterDisplay-ExtraBold.otf"
MED = FD + "Inter-Medium.otf"
SEMI = FD + "Inter-SemiBold.otf"
ANTON = "/usr/share/fonts/truetype/google-fonts/ofl/anton/Anton-Regular.ttf"

BG = (13, 14, 18)
PANEL = (30, 32, 40)
WHITE = (244, 244, 240)
GREY = (150, 156, 168)
ACC = (212, 255, 58)
RED = (255, 92, 92)
M = 96


@functools.lru_cache(maxsize=512)
def F(path, size):
    return ImageFont.truetype(path, max(1, int(size)))


def clamp(x, a=0.0, b=1.0):
    return max(a, min(b, x))


def ease_out(x):
    x = clamp(x)
    return 1 - (1 - x) ** 3


def ease_back(x):
    x = clamp(x)
    c1, c3 = 1.70158, 2.70158
    return 1 + c3 * (x - 1) ** 3 + c1 * (x - 1) ** 2


def mix(c, a, bg=BG):
    a = clamp(a)
    return tuple(int(bg[i] + (c[i] - bg[i]) * a) for i in range(3))


def prog(t, start, dur=0.45):
    return clamp((t - start) / dur)


class Ctx:
    def __init__(self, img, t, fade):
        self.img = img
        self.d = ImageDraw.Draw(img)
        self.t = t
        self.fade = fade  # global scene fade multiplier

    def text(self, xy, s, font, color, a=1.0, anchor="la"):
        self.d.text(xy, s, font=font, fill=mix(color, a * self.fade), anchor=anchor)

    def rich(self, x, y, parts, font, lh, maxw, start, a_mult=1.0, step=0.06, align="left"):
        """parts: text with *accent* words. Words pop in one by one from `start`."""
        import re
        words, hl = [], False
        for chunk in re.split(r"(\*)", parts):
            if chunk == "*":
                hl = not hl
                continue
            for w in chunk.split(" "):
                if w:
                    words.append((w, hl))
        # wrap
        lines, cur = [], []
        for w in words:
            trial = " ".join(x for x, _ in cur + [w])
            if cur and self.d.textlength(trial, font=font) > maxw:
                lines.append(cur)
                cur = [w]
            else:
                cur.append(w)
        if cur:
            lines.append(cur)
        i = 0
        for line in lines:
            s = " ".join(w for w, _ in line)
            lw = self.d.textlength(s, font=font)
            cx = x + (maxw - lw) / 2 if align == "center" else x
            for j, (w, h) in enumerate(line):
                p = prog(self.t, start + i * step, 0.35)
                off = (1 - ease_out(p)) * 50
                self.text((cx, y + off), w, font, ACC if h else WHITE, a=p * a_mult)
                cx += self.d.textlength(w + " ", font=font)
                i += 1
            y += lh
        return y


def render(scenes, out):
    """scenes: list of (duration, draw_fn(ctx))"""
    tmp = out[:-4] + ".tmp.mp4"
    total = sum(d for d, _ in scenes)
    p = subprocess.Popen([
        "ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
        "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
        "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-pix_fmt", "yuv420p",
        "-movflags", "+faststart", tmp], stdin=subprocess.PIPE)
    for dur, fn in scenes:
        n = int(round(dur * FPS))
        for f in range(n):
            t = f / FPS
            fade = min(1.0, (dur - t) / 0.25)  # fade out at end of scene
            img = Image.new("RGB", (W, H), BG)
            fn(Ctx(img, t, fade))
            p.stdin.write(img.tobytes())
    p.stdin.close()
    if p.wait() == 0:
        os.replace(tmp, out)
    print("rendered", out, f"{total:.1f}s")


def still(scenes, idx, t, path):
    dur, fn = scenes[idx]
    img = Image.new("RGB", (W, H), BG)
    fn(Ctx(img, t, min(1.0, (dur - t) / 0.25)))
    img.save(path)
