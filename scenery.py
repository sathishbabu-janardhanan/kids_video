"""Procedural flat-illustration scenes.

Used for stories that have no curated photo/AI art in ``assets/art/<id>/``.
Every scene is painted with Pillow at 2x and downsampled, which gives smooth
anti-aliased edges, and finished with a vignette and light grain so it reads as
a designed illustration rather than a plain drawing.

Only shapes are drawn here - never text (Pillow cannot shape Tamil).
"""
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageChops

BASE_W, BASE_H = 1920, 1080
SS = 2  # supersample factor

SKY_DAY = ((150, 214, 255), (226, 246, 255))
SKY_GOLD = ((255, 196, 120), (255, 238, 196))
SKY_STORM = ((96, 112, 138), (168, 184, 200))
SKY_DUSK = ((120, 108, 180), (255, 176, 132))


def _mix(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


def _gradient(size, top, bottom):
    width, height = size
    image = Image.new("RGB", (1, height))
    draw = ImageDraw.Draw(image)
    for y in range(height):
        draw.point((0, y), fill=_mix(top, bottom, y / float(height - 1)))
    return image.resize((width, height), Image.BILINEAR)


def _rounded(draw, box, radius, fill, outline=None, width=1):
    draw.rounded_rectangle(box, radius=radius, fill=fill, outline=outline, width=width)


def _blob(draw, cx, cy, rx, ry, fill):
    draw.ellipse((cx - rx, cy - ry, cx + rx, cy + ry), fill=fill)


def _shadow(layer, cx, cy, rx, ry, alpha=60):
    shadow = Image.new("RGBA", layer.size, (0, 0, 0, 0))
    ImageDraw.Draw(shadow).ellipse(
        (cx - rx, cy - ry, cx + rx, cy + ry), fill=(20, 20, 30, alpha))
    shadow = shadow.filter(ImageFilter.GaussianBlur(18 * SS))
    layer.alpha_composite(shadow)


def _hills(draw, base_y, colour, amp, width, step, offset=0):
    points = [(0, base_y + amp)]
    x = 0
    up = True
    while x < width:
        x += step
        points.append((x, base_y + (amp if up else -amp * 0.4) + offset))
        up = not up
    points += [(width, base_y + amp), (width, width), (0, width)]
    draw.polygon(points, fill=colour)


def _sun(layer, cx, cy, radius, colour=(255, 248, 214)):
    glow = Image.new("RGBA", layer.size, (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow)
    for step in range(6, 0, -1):
        r = radius * (1 + step * 0.35)
        gd.ellipse((cx - r, cy - r, cx + r, cy + r),
                   fill=(colour[0], colour[1], colour[2], 16))
    glow = glow.filter(ImageFilter.GaussianBlur(30 * SS))
    layer.alpha_composite(glow)
    d = ImageDraw.Draw(layer)
    d.ellipse((cx - radius, cy - radius, cx + radius, cy + radius), fill=colour)


def _cloud(draw, cx, cy, scale, colour=(255, 255, 255)):
    _blob(draw, cx, cy, 90 * scale, 46 * scale, colour)
    _blob(draw, cx - 70 * scale, cy + 14 * scale, 60 * scale, 34 * scale, colour)
    _blob(draw, cx + 76 * scale, cy + 10 * scale, 66 * scale, 36 * scale, colour)
    _blob(draw, cx + 18 * scale, cy - 26 * scale, 56 * scale, 40 * scale, colour)


def _tree(draw, x, ground, height, canopy, trunk=(122, 84, 58), wind=0):
    top = ground - height
    trunk_w = max(18, int(height * 0.09))
    draw.polygon([
        (x - trunk_w, ground), (x + trunk_w, ground),
        (x + trunk_w * 0.55 + wind, top + height * 0.32),
        (x - trunk_w * 0.55 + wind, top + height * 0.32),
    ], fill=trunk)
    cx = x + wind
    cy = top + height * 0.3
    r = height * 0.42
    _blob(draw, cx, cy, r, r * 0.86, canopy)
    _blob(draw, cx - r * 0.62, cy + r * 0.28, r * 0.62, r * 0.56, canopy)
    _blob(draw, cx + r * 0.64, cy + r * 0.22, r * 0.66, r * 0.58, canopy)
    _blob(draw, cx, cy - r * 0.52, r * 0.7, r * 0.55, canopy)


def _finish(layer, output, vignette=0.35, grain=5):
    width, height = BASE_W, BASE_H
    image = layer.convert("RGB").resize((width, height), Image.LANCZOS)

    mask = Image.new("L", (width, height), 0)
    md = ImageDraw.Draw(mask)
    md.ellipse((-width * 0.30, -height * 0.34, width * 1.30, height * 1.34), fill=255)
    mask = mask.filter(ImageFilter.GaussianBlur(160))
    dark = Image.new("RGB", (width, height), (12, 10, 20))
    image = Image.composite(image, Image.blend(image, dark, vignette), mask)

    if grain:
        noise = Image.effect_noise((width, height), grain).convert("RGB")
        image = Image.blend(image, ImageChops.add(image, noise, scale=2.0), 0.08)

    Path(output).parent.mkdir(parents=True, exist_ok=True)
    image.save(output, quality=92)
    return output
def _parrot(draw, cx, cy, s, body=(72, 176, 96), wing=(44, 132, 72), belly=(190, 240, 168)):
    """A bright green parrot, facing left. ``s`` is roughly its height."""
    # tail
    draw.polygon([(cx + s * 0.18, cy + s * 0.30), (cx + s * 0.62, cy + s * 0.74),
                  (cx + s * 0.34, cy + s * 0.44)], fill=wing)
    _blob(draw, cx, cy, s * 0.34, s * 0.42, body)
    _blob(draw, cx - s * 0.10, cy + s * 0.08, s * 0.20, s * 0.26, belly)
    # wing
    draw.ellipse((cx + s * 0.02, cy - s * 0.04, cx + s * 0.34, cy + s * 0.34), fill=wing)
    # head
    _blob(draw, cx - s * 0.18, cy - s * 0.40, s * 0.24, s * 0.24, body)
    # beak
    draw.polygon([(cx - s * 0.38, cy - s * 0.44), (cx - s * 0.62, cy - s * 0.36),
                  (cx - s * 0.38, cy - s * 0.28)], fill=(250, 170, 60))
    # eye
    _blob(draw, cx - s * 0.24, cy - s * 0.46, s * 0.045, s * 0.045, (28, 28, 32))
    # feet
    draw.line([(cx - s * 0.06, cy + s * 0.40), (cx - s * 0.06, cy + s * 0.52)],
              fill=(240, 160, 60), width=max(2, int(s * 0.05)))


def _cow(draw, cx, cy, s, body=(246, 240, 232), patch=(96, 72, 60), horn=(240, 226, 196)):
    """Gentle mother cow facing right. ``s`` is body length."""
    _blob(draw, cx, cy, s * 0.52, s * 0.34, body)             # body
    _blob(draw, cx + s * 0.10, cy - s * 0.06, s * 0.18, s * 0.13, patch)
    _blob(draw, cx - s * 0.20, cy + s * 0.10, s * 0.12, s * 0.09, patch)
    for dx in (-s * 0.34, -s * 0.10, s * 0.20, s * 0.40):      # legs
        draw.rounded_rectangle((cx + dx - s * 0.05, cy + s * 0.24,
                                cx + dx + s * 0.05, cy + s * 0.62),
                               radius=int(s * 0.04), fill=_mix(body, (0, 0, 0), 0.12))
    # neck + head
    draw.polygon([(cx + s * 0.38, cy - s * 0.10), (cx + s * 0.66, cy - s * 0.40),
                  (cx + s * 0.74, cy - s * 0.18), (cx + s * 0.48, cy + s * 0.10)], fill=body)
    _blob(draw, cx + s * 0.70, cy - s * 0.38, s * 0.20, s * 0.17, body)
    draw.polygon([(cx + s * 0.84, cy - s * 0.44), (cx + s * 1.00, cy - s * 0.36),
                  (cx + s * 0.84, cy - s * 0.28)], fill=(234, 178, 176))
    # ears + horns
    _blob(draw, cx + s * 0.60, cy - s * 0.50, s * 0.09, s * 0.055, _mix(body, patch, 0.4))
    draw.arc((cx + s * 0.62, cy - s * 0.62, cx + s * 0.76, cy - s * 0.44),
             300, 360, fill=horn, width=max(3, int(s * 0.05)))
    draw.arc((cx + s * 0.76, cy - s * 0.62, cx + s * 0.90, cy - s * 0.44),
             180, 240, fill=horn, width=max(3, int(s * 0.05)))
    # face
    _blob(draw, cx + s * 0.74, cy - s * 0.42, s * 0.035, s * 0.035, (40, 40, 44))
    draw.arc((cx + s * 0.70, cy - s * 0.36, cx + s * 0.84, cy - s * 0.26),
             20, 150, fill=(150, 120, 110), width=max(2, int(s * 0.025)))
    # tail
    draw.line([(cx - s * 0.50, cy - s * 0.10), (cx - s * 0.62, cy + s * 0.22)],
              fill=_mix(body, patch, 0.5), width=max(3, int(s * 0.05)))


def _calf(draw, cx, cy, s, body=(250, 236, 222), patch=(168, 128, 104)):
    """Small calf facing left. ``s`` is body length."""
    _blob(draw, cx, cy, s * 0.46, s * 0.30, body)
    _blob(draw, cx - s * 0.08, cy - s * 0.06, s * 0.16, s * 0.12, patch)
    for dx in (-s * 0.28, -s * 0.04, s * 0.18, s * 0.34):
        draw.rounded_rectangle((cx + dx - s * 0.045, cy + s * 0.20,
                                cx + dx + s * 0.045, cy + s * 0.54),
                               radius=int(s * 0.04), fill=_mix(body, (0, 0, 0), 0.10))
    draw.polygon([(cx - s * 0.34, cy - s * 0.08), (cx - s * 0.60, cy - s * 0.36),
                  (cx - s * 0.68, cy - s * 0.14), (cx - s * 0.44, cy + s * 0.10)], fill=body)
    _blob(draw, cx - s * 0.64, cy - s * 0.34, s * 0.18, s * 0.15, body)
    draw.polygon([(cx - s * 0.78, cy - s * 0.40), (cx - s * 0.92, cy - s * 0.32),
                  (cx - s * 0.78, cy - s * 0.24)], fill=(238, 186, 184))
    _blob(draw, cx - s * 0.56, cy - s * 0.44, s * 0.075, s * 0.05, _mix(body, patch, 0.4))
    _blob(draw, cx - s * 0.68, cy - s * 0.38, s * 0.032, s * 0.032, (40, 40, 44))
    draw.arc((cx - s * 0.74, cy - s * 0.32, cx - s * 0.60, cy - s * 0.22),
             30, 160, fill=(150, 120, 110), width=max(2, int(s * 0.022)))
    draw.line([(cx + s * 0.44, cy - s * 0.08), (cx + s * 0.56, cy + s * 0.18)],
              fill=_mix(body, patch, 0.5), width=max(2, int(s * 0.04)))


def _watering_can(draw, x, y, s, colour=(206, 128, 74)):
    _rounded(draw, (x - s * 0.5, y - s * 0.7, x + s * 0.5, y + s * 0.6), int(s * 0.14), colour)
    draw.polygon([(x + s * 0.45, y - s * 0.55), (x + s * 1.05, y - s * 0.90),
                  (x + s * 1.12, y - s * 0.74), (x + s * 0.48, y - s * 0.30)],
                 fill=_mix(colour, (0, 0, 0), 0.12))
    draw.arc((x - s * 0.42, y - s * 1.10, x + s * 0.42, y - s * 0.20),
             200, 340, fill=_mix(colour, (0, 0, 0), 0.2), width=max(3, int(s * 0.09)))
    for dx in (0.02, 0.10, 0.18):
        draw.line([(x + s * 1.02, y - s * 0.80),
                   (x + s * (0.85 + dx), y + s * 0.30)],
                  fill=(150, 210, 255, 160), width=max(2, int(s * 0.035)))


def _mangoes(draw, cx, cy, s, count=5, colour=(255, 198, 62)):
    import math
    for i in range(count):
        angle = math.radians(-40 + i * 20)
        mx = cx + math.cos(angle) * s * 0.55
        my = cy + math.sin(angle) * s * 0.30 + s * 0.18
        _blob(draw, mx, my, s * 0.11, s * 0.14, _mix(colour, (255, 160, 40), i * 0.1))


def _flowers(draw, x0, x1, y, count=14, colour=(255, 178, 66)):
    step = (x1 - x0) / float(max(1, count))
    for i in range(count):
        fx = x0 + step * i + step * 0.3
        fy = y + ((i * 37) % 13) - 6
        draw.line([(fx, fy), (fx, fy + 18)], fill=(86, 138, 74), width=3)
        for k in range(5):
            import math
            a = math.radians(k * 72)
            _blob(draw, fx + math.cos(a) * 7, fy + math.sin(a) * 7, 6, 6,
                  _mix(colour, (255, 255, 255), 0.12))


def _rain(draw, width, height, count=260, colour=(210, 230, 255)):
    for i in range(count):
        x = (i * 137 + (i * i) % 61) % width
        y = (i * 89) % height
        draw.line([(x, y), (x - 12, y + 34)], fill=colour, width=3)


def _rainbow(layer, cx, cy, radius):
    colours = [(255, 96, 96), (255, 170, 80), (255, 226, 96),
               (120, 210, 130), (110, 176, 246), (150, 130, 226), (196, 150, 230)]
    d = ImageDraw.Draw(layer)
    for index, colour in enumerate(colours):
        r = radius - index * (radius * 0.055)
        d.arc((cx - r, cy - r, cx + r, cy + r), 200, 340,
              fill=colour, width=max(6, int(radius * 0.05)))


def _butterfly(draw, cx, cy, s, colour=(255, 160, 120)):
    _blob(draw, cx - s * 0.5, cy - s * 0.3, s * 0.5, s * 0.4, colour)
    _blob(draw, cx + s * 0.5, cy - s * 0.3, s * 0.5, s * 0.4, colour)
    _blob(draw, cx - s * 0.35, cy + s * 0.25, s * 0.35, s * 0.28, _mix(colour, (255, 255, 255), 0.3))
    _blob(draw, cx + s * 0.35, cy + s * 0.25, s * 0.35, s * 0.28, _mix(colour, (255, 255, 255), 0.3))
    draw.rounded_rectangle((cx - s * 0.06, cy - s * 0.5, cx + s * 0.06, cy + s * 0.5),
                           radius=int(s * 0.05), fill=(70, 56, 48))
def _base(top_sky, bottom_sky, ground_colour=(122, 176, 96)):
    width, height = BASE_W * SS, BASE_H * SS
    layer = Image.new("RGBA", (width, height))
    layer.paste(_gradient((width, height), top_sky, bottom_sky), (0, 0))
    return layer


def _ground(draw, width, height, y, colour=(122, 176, 96), darker=(96, 148, 78)):
    draw.rectangle((0, y, width, height), fill=colour)
    draw.rectangle((0, y, width, y + int(height * 0.012)), fill=darker)
    # soft rolling tufts
    for i in range(26):
        tx = int(width * (i / 26.0)) + 20
        _blob(draw, tx, y + int(height * 0.03) + (i % 3) * 12,
              int(width * 0.03), int(height * 0.012), _mix(colour, darker, 0.35))


def mango_scene(index, output):
    """Scenes for 'paattiyin-maamaram' (paati + parrot + mango tree)."""
    width, height = BASE_W * SS, BASE_H * SS
    ground = int(height * 0.78)

    dusk = index == 8
    storm = False
    sky = SKY_DUSK if dusk else SKY_DAY
    layer = _base(*sky)
    _sun(layer, int(width * (0.30 if dusk else 0.82)),
         int(height * (0.52 if dusk else 0.20)), int(height * 0.075),
         (255, 210, 150) if dusk else (255, 248, 214))
    draw = ImageDraw.Draw(layer)
    if not dusk:
        _cloud(draw, int(width * 0.22), int(height * 0.16), 1.2 * SS)
        _cloud(draw, int(width * 0.58), int(height * 0.11), 0.85 * SS)
    _hills(draw, ground, (154, 200, 148) if not dusk else (150, 130, 150),
           int(height * 0.05), width, int(width * 0.30))
    _ground(draw, width, height, ground,
            (128, 182, 100) if not dusk else (110, 132, 96))

    heights = [0.13, 0.15, 0.22, 0.26, 0.36, 0.42, 0.46, 0.46, 0.52]
    tree_h = int(height * heights[min(index, len(heights) - 1)])
    trunk_x = int(width * 0.44)
    canopy = (96, 178, 96) if not dusk else (84, 130, 96)

    _shadow(layer, trunk_x, ground + 6, tree_h * 0.30, tree_h * 0.055, 55)
    draw = ImageDraw.Draw(layer)
    _tree(draw, trunk_x, ground, tree_h, canopy,
          (128, 90, 62) if not dusk else (96, 70, 58))

    if index == 0:
        _rounded(draw, (int(width * 0.56), ground - int(height * 0.07),
                        int(width * 0.62), ground + int(height * 0.01)), 10,
                 (196, 120, 84))
    if index == 1:
        _watering_can(draw, int(width * 0.34), ground - int(height * 0.10),
                      int(height * 0.09))
    if index in (2, 3, 4, 6, 8):
        px = int(width * (0.66 if index != 4 else 0.30))
        py = ground - int(height * (0.12 if index != 4 else 0.30))
        _parrot(draw, px, py, int(height * 0.11))
    if index == 3 or index == 2:
        _flowers(draw, int(width * 0.05), int(width * 0.95), ground + int(height * 0.03),
                 count=16, colour=(255, 176, 72))
    if index >= 5:
        # blossoms, then fruit
        import random as _random
        rng = _random.Random(7)
        for _ in range(26 if index == 5 else 10):
            bx = trunk_x + rng.randint(-int(tree_h * 0.5), int(tree_h * 0.5))
            by = ground - tree_h + rng.randint(0, int(tree_h * 0.62))
            _blob(draw, bx, by, 9 * SS, 7 * SS,
                  (255, 244, 214) if index == 5 else (255, 200, 70))
    if index in (4, 7):
        _butterfly(draw, int(width * 0.72), int(height * 0.42), int(height * 0.03))
        _butterfly(draw, int(width * 0.20), int(height * 0.55), int(height * 0.024),
                   (170, 150, 250))
    if index == 7:
        _blob(draw, int(width * 0.64), ground + int(height * 0.02),
              9 * SS, 6 * SS, (110, 78, 54))
    if index == 8:
        # distant village huts
        for i, hx in enumerate((0.10, 0.17, 0.24)):
            cx = int(width * hx)
            draw.rectangle((cx, ground - int(height * 0.09), cx + int(width * 0.05), ground),
                           fill=(206, 176, 140))
            draw.polygon([(cx - int(width * 0.008), ground - int(height * 0.09)),
                          (cx + int(width * 0.025), ground - int(height * 0.15)),
                          (cx + int(width * 0.058), ground - int(height * 0.09))],
                         fill=(150, 96, 74))
    return _finish(layer, output, vignette=0.30 if not dusk else 0.42)


def meadow_scene(index, output):
    """Scenes for 'mazhaikku-bhayandha-kandru' (cow + calf + rain)."""
    width, height = BASE_W * SS, BASE_H * SS
    ground = int(height * 0.74)

    storm = index in (1, 2)
    rain = index in (6, 7)
    after = index in (8,)
    rainbow = index == 7
    closeup = index == 4

    if closeup:
        layer = _base((120, 170, 120), (60, 110, 70))
        draw = ImageDraw.Draw(layer)
        draw.polygon([(0, height), (width * 0.15, height * 0.25),
                      (width * 0.75, height * 0.55), (width, height)],
                     fill=(96, 168, 88))
        draw.polygon([(0, height), (width * 0.15, height * 0.25),
                      (width * 0.42, height * 0.38)], fill=(128, 196, 112))
        for i, (dx, dy, r) in enumerate(((0.30, 0.42, 0.055), (0.48, 0.55, 0.04),
                                         (0.40, 0.72, 0.032), (0.62, 0.66, 0.026))):
            _blob(draw, int(width * dx), int(height * dy),
                  int(width * r), int(width * r), (215, 240, 255))
            _blob(draw, int(width * (dx - 0.008)), int(height * (dy - 0.012)),
                  int(width * r * 0.42), int(width * r * 0.30), (255, 255, 255))
        return _finish(layer, output, vignette=0.34)

    sky = SKY_STORM if storm else (SKY_DUSK if after else SKY_DAY)
    layer = _base(*sky)
    draw = ImageDraw.Draw(layer)

    if storm:
        for cx, cy, sc in ((0.24, 0.16, 1.7), (0.62, 0.10, 1.4), (0.85, 0.22, 1.1)):
            _cloud(draw, int(width * cx), int(height * cy), sc * SS, (232, 238, 244))
        draw.polygon([(width * 0.70, height * 0.10), (width * 0.74, height * 0.22),
                      (width * 0.70, height * 0.30), (width * 0.66, height * 0.20)],
                     fill=(255, 244, 170))
    else:
        _sun(layer, int(width * 0.80), int(height * (0.24 if not after else 0.52)),
             int(height * 0.07), (255, 214, 160) if after else (255, 248, 214))
        draw = ImageDraw.Draw(layer)
        _cloud(draw, int(width * 0.20), int(height * 0.15), 1.15 * SS)
        _cloud(draw, int(width * 0.52), int(height * 0.10), 0.8 * SS)

    _hills(draw, ground, (150, 196, 146) if not storm else (128, 146, 140),
           int(height * 0.055), width, int(width * 0.26))
    grass = (124, 180, 96)
    if storm:
        grass = (106, 150, 92)
    elif after:
        grass = (132, 188, 104)
    _ground(draw, width, height, ground, grass, _mix(grass, (0, 0, 0), 0.2))

    if rainbow:
        _rainbow(layer, int(width * 0.5), int(height * 0.92), int(height * 0.62))
        draw = ImageDraw.Draw(layer)

    # wooden fence
    for i in range(9):
        fx = int(width * 0.02) + i * int(width * 0.055)
        draw.rectangle((fx, ground + int(height * 0.05),
                        fx + int(width * 0.012), ground + int(height * 0.20)),
                       fill=(196, 160, 116))
    draw.rectangle((0, ground + int(height * 0.09), int(width * 0.52), ground + int(height * 0.115)),
                   fill=(214, 178, 132))

    if index == 3:
        # dry patch under a big tree
        _shadow(layer, int(width * 0.30), ground + int(height * 0.02),
                int(width * 0.20), int(height * 0.03), 70)
        draw = ImageDraw.Draw(layer)
        _tree(draw, int(width * 0.16), ground - int(height * 0.02),
              int(height * 0.34), (110, 168, 96))
        draw.ellipse((int(width * 0.12), ground - int(height * 0.02),
                      int(width * 0.52), ground + int(height * 0.10)),
                     fill=(206, 186, 128))
        _cow(draw, int(width * 0.60), ground - int(height * 0.02), int(height * 0.17))
        _calf(draw, int(width * 0.80), ground + int(height * 0.01), int(height * 0.11))
    elif index in (0, 2, 5):
        _tree(draw, int(width * 0.12), ground, int(height * 0.30), (104, 164, 92))
        _cow(draw, int(width * 0.52), ground - int(height * 0.03), int(height * 0.18))
        _calf(draw, int(width * 0.74), ground, int(height * 0.115))
        if index == 5:
            for i in range(20):
                _blob(draw, int(width * (0.20 + i * 0.03)),
                      ground + int(height * 0.06) + (i % 3) * 14,
                      5 * SS, 4 * SS, (230, 246, 255))
    elif index in (6, 7, 8):
        _tree(draw, int(width * 0.10), ground, int(height * 0.30), (100, 160, 90))
        _cow(draw, int(width * 0.46), ground - int(height * 0.03), int(height * 0.18))
        _calf(draw, int(width * 0.70), ground, int(height * 0.12))
    elif index == 1:
        _tree(draw, int(width * 0.13), ground, int(height * 0.30), (92, 150, 86), wind=-18 * SS)
        _cow(draw, int(width * 0.50), ground - int(height * 0.03), int(height * 0.18))
        _calf(draw, int(width * 0.72), ground, int(height * 0.115))

    if index == 6:
        draw.ellipse((int(width * 0.14), ground + int(height * 0.10),
                      int(width * 0.40), ground + int(height * 0.19)),
                     fill=(150, 198, 214))
    if index == 7:
        draw.ellipse((int(width * 0.18), ground + int(height * 0.11),
                      int(width * 0.34), ground + int(height * 0.17)),
                     fill=(176, 216, 228))
    if rain or index == 5:
        _rain(draw, width, height, count=220 if rain else 120)
    return _finish(layer, output, vignette=0.30 if not storm else 0.44)


def render(story_id, index, output):
    """Paint the scene for a story if this module knows how. Returns path or None."""
    if story_id == "paattiyin-maamaram":
        return mango_scene(index, output)
    if story_id == "mazhaikku-bhayandha-kandru":
        return meadow_scene(index, output)
    return None
