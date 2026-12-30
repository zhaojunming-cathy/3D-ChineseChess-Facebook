import os
import json
import math
from PIL import Image, ImageDraw, ImageFilter, ImageChops

BRAIN_DIR = "/Users/zhaojunming/.gemini/antigravity/brain/98cae5d8-1db3-4950-a558-d5cea9f6bef9"
OUT_DIR = "/Users/zhaojunming/AntigravityWorkspace/Normal/xiangqi_3d/textures_v3"
os.makedirs(OUT_DIR, exist_ok=True)

def generate_eyeball_iris():
    S = 512
    im = Image.new("RGB", (S, S), (244, 238, 226))
    px = im.load()
    cx, cy = S // 2, S // 2
    for y in range(S):
        for x in range(S):
            dx, dy = (x - cx) / (S * 0.5), (y - cy) / (S * 0.5)
            r = math.sqrt(dx * dx + dy * dy)
            if r > 0.44:
                t = min(1.0, (r - 0.44) / 0.56)
                px[x, y] = (int(244 - t * 22), int(236 - t * 38), int(224 - t * 42))
            elif r > 0.38:
                px[x, y] = (22, 14, 10)
            elif r > 0.165:
                ang = math.atan2(dy, dx)
                fib = 0.5 + 0.5 * math.sin(ang * 30.0 + math.sin(r * 34.0))
                rt = (r - 0.165) / 0.215
                amber = max(0.0, min(1.0, (1.0 - abs(rt - 0.45) * 1.45) * (0.62 + 0.38 * fib)))
                px[x, y] = (int(44 + amber * 145), int(22 + amber * 82), int(10 + amber * 24))
            else:
                px[x, y] = (8, 7, 9)
    im = im.filter(ImageFilter.GaussianBlur(radius=0.6))
    im.save(os.path.join(OUT_DIR, "v3_eyeball_iris.png"), "PNG")

def bezier(p0, p1, p2, p3, steps=160):
    pts = []
    for i in range(steps + 1):
        t = i / steps
        mt = 1.0 - t
        pts.append((
            mt**3 * p0[0] + 3 * mt**2 * t * p1[0] + 3 * mt * t**2 * p2[0] + t**3 * p3[0],
            mt**3 * p0[1] + 3 * mt**2 * t * p1[1] + 3 * mt * t**2 * p2[1] + t**3 * p3[1],
        ))
    return pts

def spiral_scroll_hd(cx, cy, r_start, r_end, a_start, turns, sx=1, steps=160):
    pts = []
    for i in range(steps + 1):
        t = i / steps
        ang = a_start + turns * 2.0 * math.pi * t
        r = r_start * (1.0 - t) + r_end * t
        pts.append((cx + sx * r * math.cos(ang), cy + r * math.sin(ang)))
    return pts

def stroke(draw, pts, w0, w1, color):
    n = len(pts)
    for i, (x, y) in enumerate(pts):
        t = i / max(1, n - 1)
        r = (w0 * (1.0 - t) + w1 * t) * 0.5
        if r > 0.35:
            draw.ellipse([x - r, y - r, x + r, y + r], fill=color)

def gold_filigree_stroke(draw, pts, w0, w1):
    """Draws an authentic 3-layer gilded lacquer filigree line (dark shadow -> rich 24K gold -> bright specular core)."""
    stroke(draw, [(x, y + 3) for x, y in pts], w0 + 6, w1 + 4, (58, 34, 10, 195))
    stroke(draw, pts, w0, w1, (226, 178, 66, 255))
    stroke(draw, pts, max(1.5, w0 * 0.42), max(1.0, w1 * 0.35), (255, 236, 158, 235))

def spiral_scroll(cx, cy, r_start, r_end, a_start, turns, sx=1, steps=180):
    """Generates logarithmic/Archimedean Ruyi cloud-scroll spiral points (黄金如意卷云纹)!"""
    pts = []
    for i in range(steps + 1):
        t = i / steps
        ang = a_start + turns * 2.0 * math.pi * t
        r = r_start * (1.0 - t) + r_end * t
        pts.append((cx + sx * r * math.cos(ang), cy + r * math.sin(ang)))
    return pts

