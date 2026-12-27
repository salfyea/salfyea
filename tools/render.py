"""Render the whole profile as one animated canvas, then slice it into the GIFs the README stacks.

Usage: python tools/render.py   (needs Pillow, data/stats.json and assets/scene_base.png)
"""
import json
import math
import random
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parents[1]
ASSETS, FONT = ROOT / "assets", Path(__file__).parent / "fonts" / "Nunito.ttf"
N, FRAME_MS, TAU = 24, 125, math.tau

W, HERO_H, LINK_H, CITY_H, CARD_H, STACK_H = 840, 560, 104, 228, 142, 262
LINK_Y, CITY_Y = HERO_H, HERO_H + LINK_H
CARD_Y = CITY_Y + CITY_H
STACK_Y = CARD_Y + CARD_H
H = STACK_Y + STACK_H

NAVY, SOFT, WHITE = (24, 62, 96), (74, 112, 142), (255, 255, 255)
BLUE, TEAL, CORAL, LEAF, PINK = (66, 150, 224), (34, 176, 178), (244, 112, 92), (86, 168, 104), (232, 116, 164)

SLICES = {  # name: (left, top, right, bottom)
    "hero_top": (0, 0, W, HERO_H // 2),
    "hero_bot": (0, HERO_H // 2, W, HERO_H),
    **{f"link-{n}": (i * 210, LINK_Y, i * 210 + 210, CITY_Y)
       for i, n in enumerate(("instagram", "tiktok", "linkedin", "portfolio"))},
    "city": (0, CITY_Y, W, CARD_Y),
    "op-1": (0, CARD_Y, W // 2, STACK_Y),
    "op-2": (W // 2, CARD_Y, W, STACK_Y),
    "stack_footer": (0, STACK_Y, W, H),
}
BUTTONS = [("instagram", "Instagram", PINK), ("tiktok", "TikTok", NAVY),
           ("linkedin", "LinkedIn", BLUE), ("portfolio", "Portfolio", CORAL)]
STACK = [
    ("Languages", ["Python", "Java", "C", "Dart"], BLUE),
    ("Databases", ["SQLite", "Supabase"], TEAL),
    ("Embedded", ["ESP32", "STM32"], CORAL),
    ("Studying", ["Information Systems, Universitas Indonesia"], LEAF),
]
# Positions on the 1536x1024 artwork.
WATER = [(620, 482), (722, 425), (960, 372), (1085, 392), (1130, 450), (1205, 570), (1240, 645), (1335, 720),
         (1205, 765), (1195, 870), (1300, 915), (1375, 1024), (760, 1024), (715, 880), (640, 750), (600, 620)]
FISH_PATH = [(712, 590), (690, 790), (940, 900), (1190, 1060)]  # a curve for the extra little fish


def font(size, weight=700):
    face = ImageFont.truetype(str(FONT), size)
    face.set_variation_by_axes([weight])
    return face


def mix(a, b, k):
    return tuple(round(x + (y - x) * k) for x, y in zip(a, b))


def frost(page, box, radius=24, milk=0.76):
    """A frosted-glass card: blur what is behind it and wash it with white."""
    behind = page.crop(box).filter(ImageFilter.GaussianBlur(8))
    behind = Image.blend(behind, Image.new("RGB", behind.size, (244, 251, 255)), milk)
    mask = Image.new("L", (behind.width * 3, behind.height * 3))
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, mask.width - 1, mask.height - 1), radius * 3, fill=255)
    page.paste(behind, box[:2], mask.resize(behind.size, Image.LANCZOS))
    ImageDraw.Draw(page).rounded_rectangle((box[0], box[1], box[2] - 1, box[3] - 1), radius, outline=WHITE, width=2)


def arrow(d, x, y, colour):
    d.line((x, y, x + 14, y), fill=colour, width=3)
    d.line((x + 8, y - 5, x + 14, y, x + 8, y + 5), fill=colour, width=3, joint="curve")


def icon(d, name, cx, cy):
    if name == "instagram":
        d.rounded_rectangle((cx - 11, cy - 11, cx + 11, cy + 11), 7, outline=WHITE, width=3)
        d.ellipse((cx - 5, cy - 5, cx + 5, cy + 5), outline=WHITE, width=2)
        d.ellipse((cx + 4, cy - 8, cx + 8, cy - 4), fill=WHITE)
    elif name == "tiktok":
        d.line((cx + 2, cy - 12, cx + 2, cy + 6), fill=WHITE, width=4)
        d.ellipse((cx - 9, cy + 1, cx + 3, cy + 12), fill=WHITE)
        d.arc((cx + 2, cy - 18, cx + 18, cy - 2), 90, 180, fill=WHITE, width=4)
    elif name == "linkedin":
        d.text((cx, cy - 1), "in", font=font(23, 900), fill=WHITE, anchor="mm")
    else:  # briefcase
        d.rounded_rectangle((cx - 12, cy - 5, cx + 12, cy + 11), 4, fill=WHITE)
        d.rounded_rectangle((cx - 6, cy - 11, cx + 6, cy - 3), 3, outline=WHITE, width=3)


def cat_face(d, cx, cy, blink):
    orange, cream = (240, 156, 72), (255, 244, 228)
    for side in (-1, 1):
        d.polygon([(cx + side * 27, cy - 2), (cx + side * 25, cy - 31), (cx + side * 5, cy - 18)], fill=orange)
        d.polygon([(cx + side * 22, cy - 9), (cx + side * 22, cy - 24), (cx + side * 11, cy - 16)], fill=PINK)
    d.ellipse((cx - 29, cy - 23, cx + 29, cy + 27), fill=orange)
    d.ellipse((cx - 18, cy + 1, cx + 18, cy + 26), fill=cream)
    for side in (-1, 1):
        x = cx + side * 12
        if blink:
            d.arc((x - 5, cy - 7, x + 5, cy + 1), 20, 160, fill=NAVY, width=3)
        else:
            d.ellipse((x - 4, cy - 8, x + 4, cy + 1), fill=NAVY)
            d.ellipse((x - 1, cy - 6, x + 2, cy - 3), fill=WHITE)
    d.polygon([(cx - 4, cy + 6), (cx + 4, cy + 6), (cx, cy + 11)], fill=PINK)


def satellite_scene(d, x, y, t):
    """PantuLaut badge: a satellite signal bouncing off moving water."""
    d.ellipse((x, y, x + 78, y + 78), fill=(214, 240, 255))
    surface = [(x + i, y + 52 + 3 * math.sin(TAU * (i / 30 - t))) for i in range(5, 74)]
    d.polygon(surface + [(x + 68, y + 66), (x + 52, y + 75), (x + 39, y + 77), (x + 24, y + 74),
                         (x + 10, y + 65)], fill=TEAL)
    d.rectangle((x + 46, y + 17, x + 54, y + 25), fill=NAVY)
    d.rectangle((x + 36, y + 18, x + 44, y + 24), fill=BLUE)
    d.rectangle((x + 56, y + 18, x + 64, y + 24), fill=BLUE)
    for k in range(3):
        p = (t * 2 + k / 3) % 1
        cx, cy = x + 49 - 23 * p, y + 26 + 24 * p
        d.arc((cx - 9, cy - 9, cx + 9, cy + 9), 90, 180, fill=mix(CORAL, (214, 240, 255), p * 0.6), width=3)


def grad_cap(d, x, y, t):
    """OtwPTN badge: a graduation cap with a swinging tassel."""
    d.ellipse((x, y, x + 78, y + 78), fill=(255, 230, 218))
    d.chord((x + 22, y + 30, x + 56, y + 62), 0, 180, fill=NAVY)
    d.rectangle((x + 22, y + 36, x + 56, y + 46), fill=NAVY)
    d.polygon([(x + 39, y + 18), (x + 70, y + 34), (x + 39, y + 50), (x + 8, y + 34)], fill=(40, 88, 128))
    swing = 4 * math.sin(TAU * t)
    d.line((x + 39, y + 34, x + 62, y + 38, x + 62 + swing, y + 56), fill=CORAL, width=3, joint="curve")
    d.ellipse((x + 58 + swing, y + 54, x + 66 + swing, y + 64), fill=CORAL)


def koi(d, x, y, angle, length, body, patch, phase):
    """A top-down koi: a tapered body that wriggles, a tail and two fins."""
    ca, sa = math.cos(angle), math.sin(angle)

    def at(along, side):
        wiggle = math.sin(TAU * phase + along * 3.2) * length * 0.09 * (0.5 - along)
        px, py = along * length, side * length + wiggle
        return x + px * ca - py * sa, y + px * sa + py * ca

    widths = [(0.5, 0.02), (0.42, 0.11), (0.22, 0.16), (-0.05, 0.14), (-0.3, 0.07), (-0.42, 0.03)]
    for side in (-1, 1):
        d.polygon([at(0.2, 0.13 * side), at(-0.02, 0.33 * side), at(0.04, 0.12 * side)], fill=(*patch, 190))
    d.polygon([at(-0.4, 0), at(-0.68, 0.2), at(-0.58, 0), at(-0.68, -0.2)], fill=(*patch, 220))
    d.polygon([at(a, w) for a, w in widths] + [at(a, -w) for a, w in reversed(widths)], fill=(*body, 255))
    for along, size in ((0.24, 0.1), (-0.14, 0.075)):
        cx, cy = at(along, 0)
        r = size * length
        d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=(*patch, 255))
    for side in (-1, 1):
        ex, ey = at(0.38, 0.08 * side)
        d.ellipse((ex - 2, ey - 2, ex + 2, ey + 2), fill=(30, 40, 60, 255))


def pond(hero):
    """The still part of the page: the hero on top, clear water underneath."""
    page = Image.new("RGB", (W, H))
    page.paste(hero, (0, 0))
    d = ImageDraw.Draw(page)
    top = (112, 202, 212)
    for y in range(HERO_H, H):
        k = (y - HERO_H) / (H - HERO_H)
        d.line((0, y, W, y), fill=mix(top, (58, 134, 176), k ** 0.9))
    rng = random.Random(3)
    for _ in range(70):  # pebbles
        x, y, r = rng.randint(0, W), rng.randint(H - 34, H), rng.randint(7, 20)
        d.ellipse((x - r, y - r * 0.6, x + r, y + r * 0.6), fill=mix((96, 160, 170), (196, 214, 196), rng.random()))
    # Dissolve the bottom edge of the artwork into the water.
    band = 90
    fade = Image.new("L", (W, band))
    for y in range(band):
        fade.paste(int(255 * (y / band) ** 1.5), (0, y, W, y + 1))
    page.paste(Image.new("RGB", (W, band), top), (0, HERO_H - band), fade)
    return page


def underwater(page, t):
    """Light ripples, koi, bubbles and water plants below the hero."""
    layer = Image.new("RGBA", (W, H))
    d = ImageDraw.Draw(layer)
    rng = random.Random(11)
    for _ in range(46):
        x, y, phase = rng.randint(-40, W), rng.randint(HERO_H - 30, H - 60), rng.random()
        width = rng.randint(30, 90)
        sway = 10 * math.sin(TAU * (t + phase))
        d.arc((x + sway, y, x + sway + width, y + width * 0.34), 200, 340,
              fill=(230, 255, 255, int(70 + 60 * math.sin(TAU * (t + phase)))), width=3)
    # Each koi crosses the whole width exactly once per loop, so the loop stays seamless.
    fish = [(LINK_Y + 4, 1, 0.05, 74, (255, 250, 244), CORAL), (CITY_Y - 2, -1, 0.55, 60, CORAL, (255, 250, 244)),
            (CARD_Y + 2, 1, 0.70, 66, (250, 170, 62), (255, 250, 244)), (STACK_Y - 4, -1, 0.2, 80, (255, 250, 244), CORAL),
            (H - 44, 1, 0.4, 70, CORAL, (60, 64, 84)), (H - 30, -1, 0.85, 54, (250, 170, 62), CORAL)]
    for y, way, start, length, body, patch in fish:
        p = (start + t) % 1
        x = -90 + (W + 180) * (p if way > 0 else 1 - p)
        bob = 12 * math.sin(TAU * (2 * p))
        tilt = math.atan(12 * 2 * TAU * math.cos(TAU * 2 * p) / (W + 180))
        koi(d, x, y + bob, tilt if way > 0 else math.pi - tilt, length, body, patch, t * 3)
    for _ in range(34):  # bubbles
        x, start, r = rng.randint(0, W), rng.random(), rng.randint(2, 6)
        p = (start + t) % 1
        y = H - (H - HERO_H) * p
        bx = x + 6 * math.sin(TAU * (t * 2 + start))
        d.ellipse((bx - r, y - r, bx + r, y + r), outline=(255, 255, 255, int(220 * math.sin(math.pi * p))), width=2)
    for i in range(30):  # plants swaying in the corners
        x = rng.choice((rng.randint(-5, 62), rng.randint(W - 62, W + 5)))
        tall = rng.randint(50, 150)
        pts = [(x + math.sin(TAU * t + i + k / 3) * k * 1.6, H - tall * k / 9) for k in range(10)]
        d.line(pts, fill=(*mix((74, 170, 134), (170, 220, 130), rng.random()), 235), width=7, joint="curve")
    page.paste(layer, (0, 0), layer)


def breathe(frame, art, box, rise):
    """Stretch a sitting or sleeping cat upwards by a few pixels, anchored at its base."""
    if not rise:
        return
    cat = art.crop(box)
    w, h = cat.size
    tall = cat.resize((w, h + rise), Image.BICUBIC).crop((0, rise, w, h + rise))
    soft = Image.new("L", (w, h))
    ImageDraw.Draw(soft).ellipse((12, 8, w - 12, h - 8), fill=255)
    frame.paste(tall, box[:2], soft.filter(ImageFilter.GaussianBlur(6)))


def along_path(k):
    """Point and heading on the cubic curve FISH_PATH."""
    a, b, c, e = FISH_PATH
    m = 1 - k
    point = [m**3 * a[i] + 3 * m * m * k * b[i] + 3 * m * k * k * c[i] + k**3 * e[i] for i in (0, 1)]
    slope = [3 * m * m * (b[i] - a[i]) + 6 * m * k * (c[i] - b[i]) + 3 * k * k * (e[i] - c[i]) for i in (0, 1)]
    return point, math.atan2(slope[1], slope[0])


def hero_frame(art, mask, t):
    frame = art.copy()
    moved = art.copy()
    for y in range(375, art.height, 2):  # a slow, shallow swell
        dx = round(3 * math.sin(TAU * (y / 30 - t)) * min(1, (y - 375) / 200))
        moved.paste(art.crop((560, y, 1400, y + 2)), (560 + dx, y))
    frame.paste(moved, (0, 0), mask)

    boat = art.crop((925, 468, 1150, 665))
    soft = Image.new("L", boat.size)
    ImageDraw.Draw(soft).ellipse((4, 4, boat.width - 4, boat.height - 4), fill=255)
    frame.paste(boat, (925, 468 + round(5 * math.sin(TAU * t))), soft.filter(ImageFilter.GaussianBlur(5)))

    wave = (1 - math.cos(TAU * t)) / 2
    breathe(frame, art, (255, 615, 445, 940), round(6 * wave))  # orange tabby
    breathe(frame, art, (105, 470, 280, 575), round(5 * wave))  # calico on the roof

    fx = Image.new("RGBA", art.size)
    d = ImageDraw.Draw(fx)
    rng = random.Random(5)
    for i in range(6):  # little red fish following the school
        (x, y), angle = along_path(i / 6 + (t / 6) % (1 / 6))
        koi(d, x + rng.randint(-26, 26), y + rng.randint(-18, 18), angle, 34 + 14 * (y - 590) / 450,
            (236, 106, 84), (246, 150, 116), t * 3 + i / 6)
    for offset in (0, 0.5):  # the kitten's paw
        p = (t + offset) % 1
        r = 10 + 56 * p
        d.ellipse((1280 - r, 880 - r * 0.36, 1280 + r, 880 + r * 0.36), outline=(*WHITE, int(240 * (1 - p))), width=4)
    for k in range(3):  # the calico dreams
        p = (t + k / 3) % 1
        alpha = int(255 * math.sin(math.pi * p))
        d.text((250 + 40 * p, 478 - 80 * p), "z", font=font(int(26 + 20 * p), 900), fill=(*WHITE, alpha),
               stroke_width=3, stroke_fill=(*NAVY, alpha))
    for _ in range(30):  # glints on the water
        x, y, phase = rng.randint(650, 1200), rng.randint(450, 960), rng.random()
        s = 12 * max(0, math.sin(TAU * (t + phase))) ** 3
        if s > 1:
            d.line((x - s, y, x + s, y), fill=(*WHITE, 255), width=3)
            d.line((x, y - s * 0.6, x, y + s * 0.6), fill=(*WHITE, 255), width=3)
    for _ in range(16):  # drifting petals
        x, start, phase = rng.randint(0, 1536), rng.random(), rng.random()
        p = (start + t) % 1
        px, py = x - 180 * p + 26 * math.sin(TAU * (t + phase)), 1060 * p - 20
        a = TAU * (t + phase)
        pts = [(px + math.cos(a + i * TAU / 5) * (13 if i % 2 == 0 else 7),
                py + math.sin(a + i * TAU / 5) * (13 if i % 2 == 0 else 7)) for i in range(5)]
        d.polygon(pts, fill=(255, 176, 208, 235))
    frame.paste(fx, (0, 0), fx)
    return frame.resize((W, HERO_H), Image.LANCZOS)


def stat_card(page, x, y, pairs, caption, accent):
    frost(page, (x, y, x + 216, y + 100), 22, 0.78)
    d = ImageDraw.Draw(page)
    d.line((x + 112, y + 16, x + 112, y + 66), fill=mix(accent, WHITE, 0.5), width=2)
    for dx, (label, value) in zip((18, 128), pairs):
        d.text((x + dx, y + 10), f"{value:,}", font=font(31, 900), fill=NAVY)
        d.text((x + dx, y + 50), label, font=font(13, 700), fill=SOFT)
    d.ellipse((x + 18, y + 77, x + 27, y + 86), fill=accent)
    d.text((x + 33, y + 72), caption, font=font(13, 800), fill=accent)


def interface(page, stats, t):
    active = streak = run = 0
    for week in stats["weeks"]:
        for _, count in week:
            active += count > 0
            run = run + 1 if count else 0
            streak = max(streak, run)

    frost(page, (24, 16, 816, 92), 38, 0.74)
    d = ImageDraw.Draw(page)
    d.ellipse((34, 24, 94, 84), fill=(214, 240, 255))
    cat_face(d, 64, 59, 0.45 <= t < 0.55)
    d.text((112, 21), "Salfyea", font=font(33, 900), fill=NAVY)
    d.text((113, 61), "Information Systems @ Universitas Indonesia", font=font(15, 700), fill=SOFT)
    d.rounded_rectangle((692, 36, 792, 72), 18, fill=CORAL)
    d.text((742, 53), "hello!", font=font(18, 900), fill=WHITE, anchor="mm")

    bob = round(4 * math.sin(TAU * t))
    stat_card(page, 20, 112 + bob, (("contributions", stats["contributions"]), ("repos", stats["repos"])),
              "live from GitHub", BLUE)
    stat_card(page, 604, 112 - bob, (("active days", active), ("day streak", streak)), "last 52 weeks", CORAL)

    d = ImageDraw.Draw(page)
    for i, (name, label, accent) in enumerate(BUTTONS):
        y = LINK_Y + 22 + round(7 * math.sin(TAU * (t + i / 4)))
        left = i * 210 + (24 if i == 0 else 10)
        right = i * 210 + (186 if i == 3 else 200)
        frost(page, (left, y, right, y + 58), 29, 0.84)
        d = ImageDraw.Draw(page)
        d.ellipse((left + 6, y + 6, left + 52, y + 52), fill=accent)
        icon(d, name, left + 29, y + 29)
        d.text(((left + 52 + right) / 2 - 3, y + 28), label, font=font(17, 800), fill=NAVY, anchor="mm")

    frost(page, (24, CITY_Y + 10, 816, CARD_Y - 10))
    d = ImageDraw.Draw(page)
    d.text((48, CITY_Y + 22), "Contributions", font=font(23, 900), fill=NAVY)
    d.text((792, CITY_Y + 30), f"{stats['contributions']:,} in the last 52 weeks", font=font(15, 700),
           fill=SOFT, anchor="ra")
    weeks = stats["weeks"][-53:]
    peak = max((c for w in weeks for _, c in w), default=0) or 1
    scan = t * 75 - 10
    for x, week in enumerate(weeks):
        lift = max(0, 1 - abs(x - scan) / 5)
        for day, count in week:
            colour = (190, 216, 236)
            if count:
                k = math.sqrt(count / peak)
                colour = (mix((150, 210, 244), (44, 112, 204), k / 0.7) if k < 0.7
                          else mix((44, 112, 204), CORAL, (k - 0.7) / 0.3))
            left, top = 48 + x * 14, CITY_Y + 62 + day * 17 - round(4 * lift)  # a wave runs across the tiles
            d.rounded_rectangle((left, top, left + 11, top + 13), 4, fill=mix(colour, TEAL, lift * 0.5))
    d.text((712, CARD_Y - 34), "less", font=font(11, 700), fill=SOFT, anchor="rm")
    for i, c in enumerate(((190, 216, 236), (150, 210, 244), (44, 112, 204), CORAL)):
        d.rounded_rectangle((718 + i * 14, CARD_Y - 40, 729 + i * 14, CARD_Y - 28), 3, fill=c)
    d.text((776, CARD_Y - 34), "more", font=font(11, 700), fill=SOFT, anchor="lm")

    cards = [((24, CARD_Y + 8, 412, STACK_Y - 8), "PantuLaut", ["WebGIS that reads sea level", "from satellite reflections."],
              "WebGIS", "visit site", TEAL),
             ((428, CARD_Y + 8, 816, STACK_Y - 8), "OtwPTN", ["Non-test (SNBP) admission prep", "for Indonesian public universities."],
              "Co-Founder", "otwptn.com", CORAL)]
    for i, (box, title, lines, language, action, accent) in enumerate(cards):
        frost(page, box)
        d = ImageDraw.Draw(page)
        x, y = box[0], box[1]
        if i == 0:
            satellite_scene(d, x + 18, y + 24, t)
        else:
            grad_cap(d, x + 18, y + 24, t)
        d.text((x + 112, y + 14), title, font=font(22, 900), fill=NAVY)
        for row, line in enumerate(lines):
            d.text((x + 112, y + 47 + row * 19), line, font=font(14, 600), fill=SOFT)
        d.ellipse((x + 112, y + 98, x + 122, y + 108), fill=accent)
        d.text((x + 128, y + 93), language, font=font(13, 800), fill=NAVY)
        d.text((box[2] - 42, y + 93), action, font=font(14, 900), fill=accent, anchor="ra")
        arrow(d, box[2] - 34 + round(3 * math.sin(TAU * t * 2)), y + 103, accent)

    frost(page, (24, STACK_Y + 8, 816, STACK_Y + 214))
    d = ImageDraw.Draw(page)
    d.text((48, STACK_Y + 20), "Toolkit", font=font(23, 900), fill=NAVY)
    index = 0
    for row, (label, items, accent) in enumerate(STACK):
        y = STACK_Y + 62 + row * 36
        d.text((48, y + 5), label, font=font(15, 800), fill=SOFT)
        x = 170
        for item in items:
            width = d.textlength(item, font=font(15, 800))
            lit = max(0, math.cos(TAU * (t - index / 9))) ** 8  # chips light up one by one
            d.rounded_rectangle((x, y, x + width + 28, y + 29), 14, fill=mix(mix(accent, WHITE, 0.82), accent, lit))
            d.text((x + 14, y + 4), item, font=font(15, 800), fill=mix(NAVY, WHITE, lit))
            x += width + 40
            index += 1
    d.text((420, H - 26), "thanks for stopping by  •  stats refresh daily", font=font(14, 800), fill=WHITE,
           anchor="mm", stroke_width=2, stroke_fill=(36, 100, 146))


def main():
    stats = json.loads((ROOT / "data" / "stats.json").read_text())
    art = Image.open(ASSETS / "scene_base.png").convert("RGB")
    mask = Image.new("L", art.size)
    ImageDraw.Draw(mask).polygon(WATER, fill=255)
    mask = mask.filter(ImageFilter.GaussianBlur(6))

    frames = []
    for f in range(N):
        t = f / N
        page = pond(hero_frame(art, mask, t))
        underwater(page, t)
        interface(page, stats, t)
        frames.append(page)

    # Palettes come from the artwork and fixed colours, never from the numbers, so unchanged slices stay identical.
    clean = pond(hero_frame(art, mask, 0))
    underwater(clean, 0)
    colours = (NAVY, SOFT, WHITE, BLUE, TEAL, CORAL, LEAF, PINK, (244, 251, 255), (190, 216, 236),
               (150, 210, 244), (44, 112, 204), (240, 156, 72), (255, 226, 238), (250, 170, 62), (60, 64, 84))
    swatch = Image.new("RGB", (len(colours), 1))
    swatch.putdata(colours)
    total = 0
    for name, box in SLICES.items():
        still = clean.crop(box)
        extra = max(12, still.height // 4)
        sample = Image.new("RGB", (still.width, still.height + extra))
        sample.paste(still, (0, 0))
        sample.paste(swatch.resize((still.width, extra), Image.NEAREST), (0, still.height))
        palette = sample.quantize(colors=255, method=Image.MEDIANCUT)
        out = [fr.crop(box).quantize(palette=palette, dither=Image.Dither.NONE) for fr in frames]
        path = ASSETS / f"{name}.gif"
        out[0].save(path, save_all=True, append_images=out[1:], duration=FRAME_MS, loop=0, optimize=True, disposal=1)
        total += path.stat().st_size
    frames[N // 3].save(ASSETS / "preview_full.png")
    print(f"{len(SLICES)} GIFs, {total / 1e6:.1f} MB total, page {W}x{H}")


if __name__ == "__main__":
    main()
