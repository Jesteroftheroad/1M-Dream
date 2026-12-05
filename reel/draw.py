"""Draw every still for the reel with PIL. No photos, no faces, no AI images: shapes and text only.

Stills are drawn at 2x (2160x3840) so ffmpeg's zoompan has headroom for a smooth slow zoom.
"""
import math
import os

from PIL import Image, ImageDraw, ImageFilter, ImageFont

S = 2  # supersample factor
W, H = 1080 * S, 1920 * S
OUT = "build/stills"
os.makedirs(OUT, exist_ok=True)

RED = (218, 2, 14)
DARK = (14, 14, 16)
WHITE = (245, 245, 245)
GOLD = (251, 225, 34)
SKY = (110, 180, 235)
GREY = (150, 150, 155)
PITCH_A = (34, 112, 58)
PITCH_B = (30, 102, 52)

F_BLACK = "/usr/share/fonts/opentype/inter/Inter-Black.otf"
F_XBOLD = "/usr/share/fonts/opentype/inter/Inter-ExtraBold.otf"
F_BOLD = "/usr/share/fonts/opentype/inter/Inter-Bold.otf"
for f in (F_BLACK, F_XBOLD, F_BOLD):
    if not os.path.exists(f):
        raise SystemExit(f"missing font {f}")


def font(path, px):
    return ImageFont.truetype(path, int(px * S))


def s(v):
    return int(v * S)


def text_c(d, cx, y, txt, fnt, fill=WHITE):
    w = d.textlength(txt, font=fnt)
    d.text((cx - w / 2, y), txt, font=fnt, fill=fill)


def background():
    im = Image.new("RGB", (W, H), DARK)
    d = ImageDraw.Draw(im)
    # diagonal red slashes, fan-page style
    for i, (x0, wdt, a) in enumerate([(-300, 260, 60), (700, 90, 40), (880, 30, 30)]):
        layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        ld = ImageDraw.Draw(layer)
        ld.polygon([(s(x0), H), (s(x0 + wdt), H), (s(x0 + wdt + 900), 0), (s(x0 + 900), 0)],
                   fill=RED + (a,))
        im.paste(layer, (0, 0), layer)
    # subtle vignette
    vig = Image.new("L", (W, H), 0)
    vd = ImageDraw.Draw(vig)
    vd.ellipse([-W * 0.3, -H * 0.15, W * 1.3, H * 1.15], fill=255)
    vig = vig.filter(ImageFilter.GaussianBlur(s(160)))
    black = Image.new("RGB", (W, H), (0, 0, 0))
    im = Image.composite(im, black, vig)
    return im


def tag(d, x, y, txt, fnt, bg=RED, fg=WHITE, pad=18):
    w = d.textlength(txt, font=fnt)
    asc, desc = fnt.getmetrics()
    d.rectangle([x, y, x + w + s(pad) * 2, y + asc + desc + s(pad)], fill=bg)
    d.text((x + s(pad), y + s(pad) / 2), txt, font=fnt, fill=fg)
    return x + w + s(pad) * 2


# ---------------------------------------------------------------- title card
def title_card():
    im = background()
    d = ImageDraw.Draw(im)
    tag(d, s(90), s(330), "PREMIER LEAGUE · MATCHDAY 14", font(F_BOLD, 38))
    d.text((s(90), s(420)), "SAT 5 DEC 2026 · OLD TRAFFORD", font=font(F_BOLD, 36), fill=GREY)

    big = font(F_BLACK, 200)
    d.text((s(80), s(540)), "UNITED", font=big, fill=WHITE)
    # score line
    sc = font(F_BLACK, 330)
    d.text((s(80), s(760)), "3", font=sc, fill=RED)
    d.text((s(330), s(760)), "–", font=sc, fill=WHITE)
    d.text((s(560), s(760)), "1", font=sc, fill=WHITE)
    d.text((s(80), s(1130)), "COVENTRY", font=font(F_BLACK, 168), fill=WHITE)

    d.rectangle([s(90), s(1370), s(990), s(1378)], fill=RED)
    sub = font(F_BLACK, 82)
    d.text((s(90), s(1410)), "TWO HALVES.", font=sub, fill=WHITE)
    d.text((s(90), s(1510)), "TWO UNITEDS.", font=sub, fill=GOLD)
    d.text((s(90), s(1640)), "TACTICS BREAKDOWN", font=font(F_XBOLD, 40), fill=GREY)
    im.save(f"{OUT}/title.png")


