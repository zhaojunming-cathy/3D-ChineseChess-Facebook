import os
import math
import random
from PIL import Image, ImageDraw, ImageFont, ImageFilter

OUT_DIR = "/Users/zhaojunming/AntigravityWorkspace/Normal/xiangqi_3d/textures"
os.makedirs(OUT_DIR, exist_ok=True)

# Pick best available Chinese serif/calligraphy font on macOS
FONT_CANDIDATES = [
    ("/System/Library/Fonts/Supplemental/Songti.ttc", 1),  # Songti SC Bold
    ("/System/Library/Fonts/Supplemental/Songti.ttc", 0),
    ("/System/Library/Fonts/STHeiti Medium.ttc", 0),
    ("/Library/Fonts/Arial Unicode.ttf", 0),
]

def load_cn_font(size):
    for path, idx in FONT_CANDIDATES:
        if os.path.exists(path):
            try:
                return ImageFont.truetype(path, size=size, index=idx)
            except Exception:
                try:
                    return ImageFont.truetype(path, size=size)
                except Exception:
                    continue
    return ImageFont.load_default()

def add_fabric_grain(img, strength=14):
    px = img.load()
    w, h = img.size
    rng = random.Random(42)
    for y in range(h):
        weave_y = 1 if (y % 6 < 3) else -1
        for x in range(w):
            weave_x = 1 if (x % 6 < 3) else -1
            n = rng.randint(-strength // 2, strength // 2) + (weave_x + weave_y) * (strength // 3)
            r, g, b = px[x, y][:3]
            px[x, y] = (
                max(0, min(255, r + n)),
                max(0, min(255, g + n)),
                max(0, min(255, b + n)),
            )

def make_flag_texture(filename, char, bg_rgb, border_rgb, text_rgb, shadow_rgb):
    W, H = 512, 768
    img = Image.new("RGB", (W, H), bg_rgb)
    add_fabric_grain(img, strength=12)
    draw = ImageDraw.Draw(img)

    # Outer & inner ornate classical border
    pad = 26
    draw.rectangle([pad, pad, W - pad, H - pad], outline=border_rgb, width=14)
    draw.rectangle([pad + 22, pad + 22, W - pad - 22, H - pad - 22], outline=border_rgb, width=5)

    # Corner fretwork accents (回纹角花)
    cs = 46
    for cx, cy, sx, sy in [
        (pad + 22, pad + 22, 1, 1),
        (W - pad - 22, pad + 22, -1, 1),
        (pad + 22, H - pad - 22, 1, -1),
        (W - pad - 22, H - pad - 22, -1, -1),
    ]:
        draw.rectangle(
            [min(cx, cx + sx * cs), min(cy, cy + sy * cs), max(cx, cx + sx * cs), max(cy, cy + sy * cs)],
            outline=border_rgb,
            width=5,
        )

    # Central medallion ring
    cx, cy, rad = W // 2, int(H * 0.48), 168
    draw.ellipse([cx - rad, cy - rad, cx + rad, cy + rad], outline=border_rgb, width=8)
    draw.ellipse([cx - rad + 14, cy - rad + 14, cx + rad - 14, cy + rad - 14], outline=border_rgb, width=3)

    # Bold Chinese calligraphy character
    font = load_cn_font(230)
    bbox = draw.textbbox((0, 0), char, font=font)
    tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
    tx = cx - tw // 2 - bbox[0]
    ty = cy - th // 2 - bbox[1]

    # Subtle dark outline/shadow + bright gold/cream fill
    for ox, oy in [(-5, 5), (5, 5), (0, 7), (-4, -4), (4, -4)]:
        draw.text((tx + ox, ty + oy), char, font=font, fill=shadow_rgb)
    draw.text((tx, ty), char, font=font, fill=text_rgb)

    # Bottom tassel stripe pattern
    draw.line([(pad + 22, H - 96), (W - pad - 22, H - 96)], fill=border_rgb, width=6)
    for x in range(pad + 36, W - pad - 30, 28):
        draw.line([(x, H - 92), (x, H - pad - 26)], fill=border_rgb, width=5)

    img.save(os.path.join(OUT_DIR, filename), "PNG")

# Generate Red & Black faction banners
RED_FLAGS = [
    ("flag_red_shuai.png", "帥"),
    ("flag_red_shi.png", "仕"),
    ("flag_red_xiang.png", "相"),
    ("flag_red_che.png", "車"),
    ("flag_red_ma.png", "馬"),
    ("flag_red_pao.png", "炮"),
    ("flag_red_bing.png", "兵"),
]
BLACK_FLAGS = [
    ("flag_black_jiang.png", "將"),
    ("flag_black_shi.png", "士"),
    ("flag_black_xiang.png", "象"),
    ("flag_black_che.png", "車"),
    ("flag_black_ma.png", "馬"),
    ("flag_black_pao.png", "炮"),
    ("flag_black_zu.png", "卒"),
]

for fn, ch in RED_FLAGS:
    make_flag_texture(fn, ch, bg_rgb=(172, 32, 28), border_rgb=(228, 184, 72), text_rgb=(255, 244, 212), shadow_rgb=(75, 10, 8))

for fn, ch in BLACK_FLAGS:
    make_flag_texture(fn, ch, bg_rgb=(32, 34, 40), border_rgb=(196, 154, 86), text_rgb=(242, 214, 154), shadow_rgb=(10, 10, 12))


def make_opera_face(filename, role):
    """
    512x512 UV texture where central circle (256, 256, r=190) is the painted Peking Opera mask
    on the front of the wooden head, smoothly blending into carved oak wood around the perimeter.
    """
    S = 512
    wood_rgb = (176, 128, 78)
    img = Image.new("RGB", (S, S), wood_rgb)
    # Wood vertical grain
    px = img.load()
    rng = random.Random(101)
    for x in range(S):
        stripe = int(8 * math.sin(x * 0.11) + 4 * math.sin(x * 0.37))
        for y in range(S):
            n = rng.randint(-4, 4) + stripe
            px[x, y] = (
                max(0, min(255, wood_rgb[0] + n)),
                max(0, min(255, wood_rgb[1] + n)),
                max(0, min(255, wood_rgb[2] + n)),
            )

    mask = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(mask)
    cx, cy = 256, 256

    # Base painted mask oval
    base_colors = {
        "general": (212, 52, 42, 255),      # Guan-Yu / Noble crimson-white opera mask
        "guard": (250, 238, 226, 255),      # Dan clean porcelain white-ivory
        "minister": (242, 234, 220, 255),   # Bold 3-tile white/black/gold face
        "chariot": (198, 38, 32, 255),      # Fierce red/black shock warrior
        "cavalry": (246, 236, 222, 255),    # Wusheng heroic ivory face
        "cannoneer": (244, 230, 212, 255),  # Wuchou quirky wide-eyed face
        "soldier": (236, 214, 184, 255),    # Chou comical wooden face with white nose patch
    }
    fc = base_colors[role]
    # Wooden border groove around painted mask
    d.ellipse([cx - 178, cy - 196, cx + 178, cy + 196], fill=(92, 58, 30, 255))
    d.ellipse([cx - 168, cy - 186, cx + 168, cy + 186], fill=fc)

    if role == "general":
        # Golden forehead emblem + sweeping black/white phoenix brows + dignified eyes
        d.polygon([(cx, cy - 150), (cx - 26, cy - 105), (cx, cy - 75), (cx + 26, cy - 105)], fill=(230, 185, 65, 255))
        for s in (-1, 1):
            # Sweeping upward opera brow
            d.polygon([
                (cx + s * 22, cy - 58),
                (cx + s * 85, cy - 95),
                (cx + s * 145, cy - 125),
                (cx + s * 130, cy - 82),
                (cx + s * 30, cy - 38),
            ], fill=(24, 22, 22, 255))
            # White eye accent + pupil
            d.ellipse([cx + s * 68 - 38, cy - 28, cx + s * 68 + 38, cy + 12], fill=(250, 246, 238, 255), outline=(20, 20, 20, 255), width=6)
            d.ellipse([cx + s * 64 - 14, cy - 22, cx + s * 64 + 14, cy + 6], fill=(20, 18, 18, 255))
            d.ellipse([cx + s * 60 - 4, cy - 16, cx + s * 60 + 4, cy - 8], fill=(255, 255, 255, 255))
        # Nose bridge lines & mouth
        d.arc([cx - 55, cy + 58, cx + 55, cy + 125], start=200, end=340, fill=(24, 20, 20, 255), width=9)

    elif role == "guard":
        # Blush eye shadow (刀马旦胭脂) + cinnabar forehead dot + arched brows + cherry lips
        for s in (-1, 1):
            d.ellipse([cx + s * 72 - 52, cy - 62, cx + s * 72 + 52, cy + 28], fill=(232, 112, 118, 175))
            d.arc([cx + s * 68 - 48, cy - 86, cx + s * 68 + 48, cy - 26], start=195 if s == -1 else 215, end=325 if s == -1 else 345, fill=(32, 26, 26, 255), width=8)
            d.ellipse([cx + s * 68 - 32, cy - 28, cx + s * 68 + 32, cy + 12], fill=(255, 255, 255, 255), outline=(26, 22, 22, 255), width=6)
            d.ellipse([cx + s * 66 - 14, cy - 22, cx + s * 66 + 14, cy + 6], fill=(28, 22, 22, 255))
            d.ellipse([cx + s * 62 - 5, cy - 16, cx + s * 62 + 5, cy - 6], fill=(255, 255, 255, 255))
        d.ellipse([cx - 14, cy - 118, cx + 14, cy - 82], fill=(210, 36, 36, 255))
        d.ellipse([cx - 26, cy + 78, cx + 26, cy + 108], fill=(214, 38, 42, 255))

    elif role == "minister":
        # Heavy Black & Gold Three-Tile Jing mask (净角三块瓦)
        for s in (-1, 1):
            d.ellipse([cx + s * 76 - 68, cy - 92, cx + s * 76 + 68, cy + 32], fill=(28, 26, 28, 255))
            d.ellipse([cx + s * 70 - 34, cy - 32, cx + s * 70 + 34, cy + 14], fill=(252, 248, 240, 255))
            d.ellipse([cx + s * 68 - 15, cy - 24, cx + s * 68 + 15, cy + 6], fill=(20, 20, 20, 255))
        d.polygon([(cx - 32, cy - 170), (cx + 32, cy - 170), (cx + 18, cy - 45), (cx - 18, cy - 45)], fill=(218, 172, 54, 255))
        d.arc([cx - 72, cy + 56, cx + 72, cy + 146], start=195, end=345, fill=(28, 26, 28, 255), width=14)

    elif role == "chariot":
        # Fierce flame-patterned shock warrior face
        for s in (-1, 1):
            d.polygon([
                (cx + s * 18, cy - 52),
                (cx + s * 95, cy - 125),
                (cx + s * 148, cy - 75),
                (cx + s * 125, cy + 20),
                (cx + s * 28, cy + 12),
            ], fill=(24, 22, 24, 255))
            d.ellipse([cx + s * 72 - 36, cy - 36, cx + s * 72 + 36, cy + 18], fill=(255, 242, 195, 255))
            d.ellipse([cx + s * 70 - 16, cy - 26, cx + s * 70 + 16, cy + 6], fill=(22, 18, 18, 255))
        # Fierce grimace mouth
        d.rounded_rectangle([cx - 66, cy + 72, cx + 66, cy + 118], radius=14, fill=(250, 245, 235, 255), outline=(24, 20, 20, 255), width=8)
        for gx in (-32, 0, 32):
            d.line([(cx + gx, cy + 74), (cx + gx, cy + 116)], fill=(24, 20, 20, 255), width=5)

    elif role == "cavalry":
        # Heroic red-and-black spear rider mask
        d.polygon([(cx, cy - 148), (cx - 22, cy - 88), (cx, cy - 56), (cx + 22, cy - 88)], fill=(196, 36, 32, 255))
        for s in (-1, 1):
            d.polygon([(cx + s * 24, cy - 54), (cx + s * 128, cy - 102), (cx + s * 116, cy - 64), (cx + s * 30, cy - 34)], fill=(26, 24, 26, 255))
            d.ellipse([cx + s * 68 - 34, cy - 28, cx + s * 68 + 34, cy + 14], fill=(255, 255, 255, 255), outline=(24, 24, 24, 255), width=6)
            d.ellipse([cx + s * 66 - 14, cy - 20, cx + s * 66 + 14, cy + 8], fill=(22, 22, 22, 255))
            d.ellipse([cx + s * 105 - 18, cy + 25, cx + s * 105 + 18, cy + 60], fill=(208, 62, 54, 180))
        d.arc([cx - 48, cy + 68, cx + 48, cy + 118], start=20, end=160, fill=(32, 26, 26, 255), width=8)

    elif role == "cannoneer":
        # Big bug-eyed bombardier mask with soot rings & grin
        for s in (-1, 1):
            d.ellipse([cx + s * 72 - 54, cy - 58, cx + s * 72 + 54, cy + 44], fill=(38, 34, 36, 255))
            d.ellipse([cx + s * 70 - 42, cy - 46, cx + s * 70 + 42, cy + 34], fill=(255, 252, 244, 255))
            d.ellipse([cx + s * 68 - 18, cy - 22, cx + s * 68 + 18, cy + 14], fill=(22, 20, 20, 255))
            d.ellipse([cx + s * 62 - 6, cy - 14, cx + s * 62 + 6, cy - 2], fill=(255, 255, 255, 255))
        # Red clown nose & mischievous grin
        d.ellipse([cx - 22, cy + 8, cx + 22, cy + 46], fill=(214, 48, 38, 255))
        d.chord([cx - 64, cy + 54, cx + 64, cy + 132], start=0, end=180, fill=(252, 248, 240, 255), outline=(28, 24, 24, 255), width=8)

    elif role == "soldier":
        # Classic Peking Opera Chou (丑角) white tofu-patch nose & big goofy eyes!
        d.rounded_rectangle([cx - 56, cy - 54, cx + 56, cy + 54], radius=26, fill=(252, 250, 245, 255), outline=(36, 30, 28, 255), width=5)
        for s in (-1, 1):
            # Goofy arched eyebrows
            d.arc([cx + s * 70 - 42, cy - 102, cx + s * 70 + 42, cy - 40], start=190, end=350, fill=(30, 26, 24, 255), width=9)
            # Big lively eyes
            d.ellipse([cx + s * 68 - 36, cy - 42, cx + s * 68 + 36, cy + 26], fill=(255, 255, 255, 255), outline=(26, 22, 20, 255), width=6)
            d.ellipse([cx + s * 64 - 16, cy - 22, cx + s * 64 + 16, cy + 10], fill=(22, 20, 20, 255))
            d.ellipse([cx + s * 58 - 6, cy - 14, cx + s * 58 + 6, cy - 2], fill=(255, 255, 255, 255))
            # Rosy cheeks
            d.ellipse([cx + s * 106 - 22, cy + 26, cx + s * 106 + 22, cy + 62], fill=(222, 76, 66, 195))
        # Happy determined smile
        d.arc([cx - 54, cy + 52, cx + 54, cy + 124], start=15, end=165, fill=(42, 24, 20, 255), width=10)

    # Soft feather outer rim of mask into oak wood
    out = Image.alpha_composite(img.convert("RGBA"), mask).convert("RGB")
    out.save(os.path.join(OUT_DIR, filename), "PNG")

for role in ["general", "guard", "minister", "chariot", "cavalry", "cannoneer", "soldier"]:
    make_opera_face(f"face_{role}.png", role)


def make_board_half_texture(filename, side_label):
    """
    Generates carved oak wood grain with engraved dark walnut Xiangqi grid lines (9 columns x 5 rows half-board),
    9-palace diagonals, and precision crosshairs for one half of the mechanical sand-table!
    """
    W, H = 1600, 900  # 8 grid intervals wide x 4 grid intervals deep + border padding
    base = (168, 122, 74)
    img = Image.new("RGB", (W, H), base)
    px = img.load()
    rng = random.Random(77 if side_label == "red" else 88)
    for y in range(H):
        grain = int(9 * math.sin(y * 0.045) + 5 * math.sin(y * 0.17))
        for x in range(W):
            knot = int(4 * math.sin(x * 0.012 + y * 0.02))
            n = rng.randint(-4, 4) + grain + knot
            px[x, y] = (
                max(0, min(255, base[0] + n)),
                max(0, min(255, base[1] + n)),
                max(0, min(255, base[2] + n)),
            )

    draw = ImageDraw.Draw(img)
    line_col = (64, 38, 18)
    gold_inlay = (196, 152, 76)

    # Grid coordinates: margin 120px left/right -> 8 intervals of 170px = 1360px (120..1480)
    # margin 110px top/bottom -> 4 intervals of 170px = 680px (110..790)
    x0, y0, step = 120, 110, 170
    x_end = x0 + 8 * step
    y_end = y0 + 4 * step

    # Outer double frame border around grid
    draw.rectangle([x0 - 18, y0 - 18, x_end + 18, y_end + 18], outline=line_col, width=7)
    draw.rectangle([x0 - 28, y0 - 28, x_end + 28, y_end + 28], outline=gold_inlay, width=3)

    # Horizontal & Vertical engraved grid lines
    for r in range(5):
        yy = y0 + r * step
        draw.line([(x0, yy), (x_end, yy)], fill=line_col, width=8)
    for c in range(9):
        xx = x0 + c * step
        draw.line([(xx, y0), (xx, y_end)], fill=line_col, width=8)

    # 9-Palace diagonals (columns 3..5, outer edge rows: rows 2..4 if red/bottom, rows 0..2 if black/top)
    if side_label == "red":
        pr0, pr1 = 2, 4
        cannon_row, pawn_row = 2, 1
    else:
        pr0, pr1 = 0, 2
        cannon_row, pawn_row = 2, 3

    draw.line([(x0 + 3 * step, y0 + pr0 * step), (x0 + 5 * step, y0 + pr1 * step)], fill=line_col, width=7)
    draw.line([(x0 + 5 * step, y0 + pr0 * step), (x0 + 3 * step, y0 + pr1 * step)], fill=line_col, width=7)

    # Corner L-mark crosshairs for Cannons (cols 1, 7) and Pawns (cols 0, 2, 4, 6, 8)
    def draw_crosshair(col, row):
        cx, cy = x0 + col * step, y0 + row * step
        gap, arm = 16, 32
        for sx in (-1, 1):
            if (col == 0 and sx == -1) or (col == 8 and sx == 1):
                continue
            for sy in (-1, 1):
                draw.line([(cx + sx * gap, cy + sy * gap), (cx + sx * (gap + arm), cy + sy * gap)], fill=line_col, width=6)
                draw.line([(cx + sx * gap, cy + sy * gap), (cx + sx * gap, cy + sy * (gap + arm))], fill=line_col, width=6)

    for c in (1, 7):
        draw_crosshair(c, cannon_row)
    for c in (0, 2, 4, 6, 8):
        draw_crosshair(c, pawn_row)

    img.save(os.path.join(OUT_DIR, filename), "PNG")

make_board_half_texture("board_half_red.png", "red")
make_board_half_texture("board_half_black.png", "black")
print("Generated all textures in:", OUT_DIR, "count:", len(os.listdir(OUT_DIR)))
