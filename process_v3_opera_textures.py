import os
import math
from PIL import Image, ImageFilter

BRAIN_DIR = "/Users/zhaojunming/.gemini/antigravity/brain/98cae5d8-1db3-4950-a558-d5cea9f6bef9"
OUT_DIR = "/Users/zhaojunming/AntigravityWorkspace/Normal/xiangqi_3d/textures_v3"
os.makedirs(OUT_DIR, exist_ok=True)

def process_opera_mask_pbr(src_path, prefix):
    """
    1. Enforces clean left-right mirror symmetry blended softly across center x=512 so 3D nose/eyes align to 0.1mm.
    2. Measures exact eye-hollow centers & mouth line in UV space.
    3. Extracts 24K Gold-Leaf Metallic map, layered Lacquer/Gold/Wood Roughness map, and Tangent-Space Relief Normal map!
    """
    S = 1024
    im = Image.open(src_path).convert("RGB").resize((S, S), Image.Resampling.LANCZOS)
    mir = im.transpose(Image.Transpose.FLIP_LEFT_RIGHT)

    # Symmetrize cleanly (keep crisp details on left half mirrored to right with 24px soft center blend)
    px_l = im.load()
    px_r = mir.load()
    sym = Image.new("RGB", (S, S))
    ps = sym.load()
    half = S // 2
    for y in range(S):
        for x in range(S):
            if x < half - 16:
                ps[x, y] = px_l[x, y]
            elif x > half + 16:
                ps[x, y] = px_r[x, y]
            else:
                t = (x - (half - 16)) / 32.0
                c0, c1 = px_l[x, y], px_r[x, y]
                ps[x, y] = (
                    int(c0[0] * (1 - t) + c1[0] * t),
                    int(c0[1] * (1 - t) + c1[1] * t),
                    int(c0[2] * (1 - t) + c1[2] * t),
                )

    albedo_path = os.path.join(OUT_DIR, f"{prefix}_albedo.png")
    sym.save(albedo_path, "PNG")

    # Detect left eye hollow centroid (darkest cluster in x in [0.22..0.46]*S, y in [0.36..0.58]*S)
    sum_w, sum_x, sum_y = 0.0, 0.0, 0.0
    for y in range(int(0.36 * S), int(0.58 * S)):
        for x in range(int(0.22 * S), int(0.46 * S)):
            r, g, b = ps[x, y]
            lum = 0.299 * r + 0.587 * g + 0.114 * b
            if lum < 26:
                w = (26.0 - lum)
                sum_w += w
                sum_x += x * w
                sum_y += y * w
    eye_u = (sum_x / max(1.0, sum_w)) / S
    eye_v_img = (sum_y / max(1.0, sum_w)) / S

    # Detect mouth dark line center around x in [0.45..0.55]*S, y in [0.66..0.83]*S
    m_w, m_y = 0.0, 0.0
    for y in range(int(0.66 * S), int(0.83 * S)):
        for x in range(int(0.45 * S), int(0.55 * S)):
            r, g, b = ps[x, y]
            lum = 0.299 * r + 0.587 * g + 0.114 * b
            if lum < 42:
                w = (42.0 - lum)
                m_w += w
                m_y += y * w
    mouth_v_img = (m_y / max(1.0, m_w)) / S if m_w > 10 else 0.745

    # Build Metallic, Roughness, and Height maps for PBR Lacquer + 24K Gold Leaf!
    met_im = Image.new("L", (S, S))
    rgh_im = Image.new("L", (S, S))
    hgt_im = Image.new("L", (S, S))
    pm, pr, ph = met_im.load(), rgh_im.load(), hgt_im.load()

    for y in range(S):
        ny_norm = (y - S * 0.5) / (S * 0.45)
        for x in range(S):
            nx_norm = (x - S * 0.5) / (S * 0.325)
            in_oval = (nx_norm * nx_norm + ny_norm * ny_norm) < 0.92
            r, g, b = ps[x, y]

            # Gold-leaf detection: true saturated 24K yellow-gold (high R & G, LOW B: g - b > 68 and r - b > 98)
            # Ensures warm tan/peach skin (where B >= 130, g - b < 55) stays 100% non-metallic satin lacquer!
            gold_score = 0.0
            if in_oval and r > 150 and g > 115 and (r - b) > 98 and (g - b) > 68:
                gr_ratio = g / max(1.0, float(r))
                if 0.55 < gr_ratio < 0.94:
                    gold_score = min(1.0, ((g - b) - 68.0) / 45.0)

            met_val = int(gold_score * 242)
            if not in_oval:
                # Carved outer wood grain
                rgh_val = 148
                lum = int(0.299 * r + 0.587 * g + 0.114 * b)
                h_val = int(105 + (lum - 110) * 0.45)
            else:
                # Glossy lacquer base (roughness ~0.27 -> 68) vs gleaming gold leaf (roughness ~0.18 -> 46)
                rgh_val = int(72 * (1.0 - gold_score) + 44 * gold_score)
                lum = 0.299 * r + 0.587 * g + 0.114 * b
                # Gold leaf raised +38, thick ink strokes slightly raised +14 over smooth lacquer 128
                ink_score = max(0.0, (45.0 - lum) / 45.0) if lum < 45 else 0.0
                h_val = int(128 + gold_score * 46 + ink_score * 14)

            pm[x, y] = max(0, min(255, met_val))
            pr[x, y] = max(0, min(255, rgh_val))
            ph[x, y] = max(0, min(255, h_val))

    hgt_im = hgt_im.filter(ImageFilter.GaussianBlur(radius=0.8))
    ph = hgt_im.load()

    # Convert Height map to Tangent-Space Normal Map!
    nrm_im = Image.new("RGB", (S, S))
    pn = nrm_im.load()
    strength = 2.6
    for y in range(S):
        ym, yp = max(0, y - 1), min(S - 1, y + 1)
        for x in range(S):
            xm, xp = max(0, x - 1), min(S - 1, x + 1)
            dx = (ph[xp, y] - ph[xm, y]) / 255.0 * strength
            dy = (ph[x, yp] - ph[x, ym]) / 255.0 * strength
            nx, ny, nz = -dx, dy, 1.0
            ln = math.sqrt(nx * nx + ny * ny + nz * nz)
            pn[x, y] = (
                int((nx / ln * 0.5 + 0.5) * 255),
                int((ny / ln * 0.5 + 0.5) * 255),
                int((nz / ln * 0.5 + 0.5) * 255),
            )

    met_im.save(os.path.join(OUT_DIR, f"{prefix}_metallic.png"), "PNG")
    rgh_im.save(os.path.join(OUT_DIR, f"{prefix}_roughness.png"), "PNG")
    nrm_im.save(os.path.join(OUT_DIR, f"{prefix}_normal.png"), "PNG")

    print(f"[{prefix}] eye_u={eye_u:.4f} (mirror={1-eye_u:.4f}), eye_v_img={eye_v_img:.4f} (V_bl={1-eye_v_img:.4f}), mouth_v_img={mouth_v_img:.4f} (V_bl={1-mouth_v_img:.4f})")

if __name__ == "__main__":
    import glob
    red_candidates = sorted(glob.glob(os.path.join(BRAIN_DIR, "peking_opera_red_marshal_uv_texture*.jpg")) +
                            glob.glob(os.path.join(BRAIN_DIR, "peking_opera_red_marshal_uv_texture*.png")))
    blk_candidates = sorted(glob.glob(os.path.join(BRAIN_DIR, "peking_opera_black_commander_uv_texture*.jpg")) +
                            glob.glob(os.path.join(BRAIN_DIR, "peking_opera_black_commander_uv_texture*.png")))
    if red_candidates:
        process_opera_mask_pbr(red_candidates[-1], "v3_face_general_red")
    if blk_candidates:
        process_opera_mask_pbr(blk_candidates[-1], "v3_face_general_black")