# ---------------------------------------------------------------- tactics board
# Vertical pitch. United attack UP towards the Coventry goal at the top.
PX0, PY0, PX1, PY1 = 90, 390, 990, 1640  # pitch rectangle (1x coords)
PW, PH = PX1 - PX0, PY1 - PY0


def P(x, y):
    """Pitch coords: x 0..68 (left->right), y 0..105 (top goal line -> bottom goal line)."""
    return (s(PX0 + x / 68 * PW), s(PY0 + y / 105 * PH))


def draw_pitch(im, flip_label=False):
    d = ImageDraw.Draw(im)
    # stripes
    n = 12
    for i in range(n):
        y0 = PY0 + PH * i / n
        y1 = PY0 + PH * (i + 1) / n
        d.rectangle([s(PX0), s(y0), s(PX1), s(y1)], fill=PITCH_A if i % 2 == 0 else PITCH_B)
    lw = s(4)
    line = (230, 240, 230)
    d.rectangle([*P(0, 0), *P(68, 105)], outline=line, width=lw)
    d.line([P(0, 52.5), P(68, 52.5)], fill=line, width=lw)
    cx, cy = P(34, 52.5)
    r = 9.15 / 68 * PW * S
    d.ellipse([cx - r, cy - r, cx + r, cy + r], outline=line, width=lw)
    d.ellipse([cx - s(6), cy - s(6), cx + s(6), cy + s(6)], fill=line)
    for top in (True, False):
        y0 = 0 if top else 105
        sg = 1 if top else -1
        # penalty box 40.3 x 16.5, six-yard 18.3 x 5.5
        d.rectangle([*P(13.85, min(y0, y0 + sg * 16.5)), *P(54.15, max(y0, y0 + sg * 16.5))],
                    outline=line, width=lw)
        d.rectangle([*P(24.85, min(y0, y0 + sg * 5.5)), *P(43.15, max(y0, y0 + sg * 5.5))],
                    outline=line, width=lw)
        px, py = P(34, y0 + sg * 11)
        d.ellipse([px - s(6), py - s(6), px + s(6), py + s(6)], fill=line)
        # goal
        gx0, gy = P(30.34, y0)
        gx1, _ = P(37.66, y0)
        d.rectangle([gx0, gy - s(14) if top else gy, gx1, gy if top else gy + s(14)],
                    outline=line, width=lw)
        # D arc
        bx, by = P(34, y0 + sg * 11)
        ar = 9.15 / 68 * PW * S
        start, end = (20, 160) if top else (200, 340)
        d.arc([bx - ar, by - ar, bx + ar, by + ar], start, end, fill=line, width=lw)


def arrow(im, pts, color, width=10, dashed=False, head=True, curve=0.0):
    """Draw an arrow through pitch points; curve>0 bows a 2-point arrow (lofted ball)."""
    d = ImageDraw.Draw(im)
    pts = [P(*p) for p in pts]
    if curve and len(pts) == 2:
        (x0, y0), (x1, y1) = pts
        mx, my = (x0 + x1) / 2, (y0 + y1) / 2
        nx, ny = -(y1 - y0), (x1 - x0)
        L = math.hypot(nx, ny) or 1
        cx, cy = mx + nx / L * curve * S, my + ny / L * curve * S
        pts = [((1 - t) ** 2 * x0 + 2 * (1 - t) * t * cx + t ** 2 * x1,
                (1 - t) ** 2 * y0 + 2 * (1 - t) * t * cy + t ** 2 * y1) for t in [i / 40 for i in range(41)]]
    w = s(width / 2)
    # shadow
    sh = Image.new("RGBA", im.size, (0, 0, 0, 0))
    sd = ImageDraw.Draw(sh)
    sd.line([(x + s(3), y + s(4)) for x, y in pts], fill=(0, 0, 0, 110), width=w + s(3), joint="curve")
    im.paste(sh, (0, 0), sh)
    if dashed:
        seg, gap = s(26), s(16)
        acc, on = 0.0, True
        for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
            L = math.hypot(x1 - x0, y1 - y0)
            t = 0.0
            while t < L:
                step = min((seg if on else gap) - acc, L - t)
                if on:
                    a = t / L
                    b = (t + step) / L
                    d.line([(x0 + (x1 - x0) * a, y0 + (y1 - y0) * a), (x0 + (x1 - x0) * b, y0 + (y1 - y0) * b)],
                           fill=color, width=w)
                t += step
                acc += step
                if acc >= (seg if on else gap):
                    acc, on = 0.0, not on
    else:
        d.line(pts, fill=color, width=w, joint="curve")
    if head:
        (x0, y0), (x1, y1) = pts[-2], pts[-1]
        ang = math.atan2(y1 - y0, x1 - x0)
        hl, hw = s(34), s(20)
        tip = (x1 + math.cos(ang) * s(8), y1 + math.sin(ang) * s(8))
        left = (x1 - math.cos(ang) * hl + math.sin(ang) * hw, y1 - math.sin(ang) * hl - math.cos(ang) * hw)
        right = (x1 - math.cos(ang) * hl - math.sin(ang) * hw, y1 - math.sin(ang) * hl + math.cos(ang) * hw)
        d.polygon([tip, left, right], fill=color)