def build_wood_canvas(SS=1536):
    """Extracts & tiles rich museum-painted oak wood grain from our AI Red Marshal perimeter!"""
    ref_p = os.path.join(OUT_DIR, "v3_face_general_red_albedo.png")
    bg = Image.new("RGB", (SS, SS), (128, 84, 45))
    if os.path.exists(ref_p):
        ref = Image.open(ref_p).convert("RGB")
        # Top & bottom pure wood strips
        strip = ref.crop((0, 0, ref.width, int(ref.height * 0.06))).resize((SS, SS // 6), Image.Resampling.BICUBIC)
        for k in range(7):
            s_use = strip if k % 2 == 0 else strip.transpose(Image.Transpose.FLIP_TOP_BOTTOM)
            bg.paste(s_use, (0, k * (SS // 6)))
    return bg.convert("RGBA")

def add_3d_chiaroscuro_shading(mask_rgba, SS, base_rgb, cheek_rgb, nose_shadow_rgb):
    """Adds museum-grade multi-layered airbrush chiaroscuro (brow highlight, cheek rouge/contour, nose bridge & wing relief, rim vignette)."""
    cx, cy = SS // 2, SS // 2
    rx, ry = int(SS * 0.335), int(SS * 0.445)

    sh = Image.new("RGBA", (SS, SS), (0, 0, 0, 0))
    sd = ImageDraw.Draw(sh)
    # Outer lacquer rim vignette
    sd.ellipse([cx - rx, cy - ry, cx + rx, cy + ry], outline=(25, 10, 6, 170), width=int(SS * 0.045))
    # Warm cheek & temple shading
    for s in (-1, 1):
        sd.ellipse([cx + s * int(SS * 0.16) - int(SS * 0.13), cy - int(SS * 0.03),
                    cx + s * int(SS * 0.16) + int(SS * 0.13), cy + int(SS * 0.18)], fill=cheek_rgb)
        # Alar nostril shadow crease
        sd.ellipse([cx + s * int(SS * 0.062) - int(SS * 0.038), cy + int(SS * 0.075),
                    cx + s * int(SS * 0.062) + int(SS * 0.038), cy + int(SS * 0.155)], fill=nose_shadow_rgb)
    # Forehead, nose-bridge & chin warm highlight
    sd.ellipse([cx - int(SS * 0.14), cy - int(SS * 0.33), cx + int(SS * 0.14), cy - int(SS * 0.13)], fill=(255, 248, 232, 52))
    sd.ellipse([cx - int(SS * 0.032), cy - int(SS * 0.06), cx + int(SS * 0.032), cy + int(SS * 0.13)], fill=(255, 248, 232, 68))
    sd.ellipse([cx - int(SS * 0.085), cy + int(SS * 0.27), cx + int(SS * 0.085), cy + int(SS * 0.38)], fill=(255, 245, 228, 44))
    sh = sh.filter(ImageFilter.GaussianBlur(radius=int(SS * 0.032)))

    # Clip shading strictly inside the face oval
    oval_alpha = Image.new("L", (SS, SS), 0)
    ImageDraw.Draw(oval_alpha).ellipse([cx - rx + 6, cy - ry + 6, cx + rx - 6, cy + ry - 6], fill=255)
    sh.putalpha(ImageChops.multiply(sh.split()[3], oval_alpha))
    return Image.alpha_composite(mask_rgba, sh)

def draw_gilded_eye_cutout(d, cx, cy, SS, s, slant=0.042, h_open=0.040, liner_col=(18, 15, 16, 255), outer_wing=0.145):
    """Draws ornate gold-rimmed opera eyeliner with temple cloud scrolls AND clean solid-dark #0D0A0B hollow eye opening!"""
    ey = cy - int(SS * 0.015)
    ex = cx + s * int(SS * 0.148)
    sl = int(SS * slant)
    hh = int(SS * h_open)
    ow = int(SS * outer_wing)

    # Outer gold halo around eyeliner
    p_in = (cx + s * int(SS * 0.058), ey + int(SS * 0.018))
    p_out = (ex + s * ow, ey - int(sl * 1.45))
    top_g = bezier(p_in, (ex - s * int(SS * 0.025), ey - int(hh * 1.75)), (ex + s * int(ow * 0.45), ey - int(hh * 1.35) - sl), p_out)
    bot_g = bezier(p_in, (ex - s * int(SS * 0.015), ey + int(hh * 1.42)), (ex + s * int(ow * 0.48), ey + int(hh * 0.85) - int(sl * 0.4)), p_out)
    gold_filigree_stroke(d, top_g, 18, 6)
    gold_filigree_stroke(d, bot_g, 16, 6)
    d.polygon(top_g + list(reversed(bot_g)), fill=liner_col)

    # Temple decorative golden cloud curls branching from outer eye corner!
    c1 = spiral_scroll(ex + s * int(ow * 0.72), ey - int(sl * 0.45), SS * 0.030, SS * 0.006, -0.4, 1.15, sx=s)
    c2 = spiral_scroll(ex + s * int(ow * 0.52), ey + int(hh * 0.75), SS * 0.024, SS * 0.005, 0.3, -1.1, sx=s)
    gold_filigree_stroke(d, c1, 10, 4)
    gold_filigree_stroke(d, c2, 9, 3.5)

    # Inner clean dark hollow eye opening (#0C0A0B) + delicate gold inner tear-rim!
    hi_in = (cx + s * int(SS * 0.078), ey + int(SS * 0.012))
    hi_out = (ex + s * int(ow * 0.62), ey - int(sl * 0.65))
    in_t = bezier(hi_in, (ex - s * int(SS * 0.018), ey - hh), (ex + s * int(ow * 0.30), ey - int(hh * 0.88) - int(sl * 0.4)), hi_out)
    in_b = bezier(hi_in, (ex - s * int(SS * 0.010), ey + int(hh * 0.95)), (ex + s * int(ow * 0.32), ey + int(hh * 0.55) - int(sl * 0.15)), hi_out)
    gold_filigree_stroke(d, in_t, 9, 5)
    gold_filigree_stroke(d, in_b, 8, 5)
    d.polygon(in_t + list(reversed(in_b)), fill=(11, 9, 10, 255))

def draw_hair_stroked_brow(d, pts_center, w_start, w_end, base_col, gold_outline=True):
    if gold_outline:
        gold_filigree_stroke(d, pts_center, w_start + 14, w_end + 8)
    stroke(d, pts_center, w_start, w_end, base_col)
    # Fine layered hand-painted eyebrow hair bristles!
    n = len(pts_center)
    for k in range(4, n - 3, 2):
        t = k / n
        x0, y0 = pts_center[k]
        dx = pts_center[min(n - 1, k + 2)][0] - pts_center[max(0, k - 2)][0]
        dy = pts_center[min(n - 1, k + 2)][1] - pts_center[max(0, k - 2)][1]
        ln = max(1.0, math.hypot(dx, dy))
        nx, ny = -dy / ln, dx / ln
        hw = (w_start * (1 - t) + w_end * t) * 0.38
        for off in (-0.65, -0.2, 0.25, 0.68):
            hx, hy = x0 + nx * hw * off, y0 + ny * hw * off
            d.line([(hx, hy), (hx + (dx / ln) * 24 - nx * 5, hy + (dy / ln) * 24 - ny * 5)], fill=(58, 50, 44, 175), width=2)

def draw_marionette_jaw_and_nose_lines(d, cx, cy, SS, mouth_y_off=0.238, style="stern"):
    my = cy + int(SS * mouth_y_off)
    jx = int(SS * 0.120)
    # Subtle carved marionette vertical jaw split grooves from mouth corners to chin
    for s in (-1, 1):
        j_pts = bezier((cx + s * jx, my + 8), (cx + s * (jx + 3), my + int(SS * 0.07)),
                       (cx + s * (jx - 2), my + int(SS * 0.13)), (cx + s * (jx - 10), cy + int(SS * 0.42)))
        stroke(d, j_pts, 8, 5, (38, 16, 12, 220))
        # Gilded nasolabial lines (法令纹)
        if style != "maiden":
            nl = bezier((cx + s * int(SS * 0.068), cy + int(SS * 0.075)),
                        (cx + s * int(SS * 0.118), cy + int(SS * 0.125)),
                        (cx + s * int(SS * 0.155), cy + int(SS * 0.205)),
                        (cx + s * int(SS * 0.145), cy + int(SS * 0.285)))
            gold_filigree_stroke(d, nl, 16, 5)
            stroke(d, nl, 9, 2, (20, 16, 16, 255))

    # Mouth styling
    if style == "maiden":
        # Sculpted Daomadan cinnabar cherry-bow lips with gold Cupid's-bow highlight
        d.ellipse([cx - 56, my - 26, cx + 6, my + 24], fill=(198, 22, 34, 255))
        d.ellipse([cx - 6, my - 26, cx + 56, my + 24], fill=(198, 22, 34, 255))
        d.chord([cx - 52, my - 12, cx + 52, my + 44], start=0, end=180, fill=(168, 14, 24, 255))
        cupid = bezier((cx - 58, my + 2), (cx - 20, my - 24), (cx + 20, my - 24), (cx + 58, my + 2))
        gold_filigree_stroke(d, cupid, 6, 6)
        d.line([(cx - 58, my + 4), (cx + 58, my + 4)], fill=(75, 8, 12, 255), width=5)
    elif style == "smile":
        sm = bezier((cx - jx - 8, my - 6), (cx - int(jx * 0.5), my + 38), (cx + int(jx * 0.5), my + 38), (cx + jx + 8, my - 6))
        gold_filigree_stroke(d, sm, 20, 20)
        stroke(d, sm, 12, 12, (165, 24, 24, 255))
    elif style == "roar":
        roar_t = bezier((cx - jx - 14, my + 16), (cx - 60, my - 26), (cx + 60, my - 26), (cx + jx + 14, my + 16))
        roar_b = bezier((cx - jx + 8, my + 26), (cx - 45, my + 48), (cx + 45, my + 48), (cx + jx - 8, my + 26))
        gold_filigree_stroke(d, roar_t, 22, 16)
        stroke(d, roar_t, 13, 8, (18, 15, 16, 255))
        gold_filigree_stroke(d, roar_b, 12, 10)
    else:
        arch = bezier((cx - jx - 10, my + 18), (cx - 56, my - 24), (cx + 56, my - 24), (cx + jx + 10, my + 18))
        gold_filigree_stroke(d, arch, 22, 16)
        stroke(d, arch, 12, 8, (20, 16, 16, 255))
        chin_arc = bezier((cx - 78, my + 34), (cx - 30, my + 48), (cx + 30, my + 48), (cx + 78, my + 34))
        gold_filigree_stroke(d, chin_arc, 9, 9)

def paint_heavy_craft_role_mask(role):
    SS = 1536
    canvas = build_wood_canvas(SS)
    mask = Image.new("RGBA", (SS, SS), (0, 0, 0, 0))
    d = ImageDraw.Draw(mask)
    cx, cy = SS // 2, SS // 2
    rx, ry = int(SS * 0.335), int(SS * 0.445)

    CFG = {
        "guard":     {"base": (248, 236, 225, 255), "cheek": (226, 68, 92, 175),  "nsh": (185, 110, 105, 115)},
        "minister":  {"base": (240, 230, 212, 255), "cheek": (175, 138, 92, 110), "nsh": (120, 88, 56, 135)},
        "chariot":   {"base": (174, 24, 20, 255),   "cheek": (88, 8, 8, 185),     "nsh": (52, 6, 6, 185)},
        "cavalry":   {"base": (244, 233, 216, 255), "cheek": (212, 64, 52, 145),  "nsh": (155, 96, 74, 115)},
        "cannoneer": {"base": (236, 208, 174, 255), "cheek": (216, 78, 48, 155),  "nsh": (148, 82, 52, 130)},
        "soldier":   {"base": (226, 188, 144, 255), "cheek": (218, 68, 54, 170),  "nsh": (142, 84, 48, 125)},
    }[role]

    # Carved outer wood rim + gold-rimmed lacquer oval
    d.ellipse([cx - rx - 14, cy - ry - 14, cx + rx + 14, cy + ry + 14], fill=(54, 30, 14, 255))
    d.ellipse([cx - rx - 5, cy - ry - 5, cx + rx + 5, cy + ry + 5], fill=(214, 166, 62, 255))
    d.ellipse([cx - rx, cy - ry, cx + rx, cy + ry], fill=CFG["base"])

    mask = add_3d_chiaroscuro_shading(mask, SS, CFG["base"], CFG["cheek"], CFG["nsh"])
    d = ImageDraw.Draw(mask)
    INK = (20, 17, 18, 255)
    CRIM = (182, 22, 24, 255)
    IVORY = (248, 242, 230, 255)

    if role == "guard":
        # Daomadan Gilded Lotus Huadian + Sweeping Willow Brows + Crimson-Gold Phoenix Eyes
        for pet_ang in (-0.55, 0.0, 0.55):
            px_t = cx + int(math.sin(pet_ang) * SS * 0.055)
            py_t = cy - int(SS * 0.255) + int( abs(pet_ang) * SS * 0.038)
            pet = [(cx, cy - int(SS * 0.145)), (px_t - 22, py_t + 36), (px_t, py_t), (px_t + 22, py_t + 36)]
            d.polygon(pet, fill=CRIM)
            gold_filigree_stroke(d, pet + [pet[0]], 7, 7)
        for s in (-1, 1):
            c_lotus = spiral_scroll(cx + s * int(SS * 0.058), cy - int(SS * 0.175), SS * 0.026, SS * 0.006, 0.2, 1.1, sx=s)
            gold_filigree_stroke(d, c_lotus, 8, 3)
            brow = bezier((cx + s * int(SS * 0.058), cy - int(SS * 0.095)),
                          (cx + s * int(SS * 0.135), cy - int(SS * 0.158)),
                          (cx + s * int(SS * 0.225), cy - int(SS * 0.165)),
                          (cx + s * int(SS * 0.285), cy - int(SS * 0.205)))
            draw_hair_stroked_brow(d, brow, 22, 5, INK, gold_outline=True)
            draw_gilded_eye_cutout(d, cx, cy, SS, s, slant=0.046, h_open=0.038, liner_col=(148, 18, 30, 255), outer_wing=0.142)
        draw_marionette_jaw_and_nose_lines(d, cx, cy, SS, style="maiden")

    elif role == "minister":
        # Heavy Jing Gold-Elephant Three-Tile Mask (重金象纹三块瓦)
        for s in (-1, 1):
            # Massive black eye/brow tile & cheek tile with gold-leaf borders + internal golden cloud filigree!
            tile = [
                (cx + s * int(SS * 0.045), cy - int(SS * 0.06)),
                (cx + s * int(SS * 0.095), cy - int(SS * 0.22)),
                (cx + s * int(SS * 0.255), cy - int(SS * 0.25)),
                (cx + s * int(SS * 0.305), cy - int(SS * 0.06)),
                (cx + s * int(SS * 0.275), cy + int(SS * 0.09)),
                (cx + s * int(SS * 0.075), cy + int(SS * 0.06)),
            ]
            d.polygon(tile, fill=INK)
            gold_filigree_stroke(d, tile + [tile[0]], 12, 12)
            # Internal golden elephant-trunk cloud scrolls inside black tile!
            sc_b = spiral_scroll(cx + s * int(SS * 0.175), cy - int(SS * 0.155), SS * 0.055, SS * 0.012, -0.5, 1.35, sx=s)
            gold_filigree_stroke(d, sc_b, 14, 5)
            # Lower cheek black-gold armor tile
            ctile = [
                (cx + s * int(SS * 0.095), cy + int(SS * 0.11)),
                (cx + s * int(SS * 0.265), cy + int(SS * 0.12)),
                (cx + s * int(SS * 0.235), cy + int(SS * 0.30)),
                (cx + s * int(SS * 0.125), cy + int(SS * 0.33)),
            ]
            d.polygon(ctile, fill=INK)
            gold_filigree_stroke(d, ctile + [ctile[0]], 11, 11)
            sc_c = spiral_scroll(cx + s * int(SS * 0.185), cy + int(SS * 0.205), SS * 0.042, SS * 0.010, 0.4, -1.25, sx=s)
            gold_filigree_stroke(d, sc_c, 12, 4)
            draw_gilded_eye_cutout(d, cx, cy, SS, s, slant=0.030, h_open=0.042, liner_col=INK, outer_wing=0.135)
        # Central Crimson-and-Gold Heaven Pillar (通天金柱) along nose bridge & forehead!
        pillar = [(cx - 38, cy - int(SS * 0.35)), (cx + 38, cy - int(SS * 0.35)), (cx + 22, cy + int(SS * 0.07)), (cx - 22, cy + int(SS * 0.07))]
        d.polygon(pillar, fill=CRIM)
        gold_filigree_stroke(d, pillar + [pillar[0]], 14, 14)
        draw_marionette_jaw_and_nose_lines(d, cx, cy, SS, style="stern")

    elif role == "chariot":
        # Fierce Cross-Butterfly Blazing Flame Juggernaut Mask (十字蝴蝶烈焰花脸)
        # Central golden war-wheel sun emblem on forehead
        d.ellipse([cx - 72, cy - int(SS * 0.30), cx + 72, cy - int(SS * 0.155)], fill=INK)
        gold_filigree_stroke(d, [
            (cx + int(74 * math.cos(math.radians(a))), cy - int(SS * 0.227) + int(74 * math.sin(math.radians(a))))
            for a in range(0, 365, 12)
        ], 14, 14)
        for s in (-1, 1):
            # Multi-tongued black-and-gold blazing flame brows!
            for f_off, w_f in [(0.0, 44), (-0.045, 28), (0.040, 24)]:
                fl = bezier((cx + s * int(SS * 0.045), cy - int(SS * (0.08 + f_off * 0.5))),
                            (cx + s * int(SS * 0.135), cy - int(SS * (0.21 + f_off))),
                            (cx + s * int(SS * 0.225), cy - int(SS * (0.16 + f_off * 0.8))),
                            (cx + s * int(SS * 0.295), cy - int(SS * (0.28 + f_off))))
                draw_hair_stroked_brow(d, fl, w_f, 7, INK, gold_outline=True)
            # Butterfly cheek war-swirls
            bf = spiral_scroll(cx + s * int(SS * 0.195), cy + int(SS * 0.155), SS * 0.068, SS * 0.014, 0.0, 1.45, sx=s)
            stroke(d, bf, 34, 12, INK)
            gold_filigree_stroke(d, bf, 14, 5)
            draw_gilded_eye_cutout(d, cx, cy, SS, s, slant=0.038, h_open=0.044, liner_col=INK, outer_wing=0.145)
        draw_marionette_jaw_and_nose_lines(d, cx, cy, SS, style="roar")

    elif role == "cavalry":
        # Wusheng Heroic Sword-Brow & Spear-Flame Lancer Mask (长靠武生金枪剑眉谱)
        spear_emb = [(cx, cy - int(SS * 0.31)), (cx - 42, cy - int(SS * 0.19)), (cx, cy - int(SS * 0.12)), (cx + 42, cy - int(SS * 0.19))]
        d.polygon(spear_emb, fill=CRIM)
        gold_filigree_stroke(d, spear_emb + [spear_emb[0]], 12, 12)
        for s in (-1, 1):
            fl_s = spiral_scroll(cx + s * int(SS * 0.065), cy - int(SS * 0.19), SS * 0.038, SS * 0.008, 0.1, 1.2, sx=s)
            gold_filigree_stroke(d, fl_s, 11, 4)
            sbrow = bezier((cx + s * int(SS * 0.048), cy - int(SS * 0.088)),
                           (cx + s * int(SS * 0.135), cy - int(SS * 0.142)),
                           (cx + s * int(SS * 0.220), cy - int(SS * 0.195)),
                           (cx + s * int(SS * 0.295), cy - int(SS * 0.255)))
            draw_hair_stroked_brow(d, sbrow, 38, 6, INK, gold_outline=True)
            draw_gilded_eye_cutout(d, cx, cy, SS, s, slant=0.044, h_open=0.038, liner_col=INK, outer_wing=0.142)
        draw_marionette_jaw_and_nose_lines(d, cx, cy, SS, style="stern")

    elif role == "cannoneer":
        # Wuchou Firework Swallowtail Bombardier Mask (武丑火纹燕尾小花脸)
        for s in (-1, 1):
            # Swallowtail black-and-gold firework eye-patch
            sw_p = [
                (cx + s * int(SS * 0.055), cy - int(SS * 0.04)),
                (cx + s * int(SS * 0.130), cy - int(SS * 0.135)),
                (cx + s * int(SS * 0.275), cy - int(SS * 0.155)),
                (cx + s * int(SS * 0.235), cy - int(SS * 0.02)),
                (cx + s * int(SS * 0.265), cy + int(SS * 0.075)),
                (cx + s * int(SS * 0.125), cy + int(SS * 0.085)),
            ]
            d.polygon(sw_p, fill=INK)
            gold_filigree_stroke(d, sw_p + [sw_p[0]], 11, 11)
            brow = bezier((cx + s * int(SS * 0.058), cy - int(SS * 0.135)),
                          (cx + s * int(SS * 0.135), cy - int(SS * 0.205)),
                          (cx + s * int(SS * 0.215), cy - int(SS * 0.195)),
                          (cx + s * int(SS * 0.265), cy - int(SS * 0.155)))
            draw_hair_stroked_brow(d, brow, 26, 7, INK, gold_outline=True)
            draw_gilded_eye_cutout(d, cx, cy, SS, s, slant=0.022, h_open=0.046, liner_col=INK, outer_wing=0.125)
            # Upturned gilded handlebar mustache!
            must = bezier((cx + s * 16, cy + int(SS * 0.165)),
                          (cx + s * int(SS * 0.075), cy + int(SS * 0.145)),
                          (cx + s * int(SS * 0.138), cy + int(SS * 0.205)),
                          (cx + s * int(SS * 0.175), cy + int(SS * 0.148)))
            gold_filigree_stroke(d, must, 24, 6)
            stroke(d, must, 16, 4, INK)
        # Glossy cinnabar comic nose button
        d.ellipse([cx - 48, cy + int(SS * 0.055), cx + 48, cy + int(SS * 0.128)], fill=CRIM)
        gold_filigree_stroke(d, [(cx - 48, cy + int(SS * 0.092)), (cx, cy + int(SS * 0.050)), (cx + 48, cy + int(SS * 0.092))], 8, 8)
        draw_marionette_jaw_and_nose_lines(d, cx, cy, SS, style="smile")

    elif role == "soldier":
        # Classic Gilded Chou Butterfly/Tofu-Patch Foot-Soldier Mask (开口跳描金腰子白豆腐块谱)
        # Ornate butterfly/cloud porcelain-white patch across nose bridge & inner eyes
        patch_r = int(SS * 0.118)
        d.rounded_rectangle([cx - patch_r, cy - int(SS * 0.075), cx + patch_r, cy + int(SS * 0.135)],
                            radius=68, fill=IVORY, outline=INK, width=16)
        d.ellipse([cx - int(SS * 0.075), cy - int(SS * 0.105), cx + int(SS * 0.075), cy + int(SS * 0.035)], fill=IVORY)
        # 24K Gold filigree border & inner cloud curls on the white tofu patch!
        p_top = bezier((cx - patch_r, cy - int(SS * 0.03)), (cx - 55, cy - int(SS * 0.135)),
                       (cx + 55, cy - int(SS * 0.135)), (cx + patch_r, cy - int(SS * 0.03)))
        p_bot = bezier((cx - patch_r, cy + int(SS * 0.08)), (cx - 65, cy + int(SS * 0.155)),
                       (cx + 65, cy + int(SS * 0.155)), (cx + patch_r, cy + int(SS * 0.08)))
        gold_filigree_stroke(d, p_top, 12, 12)
        gold_filigree_stroke(d, p_bot, 12, 12)
        for s in (-1, 1):
            pc = spiral_scroll(cx + s * int(SS * 0.072), cy + int(SS * 0.085), SS * 0.028, SS * 0.007, 0.0, 1.15, sx=s)
            gold_filigree_stroke(d, pc, 9, 4)
            brow = bezier((cx + s * int(SS * 0.056), cy - int(SS * 0.145)),
                          (cx + s * int(SS * 0.125), cy - int(SS * 0.222)),
                          (cx + s * int(SS * 0.205), cy - int(SS * 0.212)),
                          (cx + s * int(SS * 0.252), cy - int(SS * 0.152)))
            draw_hair_stroked_brow(d, brow, 28, 7, INK, gold_outline=True)
            draw_gilded_eye_cutout(d, cx, cy, SS, s, slant=0.020, h_open=0.044, liner_col=INK, outer_wing=0.122)
        d.ellipse([cx - 34, cy + int(SS * 0.055), cx + 34, cy + int(SS * 0.112)], fill=CRIM)
        draw_marionette_jaw_and_nose_lines(d, cx, cy, SS, style="smile")

    out = Image.alpha_composite(canvas, mask).convert("RGB").resize((1024, 1024), Image.Resampling.LANCZOS)
    tmp_p = os.path.join(OUT_DIR, f"_raw_{role}.png")
    out.save(tmp_p, "PNG")
    return tmp_p

def build_all_v3_textures_and_eye_lookup():
    from process_v3_opera_textures import process_opera_mask_pbr
    generate_eyeball_iris()

    for role in ["guard", "minister", "chariot", "cavalry", "cannoneer", "soldier"]:
        raw_p = paint_heavy_craft_role_mask(role)
        process_opera_mask_pbr(raw_p, f"v3_face_{role}")
        os.remove(raw_p)

    # Precompute a compact 128x128 boolean eye-cutout grid for EVERY mask so Blender needs ZERO PIL dependency!
    G = 128
    eye_grids = {}
    all_keys = ["general_red", "general_black", "guard", "minister", "chariot", "cavalry", "cannoneer", "soldier"]
    for key in all_keys:
        im = Image.open(os.path.join(OUT_DIR, f"v3_face_{key}_albedo.png")).convert("RGB")
        w, h = im.size
        apx = im.load()
        grid = []
        # Measure exact eye center & mouth line too!
        sw, sx_acc, sy_acc = 0.0, 0.0, 0.0
        for gy in range(G):
            v = (gy + 0.5) / G  # Blender V (0 bottom .. 1 top)
            row_bits = []
            for gx in range(G):
                u = (gx + 0.5) / G
                is_open = False
                if 0.38 < v < 0.64 and (0.20 < u < 0.46 or 0.54 < u < 0.80):
                    ix = max(4, min(w - 5, int(u * w)))
                    iy = max(4, min(h - 5, int((1.0 - v) * h)))
                    ok = True
                    for dx, dy in [(0, 0), (-3, 0), (3, 0), (0, -3), (0, 3)]:
                        r, g, b = apx[ix + dx, iy + dy]
                        if (0.299 * r + 0.587 * g + 0.114 * b) > 25:
                            ok = False
                            break
                    is_open = ok
                    if is_open and u < 0.5:
                        sw += 1.0
                        sx_acc += u
                        sy_acc += v
                row_bits.append(1 if is_open else 0)
            grid.append(row_bits)

        eye_u = (sx_acc / max(1.0, sw)) if sw > 0 else 0.350
        eye_v = (sy_acc / max(1.0, sw)) if sw > 0 else 0.515
        eye_grids[key] = {
            "grid_size": G,
            "eye_u": round(eye_u, 4),
            "eye_v_bl": round(eye_v, 4),
            "mouth_v_bl": 0.2835 if key == "general_black" else 0.2620,
            "u_scale": 0.350 if key == "general_black" else 0.335,
            "v_scale": 0.465 if key == "general_black" else 0.445,
            "grid": grid,
        }

    with open(os.path.join(OUT_DIR, "v3_face_landmarks.json"), "w") as f:
        json.dump(eye_grids, f)
    print("Saved all 8 V3 4-channel PBR opera face masks + v3_face_landmarks.json!")

if __name__ == "__main__":
    build_all_v3_textures_and_eye_lookup()
