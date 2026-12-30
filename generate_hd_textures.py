import os
import math
import random
from PIL import Image, ImageDraw, ImageFont, ImageFilter

OUT_DIR = "/Users/zhaojunming/AntigravityWorkspace/Normal/xiangqi_3d/textures_hd"
os.makedirs(OUT_DIR, exist_ok=True)

FONT_CANDIDATES = [
    ("/System/Library/Fonts/Supplemental/Songti.ttc", 1),
    ("/System/Library/Fonts/Supplemental/Songti.ttc", 0),
    ("/System/Library/Fonts/STHeiti Medium.ttc", 0),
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

def bezier_pts(p0, p1, p2, p3, steps=36):
    pts = []
    for i in range(steps + 1):
        t = i / steps
        mt = 1.0 - t
        x = mt**3 * p0[0] + 3 * mt**2 * t * p1[0] + 3 * mt * t**2 * p2[0] + t**3 * p3[0]
        y = mt**3 * p0[1] + 3 * mt**2 * t * p1[1] + 3 * mt * t**2 * p2[1] + t**3 * p3[1]
        pts.append((x, y))
    return pts

def draw_tapered_stroke(draw, pts, w_start, w_end, color):
    n = len(pts)
    for i in range(n):
        t = i / max(1, n - 1)
        r = (w_start * (1.0 - t) + w_end * t) * 0.5
        if r > 0.4:
            x, y = pts[i]
            draw.ellipse([x - r, y - r, x + r, y + r], fill=color)

def make_wood_bump_and_albedo():
    """Generates tileable fine carved oak wood albedo & bump maps (512x512)."""
    S = 512
    alb = Image.new("RGB", (S, S))
    bmp = Image.new("L", (S, S))
    pa, pb = alb.load(), bmp.load()
    rng = random.Random(303)
    for y in range(S):
        for x in range(S):
            v = (
                math.sin(x * 0.08 + 1.4 * math.sin(y * 0.015)) * 0.45
                + math.sin(x * 0.24 + y * 0.01) * 0.25
                + math.sin(x * 0.65) * 0.15
            )
            n = rng.uniform(-0.12, 0.12)
            g = max(0.0, min(1.0, 0.5 + (v + n) * 0.42))
            pa[x, y] = (
                int(142 + g * 52),
                int(94 + g * 42),
                int(50 + g * 26),
            )
            pb[x, y] = int(g * 255)
    alb.save(os.path.join(OUT_DIR, "wood_oak_albedo.png"))
    bmp.save(os.path.join(OUT_DIR, "wood_grain_bump.png"))

    # Lamellar scale armor bump texture (山文甲/鱼鳞札甲凹凸贴图)
    arm_bmp = Image.new("L", (S, S), 128)
    d = ImageDraw.Draw(arm_bmp)
    row_h, col_w = 32, 32
    for row in range(S // row_h + 2):
        y0 = row * row_h
        offset = (col_w // 2) if (row % 2) else 0
        for col in range(-1, S // col_w + 2):
            x0 = col * col_w + offset
            d.rounded_rectangle([x0 + 2, y0 + 2, x0 + col_w - 2, y0 + row_h + 8], radius=10, fill=215, outline=55, width=3)
            d.ellipse([x0 + col_w // 2 - 3, y0 + 9, x0 + col_w // 2 + 3, y0 + 15], fill=250)
    arm_bmp = arm_bmp.filter(ImageFilter.GaussianBlur(radius=1.0))
    arm_bmp.save(os.path.join(OUT_DIR, "armor_scales_bump.png"))

make_wood_bump_and_albedo()


def make_hd_opera_face(filename, role):
    """
    2x Supersampled (1024->512) authentic Chinese Peking Opera painted face mask (京剧脸谱).
    Designed to wrap cleanly onto a 3D sculpted head with 3D brow ridge and nose bridge!
    """
    SS = 1024
    wood_base = Image.open(os.path.join(OUT_DIR, "wood_oak_albedo.png")).resize((SS, SS), Image.Resampling.BILINEAR)
    canvas = wood_base.convert("RGBA")

    mask = Image.new("RGBA", (SS, SS), (0, 0, 0, 0))
    d = ImageDraw.Draw(mask)
    cx, cy = 512, 512

    # Subtle carved border groove + porcelain lacquer face base
    PALETTES = {
        "general":   {"base": (196, 34, 28, 255),  "cheek": (162, 22, 18, 180)},   # 关公红脸重枣色
        "guard":     {"base": (250, 238, 228, 255),"cheek": (232, 92, 108, 165)},  # 刀马旦粉白胭脂
        "minister":  {"base": (244, 236, 222, 255),"cheek": (210, 175, 130, 90)},  # 净角三块瓦白底黑金
        "chariot":   {"base": (188, 30, 24, 255),  "cheek": (130, 16, 14, 190)},   # 暴烈红黑花脸
        "cavalry":   {"base": (248, 238, 224, 255),"cheek": (222, 74, 62, 135)},   # 武生俊朗白底红纹
        "cannoneer": {"base": (242, 226, 204, 255),"cheek": (212, 86, 56, 140)},   # 武丑火器手脸谱
        "soldier":   {"base": (234, 202, 164, 255),"cheek": (224, 78, 64, 165)},   # 丑角木肤色+白豆腐块
    }
    pal = PALETTES[role]
    d.ellipse([cx - 375, cy - 415, cx + 375, cy + 415], fill=(72, 42, 20, 255))
    d.ellipse([cx - 358, cy - 398, cx + 358, cy + 398], fill=pal["base"])

    # Soft airbrushed cheek / temple shading layer
    shade = Image.new("RGBA", (SS, SS), (0, 0, 0, 0))
    sd = ImageDraw.Draw(shade)
    for s in (-1, 1):
        sd.ellipse([cx + s * 175 - 125, cy - 45, cx + s * 175 + 125, cy + 165], fill=pal["cheek"])
    # Forehead & chin subtle warm highlight
    sd.ellipse([cx - 160, cy - 310, cx + 160, cy - 120], fill=(255, 248, 235, 45))
    shade = shade.filter(ImageFilter.GaussianBlur(radius=36))
    mask = Image.alpha_composite(mask, shade)
    d = ImageDraw.Draw(mask)

    INK = (20, 18, 20, 255)
    GOLD = (228, 182, 68, 255)
    CRIMSON = (198, 28, 28, 255)
    IVORY = (252, 248, 240, 255)

    def draw_phoenix_eye(s, ey_y=-35, slant=42, eye_w=96, eye_h=44, shadow_col=INK, iris_col=(36, 22, 18, 255)):
        ex = cx + s * 145
        # Dramatic sweeping opera outer eye liner (丹凤眼框)
        outer = bezier_pts(
            (cx + s * 56, cy + ey_y + 16),
            (ex - s * 20, cy + ey_y - eye_h * 1.45),
            (ex + s * 65, cy + ey_y - eye_h * 1.15 - slant),
            (ex + s * 148, cy + ey_y - slant * 1.45),
        )
        lower = bezier_pts(
            (cx + s * 56, cy + ey_y + 16),
            (ex - s * 10, cy + ey_y + eye_h * 1.15),
            (ex + s * 68, cy + ey_y + eye_h * 0.65 - slant * 0.4),
            (ex + s * 148, cy + ey_y - slant * 1.45),
        )
        d.polygon(outer + list(reversed(lower)), fill=shadow_col)

        # Crisp almond sclera inside
        in_top = bezier_pts(
            (cx + s * 74, cy + ey_y + 10),
            (ex - s * 12, cy + ey_y - eye_h * 0.85),
            (ex + s * 45, cy + ey_y - eye_h * 0.72 - slant * 0.45),
            (ex + s * 98, cy + ey_y - slant * 0.65),
        )
        in_bot = bezier_pts(
            (cx + s * 74, cy + ey_y + 10),
            (ex - s * 6, cy + ey_y + eye_h * 0.78),
            (ex + s * 48, cy + ey_y + eye_h * 0.45 - slant * 0.2),
            (ex + s * 98, cy + ey_y - slant * 0.65),
        )
        d.polygon(in_top + list(reversed(in_bot)), fill=IVORY)

        # Rich layered iris + pupil + dual specular catchlights!
        ix, iy = ex + s * 2, cy + ey_y - slant * 0.16
        ir = int(eye_h * 0.68)
        d.ellipse([ix - ir, iy - ir, ix + ir, iy + ir], fill=iris_col)
        pr = int(ir * 0.58)
        d.ellipse([ix - pr, iy - pr, ix + pr, iy + pr], fill=(12, 10, 12, 255))
        d.ellipse([ix - s * 8 - 8, iy - 12, ix - s * 8 + 4, iy], fill=(255, 255, 255, 255))
        d.ellipse([ix + s * 8 - 3, iy + 4, ix + s * 8 + 5, iy + 12], fill=(255, 255, 255, 200))

    if role == "general":
        # Guan-Yu / Grand Marshal Mask: Golden forehead flame emblem, silkworm sweeping brows, phoenix eyes, noble frown lines
        d.polygon([(cx, cy - 315), (cx - 46, cy - 205), (cx, cy - 130), (cx + 46, cy - 205)], fill=GOLD)
        d.polygon([(cx, cy - 285), (cx - 24, cy - 205), (cx, cy - 158), (cx + 24, cy - 205)], fill=IVORY)
        for s in (-1, 1):
            # White accent under-brow + sweeping ink silkworm brow (卧蚕眉)
            brow_w = bezier_pts((cx + s * 42, cy - 102), (cx + s * 135, cy - 188), (cx + s * 235, cy - 225), (cx + s * 310, cy - 275))
            draw_tapered_stroke(d, brow_w, 42, 10, IVORY)
            brow = bezier_pts((cx + s * 40, cy - 110), (cx + s * 135, cy - 196), (cx + s * 235, cy - 232), (cx + s * 312, cy - 282))
            draw_tapered_stroke(d, brow, 34, 6, INK)
            draw_phoenix_eye(s, ey_y=-34, slant=46, eye_w=100, eye_h=40)
            # Heroic nasolabial lines (法令纹)
            nl = bezier_pts((cx + s * 52, cy + 56), (cx + s * 98, cy + 108), (cx + s * 124, cy + 175), (cx + s * 112, cy + 235))
            draw_tapered_stroke(d, nl, 14, 4, INK)
        # Stern dignified mouth with gold/black mustache arch
        m_arch = bezier_pts((cx - 135, cy + 205), (cx - 55, cy + 142), (cx + 55, cy + 142), (cx + 135, cy + 205))
        draw_tapered_stroke(d, m_arch, 22, 22, INK)

    elif role == "guard":
        # Daomadan (刀马旦) Warrior Maiden: Cinnabar lotus Huadian on forehead, willow-leaf brows, crimson-gold phoenix eyes, cherry lips
        # Lotus Huadian (花钿)
        d.polygon([(cx, cy - 255), (cx - 20, cy - 200), (cx, cy - 168), (cx + 20, cy - 200)], fill=CRIMSON)
        for s in (-1, 1):
            d.polygon([(cx + s * 14, cy - 200), (cx + s * 42, cy - 228), (cx + s * 36, cy - 186)], fill=GOLD)
            brow = bezier_pts((cx + s * 52, cy - 115), (cx + s * 135, cy - 178), (cx + s * 225, cy - 182), (cx + s * 288, cy - 210))
            draw_tapered_stroke(d, brow, 20, 4, (35, 22, 22, 255))
            draw_phoenix_eye(s, ey_y=-30, slant=44, eye_w=95, eye_h=46, shadow_col=(165, 26, 38, 255))
            # Delicate upper eyeliner over crimson shadow
            el = bezier_pts((cx + s * 64, cy - 20), (cx + s * 135, cy - 82), (cx + s * 205, cy - 75), (cx + s * 265, cy - 98))
            draw_tapered_stroke(d, el, 14, 3, INK)
        # Sculpted classical TANG/OPERA cherry bow lips
        d.ellipse([cx - 46, cy + 148, cx + 6, cy + 194], fill=(208, 26, 36, 255))
        d.ellipse([cx - 6, cy + 148, cx + 46, cy + 194], fill=(208, 26, 36, 255))
        d.chord([cx - 44, cy + 160, cx + 44, cy + 212], start=0, end=180, fill=(182, 18, 28, 255))
        d.line([(cx - 48, cy + 178), (cx + 48, cy + 178)], fill=(95, 10, 14, 255), width=4)

    elif role == "minister":
        # Heavy Jing Three-Tile Mask (净角黑金三块瓦脸谱): Bold black eye-tiles with gold trim, central golden spear-pillar, fierce frown
        d.polygon([(cx - 46, cy - 340), (cx + 46, cy - 340), (cx + 26, cy - 40), (cx - 26, cy - 40)], fill=GOLD)
        d.polygon([(cx - 26, cy - 320), (cx + 26, cy - 320), (cx + 14, cy - 55), (cx - 14, cy - 55)], fill=CRIMSON)
        for s in (-1, 1):
            # Massive black opera tile sweeping around eye & cheek
            d.ellipse([cx + s * 155 - 135, cy - 195, cx + s * 155 + 145, cy + 68], fill=INK)
            # White decorative cloud swirl inside black tile
            swirl = bezier_pts((cx + s * 62, cy - 118), (cx + s * 145, cy - 192), (cx + s * 245, cy - 180), (cx + s * 275, cy - 115))
            draw_tapered_stroke(d, swirl, 24, 6, IVORY)
            draw_phoenix_eye(s, ey_y=-35, slant=28, eye_w=92, eye_h=48)
            # Black beard/jaw side-tiles
            d.polygon([(cx + s * 68, cy + 95), (cx + s * 245, cy + 75), (cx + s * 285, cy + 245), (cx + s * 95, cy + 275)], fill=INK)
        # Fierce downturned Jing mouth
        m = bezier_pts((cx - 115, cy + 215), (cx - 55, cy + 145), (cx + 55, cy + 145), (cx + 115, cy + 215))
        draw_tapered_stroke(d, m, 28, 28, CRIMSON)
        draw_tapered_stroke(d, m, 12, 12, IVORY)

    elif role == "chariot":
        # Juggernaut Shock-Warrior Flame Mask (架子花脸烈焰脸谱): Black/gold flame brows, glaring tiger eyes, war-roar mouth
        d.ellipse([cx - 52, cy - 275, cx + 52, cy - 170], fill=GOLD)
        d.ellipse([cx - 32, cy - 255, cx + 32, cy - 190], fill=INK)
        for s in (-1, 1):
            flame = bezier_pts((cx + s * 36, cy - 88), (cx + s * 120, cy - 235), (cx + s * 235, cy - 165), (cx + s * 295, cy - 275))
            draw_tapered_stroke(d, flame, 56, 10, INK)
            flame_g = bezier_pts((cx + s * 42, cy - 96), (cx + s * 122, cy - 220), (cx + s * 228, cy - 160), (cx + s * 282, cy - 252))
            draw_tapered_stroke(d, flame_g, 20, 4, GOLD)
            draw_phoenix_eye(s, ey_y=-28, slant=34, eye_w=96, eye_h=52, iris_col=(180, 110, 15, 255))
            # Cheek war-stripes
            st = bezier_pts((cx + s * 78, cy + 55), (cx + s * 165, cy + 62), (cx + s * 235, cy + 125), (cx + s * 265, cy + 195))
            draw_tapered_stroke(d, st, 26, 8, INK)
        # Fierce roaring tiger-fang grin
        d.rounded_rectangle([cx - 118, cy + 138, cx + 118, cy + 224], radius=28, fill=INK, outline=GOLD, width=8)
        d.rounded_rectangle([cx - 98, cy + 154, cx + 98, cy + 208], radius=16, fill=IVORY)
        for gx in (-48, 0, 48):
            d.line([(cx + gx, cy + 154), (cx + gx, cy + 208)], fill=INK, width=7)
        d.line([(cx - 98, cy + 181), (cx + 98, cy + 181)], fill=INK, width=6)

    elif role == "cavalry":
        # Wusheng Heroic Lancer (武生剑眉星目脸谱): Red spear-flame mark on brow, sharp sword-brows, resolute confident expression
        d.polygon([(cx, cy - 295), (cx - 32, cy - 195), (cx, cy - 145), (cx + 32, cy - 195)], fill=CRIMSON)
        d.polygon([(cx, cy - 265), (cx - 14, cy - 198), (cx, cy - 166), (cx + 14, cy - 198)], fill=GOLD)
        for s in (-1, 1):
            # Sharp sword-eyebrow (剑眉)
            d.polygon([
                (cx + s * 46, cy - 102),
                (cx + s * 155, cy - 156),
                (cx + s * 288, cy - 224),
                (cx + s * 262, cy - 168),
                (cx + s * 56, cy - 76),
            ], fill=INK)
            draw_phoenix_eye(s, ey_y=-28, slant=38, eye_w=96, eye_h=44)
        # Confident heroic smile line
        sm = bezier_pts((cx - 88, cy + 165), (cx - 36, cy + 195), (cx + 36, cy + 195), (cx + 88, cy + 165))
        draw_tapered_stroke(d, sm, 12, 12, (88, 28, 24, 255))

    elif role == "cannoneer":
        # Wuchou Bombardier (武丑火器手): Soot-rimmed expressive eyes, curled handlebar mustache, cheeky toothy grin!
        for s in (-1, 1):
            # Expressive bat-wing opera eye patch
            d.ellipse([cx + s * 145 - 105, cy - 122, cx + s * 145 + 105, cy + 72], fill=(34, 30, 32, 255))
            brow = bezier_pts((cx + s * 48, cy - 125), (cx + s * 125, cy - 195), (cx + s * 215, cy - 185), (cx + s * 265, cy - 135))
            draw_tapered_stroke(d, brow, 22, 8, IVORY)
            # Large lively round-almond eyes
            ex, ey = cx + s * 140, cy - 25
            d.ellipse([ex - 72, ey - 58, ex + 72, ey + 58], fill=IVORY, outline=GOLD, width=6)
            d.ellipse([ex - s * 6 - 34, ey - 34, ex - s * 6 + 34, ey + 34], fill=(24, 20, 20, 255))
            d.ellipse([ex - s * 16 - 11, ey - 20, ex - s * 16 + 7, ey - 2], fill=(255, 255, 255, 255))
            # Curled handlebar mustache!
            must = bezier_pts((cx + s * 12, cy + 122), (cx + s * 78, cy + 105), (cx + s * 145, cy + 165), (cx + s * 185, cy + 118))
            draw_tapered_stroke(d, must, 24, 6, INK)
        # Cinnabar nose tip & mischievous grin
        d.ellipse([cx - 38, cy + 30, cx + 38, cy + 92], fill=CRIMSON)
        d.ellipse([cx - 14, cy + 42, cx + 6, cy + 58], fill=(255, 180, 170, 200))
        d.chord([cx - 95, cy + 126, cx + 95, cy + 242], start=0, end=180, fill=IVORY, outline=INK, width=12)

    elif role == "soldier":
        # Classic Peking Opera Chou (丑角腰子白豆腐块脸谱): Kidney/butterfly white nose-bridge patch with black ink border, expressive comic brows & plucky grin!
        # Sculpted butterfly/cloud white patch across nose & inner cheeks
        d.rounded_rectangle([cx - 118, cy - 92, cx + 118, cy + 112], radius=54, fill=IVORY, outline=INK, width=12)
        d.ellipse([cx - 72, cy - 122, cx + 72, cy + 30], fill=IVORY)
        arc_top = bezier_pts((cx - 75, cy - 86), (cx - 35, cy - 135), (cx + 35, cy - 135), (cx + 75, cy - 86))
        draw_tapered_stroke(d, arc_top, 12, 12, INK)
        for s in (-1, 1):
            # Expressive playful high-arched comic brows
            brow = bezier_pts((cx + s * 56, cy - 155), (cx + s * 125, cy - 228), (cx + s * 210, cy - 212), (cx + s * 255, cy - 150))
            draw_tapered_stroke(d, brow, 26, 8, INK)
            ex, ey = cx + s * 136, cy - 26
            d.ellipse([ex - 66, ey - 54, ex + 66, ey + 54], fill=IVORY, outline=INK, width=12)
            d.ellipse([ex - s * 10 - 32, ey - 32, ex - s * 10 + 32, ey + 32], fill=(22, 18, 18, 255))
            d.ellipse([ex - s * 18 - 11, ey - 18, ex - s * 18 + 7, ey], fill=(255, 255, 255, 255))
        # Cute red nose button & upbeat plucky grin
        d.ellipse([cx - 26, cy + 32, cx + 26, cy + 76], fill=(216, 62, 50, 255))
        d.chord([cx - 88, cy + 122, cx + 88, cy + 226], start=5, end=175, fill=(176, 36, 34, 255), outline=INK, width=12)
        d.chord([cx - 72, cy + 124, cx + 72, cy + 178], start=0, end=180, fill=IVORY)

    out = Image.alpha_composite(canvas, mask).convert("RGB")
    out = out.resize((512, 512), Image.Resampling.LANCZOS)
    out.save(os.path.join(OUT_DIR, filename), "PNG")

for role in ["general", "guard", "minister", "chariot", "cavalry", "cannoneer", "soldier"]:
    make_hd_opera_face(f"face_{role}.png", role)


def make_hd_flag_texture(filename, char, bg_rgb, inner_rgb, border_rgb, text_rgb, shadow_rgb):
    """
    Ornate Peking Opera embroidered battle flag (刺绣靠旗/令旗):
    Cloud-scroll border, flame/wave embroidery motifs, central dragon-pearl ring, bold calligraphy character.
    """
    W, H = 512, 768
    img = Image.new("RGB", (W, H), bg_rgb)
    draw = ImageDraw.Draw(img)

    # Rich inner brocade panel
    pad = 24
    draw.rectangle([pad, pad, W - pad, H - pad], fill=inner_rgb, outline=border_rgb, width=12)
    draw.rectangle([pad + 18, pad + 18, W - pad - 18, H - pad - 18], outline=border_rgb, width=4)

    # Subtle traditional cloud/diamond brocade background lattice
    lat_col = tuple(min(255, int(c * 1.14 + 8)) for c in inner_rgb)
    for y in range(pad + 30, H - 120, 48):
        for x in range(pad + 30, W - pad - 30, 48):
            draw.polygon([(x, y - 16), (x + 16, y), (x, y + 16), (x - 16, y)], outline=lat_col, width=2)

    # Ornate corner cloud-fretwork (如意云头角花)
    for cx0, cy0, sx, sy in [
        (pad + 24, pad + 24, 1, 1),
        (W - pad - 24, pad + 24, -1, 1),
        (pad + 24, H - 115, 1, -1),
        (W - pad - 24, H - 115, -1, -1),
    ]:
        for step_k, sz in [(56, 5), (36, 4)]:
            x1, y1 = cx0 + sx * step_k, cy0 + sy * step_k
            draw.rectangle([min(cx0, x1), min(cy0, y1), max(cx0, x1), max(cy0, y1)], outline=border_rgb, width=sz)

    # Double gold medallion with 8 radiating flame petals around center
    cx, cy, rad = W // 2, int(H * 0.44), 174
    for deg in range(0, 360, 30):
        a = math.radians(deg)
        px = cx + int((rad + 18) * math.cos(a))
        py = cy + int((rad + 18) * math.sin(a))
        draw.ellipse([px - 8, py - 8, px + 8, py + 8], fill=border_rgb)
    draw.ellipse([cx - rad, cy - rad, cx + rad, cy + rad], fill=bg_rgb, outline=border_rgb, width=10)
    draw.ellipse([cx - rad + 16, cy - rad + 16, cx + rad - 16, cy + rad - 16], outline=border_rgb, width=4)

    # Bold Chinese calligraphy character
    font = load_cn_font(236)
    bbox = draw.textbbox((0, 0), char, font=font)
    tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
    tx = cx - tw // 2 - bbox[0]
    ty = cy - th // 2 - bbox[1]

    for ox, oy in [(-6, 6), (6, 6), (0, 8), (-5, -5), (5, -5)]:
        draw.text((tx + ox, ty + oy), char, font=font, fill=shadow_rgb)
    draw.text((tx, ty), char, font=font, fill=text_rgb)

    # Embroidered wave-and-fringe lower border
    draw.line([(pad + 18, H - 108), (W - pad - 18, H - 108)], fill=border_rgb, width=7)
    for x in range(pad + 26, W - pad - 24, 22):
        draw.line([(x, H - 102), (x, H - pad - 22)], fill=border_rgb, width=5)
        draw.ellipse([x - 4, H - pad - 28, x + 4, H - pad - 20], fill=text_rgb)

    img.save(os.path.join(OUT_DIR, filename), "PNG")

RED_FLAGS = [
    ("flag_red_shuai.png", "帥"), ("flag_red_shi.png", "仕"), ("flag_red_xiang.png", "相"),
    ("flag_red_che.png", "車"), ("flag_red_ma.png", "馬"), ("flag_red_pao.png", "炮"), ("flag_red_bing.png", "兵"),
]
BLACK_FLAGS = [
    ("flag_black_jiang.png", "將"), ("flag_black_shi.png", "士"), ("flag_black_xiang.png", "象"),
    ("flag_black_che.png", "車"), ("flag_black_ma.png", "馬"), ("flag_black_pao.png", "炮"), ("flag_black_zu.png", "卒"),
]

for fn, ch in RED_FLAGS:
    make_hd_flag_texture(fn, ch, bg_rgb=(136, 18, 16), inner_rgb=(176, 26, 22), border_rgb=(236, 192, 78), text_rgb=(255, 246, 216), shadow_rgb=(64, 6, 6))
for fn, ch in BLACK_FLAGS:
    make_hd_flag_texture(fn, ch, bg_rgb=(20, 22, 26), inner_rgb=(34, 36, 44), border_rgb=(206, 164, 92), text_rgb=(246, 220, 162), shadow_rgb=(8, 8, 10))

# Copy board half textures over too (and enrich wood contrast!)
import shutil
OLD_TEX = "/Users/zhaojunming/AntigravityWorkspace/Normal/xiangqi_3d/textures"
for bfn in ("board_half_red.png", "board_half_black.png"):
    shutil.copyfile(os.path.join(OLD_TEX, bfn), os.path.join(OUT_DIR, bfn))

print("HD Textures ready:", len(os.listdir(OUT_DIR)))