def dot(im, x, y, color, label=None, num=None, r=30, label_side="right"):
    d = ImageDraw.Draw(im)
    cx, cy = P(x, y)
    R = s(r)
    d.ellipse([cx - R + s(4), cy - R + s(6), cx + R + s(4), cy + R + s(6)], fill=(0, 0, 0))
    d.ellipse([cx - R, cy - R, cx + R, cy + R], fill=color, outline=WHITE, width=s(5))
    if num:
        f = font(F_BLACK, 26)
        w = d.textlength(num, font=f)
        d.text((cx - w / 2, cy - s(17)), num, font=f, fill=WHITE if color != SKY else DARK)
    if label:
        f = font(F_BLACK, 34)
        w = d.textlength(label, font=f)
        pad = s(10)
        lx = cx + R + s(12) if label_side == "right" else cx - R - s(12) - w - pad * 2
        ly = cy - s(24)
        d.rectangle([lx, ly, lx + w + pad * 2, ly + s(48)], fill=(0, 0, 0))
        d.text((lx + pad, ly + s(4)), label, font=f, fill=WHITE)


def ball(im, x, y):
    d = ImageDraw.Draw(im)
    cx, cy = P(x, y)
    R = s(14)
    cx, cy = cx + s(26), cy - s(30)
    d.ellipse([cx - R, cy - R, cx + R, cy + R], fill=WHITE, outline=DARK, width=s(3))


def board_header(d, minute, title, score, sub):
    tag(d, s(90), s(110), minute, font(F_BLACK, 56), bg=RED)
    d.text((s(90), s(200)), title, font=font(F_BLACK, 84), fill=WHITE)
    sc = font(F_BLACK, 84)
    w = d.textlength(score, font=sc)
    d.text((s(990) - w, s(200)), score, font=sc, fill=GOLD)
    d.text((s(90), s(305)), sub, font=font(F_BOLD, 36), fill=GREY)


def legend(d):
    y = s(1662)
    f = font(F_BOLD, 30)
    x = s(90)
    items = [("PASS", WHITE, True), ("RUN", RED, False), ("SHOT", GOLD, False)]
    for name, col, dashed in items:
        if dashed:
            for k in range(3):
                d.line([(x + s(k * 22), y + s(18)), (x + s(k * 22 + 14), y + s(18))], fill=col, width=s(6))
        else:
            d.line([(x, y + s(18)), (x + s(58), y + s(18))], fill=col, width=s(6))
        d.text((x + s(72), y), name, font=f, fill=WHITE)
        x += s(220)
    d.text((s(760), y), "DIAGRAM ILLUSTRATIVE", font=font(F_BOLD, 22), fill=GREY)


def coventry_shape(im, faint=True):
    """A generic Coventry back line + keeper (sky blue). Positions are illustrative."""
    for x, y in [(12, 20), (26, 18), (42, 18), (56, 20)]:
        dot(im, x, y, SKY, r=24)
    dot(im, 34, 3, SKY, r=24)


def board(name, minute, title, score, sub, draw_fn):
    im = background()
    draw_pitch(im)
    d = ImageDraw.Draw(im)
    board_header(d, minute, title, score, sub)
    draw_fn(im)
    legend(ImageDraw.Draw(im))
    im.save(f"{OUT}/{name}.png")


def g1(im, solo=True):
    coventry_shape(im)
    arrow(im, [(36, 58), (40, 15)], WHITE, dashed=True, curve=-70)          # 40-yard ball over the top
    arrow(im, [(28, 32), (38, 14)], RED, width=10)                          # Cunha run in behind
    arrow(im, [(39.5, 13.5), (33, 0.5)], GOLD, width=12)                    # finish
    dot(im, 36, 58, RED, "BRUNO")
    dot(im, 28, 32, RED, "CUNHA", label_side="left")
    ball(im, 36, 58)


def g2(im):
    coventry_shape(im)
    arrow(im, [(46, 30), (58, 4)], RED, width=10)                           # Bruno to the byline
    arrow(im, [(58, 3), (36, 10.5)], WHITE, dashed=True)                    # low cutback
    arrow(im, [(35, 10.5), (33, 0.5)], GOLD, width=12)                      # Cunha finish
    dot(im, 58, 3, RED, "BRUNO", label_side="left")
    dot(im, 34.5, 11, RED, "CUNHA", label_side="left")
    ball(im, 58, 3)


def g3(im):
    coventry_shape(im)
    arrow(im, [(62, 40), (40, 22)], WHITE, dashed=True)                     # Dalot to Bruno
    arrow(im, [(39, 21), (35, 0.5)], GOLD, width=12)                        # roof of the net
    dot(im, 62, 40, RED, "DALOT", label_side="left")
    dot(im, 39, 22, RED, "BRUNO")
    ball(im, 62, 40)


def ht(im):
    """All three first-half goals on one board + Mbeumo's post and disallowed goal."""
    d = ImageDraw.Draw(im)
    arrow(im, [(36, 60), (40, 15)], WHITE, dashed=True, curve=-70, width=7)
    arrow(im, [(58, 3), (36, 10.5)], WHITE, dashed=True, width=7)
    arrow(im, [(62, 40), (40, 22)], WHITE, dashed=True, width=7)
    for x0, y0 in [(39.5, 13.5), (35, 10.5), (39, 21)]:
        arrow(im, [(x0, y0), (34, 0.5)], GOLD, width=9)
    for i, (x, y, t) in enumerate([(40, 15, "8'"), (34.5, 11, "10'"), (39, 22, "30'")]):
        lab = font(F_BLACK, 30)
        cx, cy = P(x, y)
        R = s(30)
        d = ImageDraw.Draw(im)
        d.ellipse([cx - R, cy - R, cx + R, cy + R], fill=RED, outline=WHITE, width=s(4))
        w = d.textlength(t, font=lab)
        d.text((cx - w / 2, cy - s(19)), t, font=lab, fill=WHITE)
    # info panel over the bottom half of the pitch
    d = ImageDraw.Draw(im)
    d.rectangle([s(130), s(1080), s(950), s(1600)], fill=(10, 10, 12))
    d.rectangle([s(130), s(1080), s(142), s(1600)], fill=RED)
    f1 = font(F_BLACK, 50)
    f2 = font(F_BOLD, 38)
    rows = [("BRUNO", "2 ASSISTS · 1 GOAL", WHITE),
            ("CUNHA", "2 GOALS IN 118 SECONDS", WHITE),
            ("2' MBEUMO", "HITS THE POST", GREY),
            ("43' MBEUMO", "GOAL RULED OFFSIDE", GREY)]
    y = 1115
    for a, b, c in rows:
        d.text((s(175), s(y)), a, font=f1, fill=GOLD if c == WHITE else c)
        d.text((s(175), s(y + 62)), b, font=f2, fill=c)
        y += 120


def second_half():
    """Second-half graphic: Coventry attack DOWN towards United's goal (bottom)."""
    im = background()
    draw_pitch(im)
    d = ImageDraw.Draw(im)
    tag(d, s(90), s(110), "SECOND HALF", font(F_BLACK, 56), bg=SKY, fg=DARK)
    d.text((s(90), s(200)), "THE WOBBLE", font=font(F_BLACK, 84), fill=WHITE)
    sc = font(F_BLACK, 84)
    w = d.textlength("3–1", font=sc)
    d.text((s(990) - w, s(200)), "3–1", font=sc, fill=GOLD)
    d.text((s(90), s(305)), "COVENTRY ATTACKING DOWN", font=font(F_BOLD, 36), fill=GREY)

    # timeline across the top half of the pitch
    d.rectangle([s(130), s(450), s(950), s(700)], fill=(10, 10, 12))
    tx0, tx1, ty = 170, 910, 600
    d.line([(s(tx0), s(ty)), (s(tx1), s(ty))], fill=GREY, width=s(6))
    d.line([(s((tx0 + tx1) / 2), s(ty - 22)), (s((tx0 + tx1) / 2), s(ty + 22))], fill=GREY, width=s(4))
    d.text((s(170), s(480)), "MATCH TIMELINE", font=font(F_BLACK, 34), fill=WHITE)
    for m, col, lab in [(8, RED, "8'"), (10, RED, "10'"), (30, RED, "30'"), (53, SKY, "53'")]:
        x = tx0 + (tx1 - tx0) * m / 90
        r = 18
        d.ellipse([s(x - r), s(ty - r), s(x + r), s(ty + r)], fill=col, outline=WHITE, width=s(3))
        f = font(F_BOLD, 26)
        w = d.textlength(lab, font=f)
        yoff = 630 if m != 10 else 540
        d.text((s(x) - w / 2, s(yoff)), lab, font=f, fill=WHITE)
    d.text((s(tx1 - 30), s(630)), "FT", font=font(F_BOLD, 26), fill=GREY)

    # 53' penalty at the bottom (United) end
    dot(im, 27, 93, RED, "CUNHA", label_side="left", r=26)
    dot(im, 34, 91, SKY, "RUDONI", label_side="right", r=26)
    fx, fy = P(30.5, 92)
    d = ImageDraw.Draw(im)
    for k in (-1, 1):
        d.line([(fx - s(16), fy - k * s(16)), (fx + s(16), fy + k * s(16))], fill=GOLD, width=s(8))
    pkx, pky = P(34, 94)
    d.ellipse([pkx - s(10), pky - s(10), pkx + s(10), pky + s(10)], fill=GOLD)
    arrow(im, [(34, 94.5), (31.5, 104.5)], GOLD, width=12)

    # Thomas-Asante volley, saved by Lammens
    arrow(im, [(23, 84), (35.5, 103)], SKY, width=10)
    dot(im, 22, 83, SKY, "THOMAS-ASANTE", label_side="right", r=26)
    dot(im, 37, 103.2, RED, "LAMMENS", label_side="right", r=22)
    sx, sy = P(36.5, 102.5)
    d = ImageDraw.Draw(im)
    d.ellipse([sx - s(40), sy - s(40), sx + s(40), sy + s(40)], outline=WHITE, width=s(6))

    # captions inside the pitch
    d.rectangle([s(130), s(760), s(950), s(1010)], fill=(10, 10, 12))
    d.rectangle([s(130), s(760), s(142), s(1010)], fill=SKY)
    d.text((s(175), s(785)), "53' RUDONI PENALTY", font=font(F_BLACK, 48), fill=GOLD)
    d.text((s(175), s(845)), "CUNHA HIGH CHALLENGE IN THE BOX", font=font(F_BOLD, 32), fill=WHITE)
    d.text((s(175), s(900)), "LATE: LAMMENS BIG SAVES", font=font(F_BLACK, 48), fill=GOLD)
    d.text((s(175), s(960)), "INCL. THOMAS-ASANTE'S VOLLEY", font=font(F_BOLD, 32), fill=WHITE)
    legend(ImageDraw.Draw(im))
    im.save(f"{OUT}/sh.png")


def verdict():
    im = background()
    d = ImageDraw.Draw(im)
    tag(d, s(90), s(150), "THE VERDICT", font(F_BLACK, 56))
    d.text((s(90), s(250)), "UNITED 3–1 COVENTRY", font=font(F_BLACK, 76), fill=WHITE)
    tiles = [
        ("POCHETTINO'S", "FIRST WIN", RED),
        ("11-MATCH WINLESS RUN", "OVER", WHITE),
        ("FIRST LEAGUE WIN", "SINCE AUGUST", WHITE),
        ("UP TO 18TH", "11 POINTS", GOLD),
        ("24 SHOTS", "2.21 xG", WHITE),
    ]
    y = 400
    for small, big, col in tiles:
        d.rectangle([s(90), s(y), s(990), s(y + 190)], fill=(26, 26, 30))
        d.rectangle([s(90), s(y), s(104), s(y + 190)], fill=RED)
        d.text((s(140), s(y + 28)), small, font=font(F_BOLD, 40), fill=GREY)
        d.text((s(140), s(y + 80)), big, font=font(F_BLACK, 88), fill=col)
        y += 208
    d.text((s(90), s(1460)), "BRUNO + CUNHA", font=font(F_BLACK, 96), fill=GOLD)
    d.text((s(90), s(1575)), "18TH BUT ALIVE", font=font(F_BLACK, 56), fill=WHITE)
    im.save(f"{OUT}/verdict.png")


if __name__ == "__main__":
    title_card()
    board("g1", "8'", "CUNHA", "1–0", "ASSIST: BRUNO · 40-YARD BALL OVER THE TOP", g1)
    board("g2", "10'", "CUNHA AGAIN", "2–0", "ASSIST: BRUNO · LOW CUTBACK FROM THE BYLINE", g2)
    board("g3", "30'", "BRUNO", "3–0", "ASSIST: DALOT · INTO THE ROOF OF THE NET", g3)
    board("ht", "HALF TIME", "THE BLITZ", "3–0", "GOALS AT 8' · 10' · 30'", ht)
    second_half()
    verdict()
    print("stills written to", OUT)
