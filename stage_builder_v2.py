import os
import math
import bpy
import bmesh

from kitbash_library_v2 import (
    TEX_HD_DIR, ensure_collection, make_hd_mat, create_obj, make_empty,
    loft_rings, make_bevel_box, make_sphere_part,
)
from class_gear_and_horse_v2 import build_spoked_gear, build_curved_plume

def clear_scene_clean():
    for obj_name in list(bpy.data.objects.keys()):
        bpy.data.objects.remove(bpy.data.objects[obj_name], do_unlink=True)
    for col in list(bpy.data.collections):
        if col.name != "Collection":
            bpy.data.collections.remove(col)

def build_swept_pagoda_roof(name, base_w, height, col, mat_roof, mat_trim, parent, loc):
    """
    Authentic Chinese Curved-Eave Hip Roof (四阿飞檐翘角歇山/庑殿顶) with concave roof slope
    and upturned corner dragon-eaves!
    """
    bm = bmesh.new()
    # 5 concentric square tiers with concave sag + corner upturn!
    tiers = [
        (0.00, base_w * 1.00, 0.055),  # wide flaring eave skirt with corner upturn!
        (0.24, base_w * 0.78, 0.015),
        (0.52, base_w * 0.54, 0.000),
        (0.80, base_w * 0.28, 0.000),
        (1.00, base_w * 0.06, 0.000),
    ]
    n_side = 6  # subdividing each edge so corners turn UP while mid-eaves dip gracefully!
    rings = []
    for tz, hw, upturn in tiers:
        z_base = tz * height
        pts = []
        # Walk perimeter around (-hw..+hw, -hw..+hw)
        for edge_idx in range(4):
            for s_i in range(n_side):
                u = (s_i / n_side) * 2.0 - 1.0  # -1..+1 along edge
                if edge_idx == 0:
                    px, py = u * hw, -hw
                elif edge_idx == 1:
                    px, py = hw, u * hw
                elif edge_idx == 2:
                    px, py = -u * hw, hw
                else:
                    px, py = -hw, -u * hw
                corner_factor = (abs(px) / max(0.001, hw)) * (abs(py) / max(0.001, hw))
                z = z_base + upturn * (corner_factor ** 1.6)
                pts.append(bm.verts.new((px, py, z)))
        rings.append(pts)

    m = len(rings[0])
    for k in range(len(rings) - 1):
        r0, r1 = rings[k], rings[k + 1]
        for i in range(m):
            ni = (i + 1) % m
            bm.faces.new((r0[i], r0[ni], r1[ni], r1[i]))
    bm.faces.new(rings[-1])
    bm.faces.new(list(reversed(rings[0])))

    roof = create_obj(name, bm, col, mat=mat_roof, parent=parent, loc=loc, smooth=True)
    # Golden roof finial (攒尖宝顶) + 4 diagonal ridge spines (垂脊)
    loft_rings(f"{name}_Finial", [(0.0, 0.08, 0.08), (0.08, 0.05, 0.05), (0.20, 0.005, 0.005)],
               12, col, mat_trim, parent=roof, loc=(0, 0, height))
    for ang_deg in (45, 135, 225, 315):
        a = math.radians(ang_deg)
        make_bevel_box(f"{name}_Ridge_{ang_deg}", (0.032, base_w * 1.25, 0.032), col, mat_trim,
                       parent=roof, loc=(0.45 * base_w * math.sin(a), 0.45 * base_w * math.cos(a), height * 0.48),
                       rot=(-0.44, 0, -a), bevel=0.006)
    return roof

def build_palace_lantern(name, col, mat_wood, mat_trim, mat_glow, mat_tassel, parent, loc):
    """Ornate hexagonal Chinese Palace Lantern (六角雕花宫灯) with glowing paper core & red silk tassel!"""
    root = make_empty(name, loc, parent, col)
    # Hanging chain
    loft_rings(f"{name}_Chain", [(0.0, 0.012, 0.012), (0.16, 0.012, 0.012)], 8, col, mat_trim, parent=root, loc=(0, 0, 0.14))
    # Hexagonal glowing paper core
    loft_rings(f"{name}_GlowCore", [(-0.12, 0.085, 0.085), (0.0, 0.115, 0.115), (0.12, 0.085, 0.085)],
               6, col, mat_glow, parent=root, smooth=False)
    # Top & bottom carved wooden hexagonal caps
    loft_rings(f"{name}_TopCap", [(0.11, 0.135, 0.135), (0.16, 0.045, 0.045)], 6, col, mat_wood, parent=root, smooth=False)
    loft_rings(f"{name}_BotCap", [(-0.15, 0.050, 0.050), (-0.11, 0.125, 0.125)], 6, col, mat_wood, parent=root, smooth=False)
    # Crimson hanging silk tassel
    build_curved_plume(f"{name}_Tassel", [(0.0, -0.15), (0.01, -0.24), (0.0, -0.32)], 0.018, 0.028, col, mat_tassel, parent=root)
    return root

def build_pavilion_watchtower(name, pos, col, mat_walnut, mat_oak, mat_roof, mat_brass, mat_glow, mat_tassel):
    """High-craft miniature Chinese Fortress Corner Watchtower (飞檐翘角微缩城楼角楼)!"""
    root = make_empty(name, (pos[0], pos[1], 0.0), None, col)
    # 1. Tapered Bastion Fortress Base + Crenellated Battlement Parapet
    loft_rings(f"{name}_Bastion", [(-0.82, 0.56, 0.56), (0.06, 0.48, 0.48)], 4, col, mat_walnut,
               parent=root, rot=(0, 0, math.pi / 4), smooth=False)
    make_bevel_box(f"{name}_Platform", (0.78, 0.78, 0.09), col, mat_oak, parent=root, loc=(0, 0, 0.09), bevel=0.018)
    # Corner merlons (城垛)
    for mx in (-0.31, 0.0, 0.31):
        for my in (-0.31, 0.31):
            make_bevel_box(f"{name}_MerlonX_{mx}_{my}", (0.14, 0.08, 0.10), col, mat_walnut, parent=root, loc=(mx, my, 0.17), bevel=0.01)
            make_bevel_box(f"{name}_MerlonY_{my}_{mx}", (0.08, 0.14, 0.10), col, mat_walnut, parent=root, loc=(my, mx, 0.17), bevel=0.01)

    # 2. Four Carved Oak Pavilion Columns + Upper Beam Frame
    for px in (-0.23, 0.23):
        for py in (-0.23, 0.23):
            loft_rings(f"{name}_Pillar_{px}_{py}", [(0.13, 0.036, 0.036), (0.62, 0.032, 0.032)],
                       12, col, mat_oak, parent=root, loc=(px, py, 0))
    make_bevel_box(f"{name}_BeamBox", (0.54, 0.54, 0.08), col, mat_walnut, parent=root, loc=(0, 0, 0.62), bevel=0.012)

    # 3. Swept-Eave Pagoda Roof!
    build_swept_pagoda_roof(f"{name}_PagodaRoof", base_w=0.52, height=0.34, col=col,
                            mat_roof=mat_roof, mat_trim=mat_brass, parent=root, loc=(0, 0, 0.65))

    # 4. Inward-Extending Carved Dragon Cantilever + Hexagonal Palace Lantern!
    sx = -1.0 if pos[0] > 0 else 1.0
    sy = -1.0 if pos[1] > 0 else 1.0
    ang = math.atan2(sy, sx)
    make_bevel_box(f"{name}_LanternArm", (0.52, 0.055, 0.055), col, mat_oak,
                   parent=root, loc=(sx * 0.28, sy * 0.28, 0.60), rot=(0, 0, ang), bevel=0.010)
    build_palace_lantern(f"{name}_Lantern", col, mat_walnut, mat_brass, mat_glow, mat_tassel,
                         parent=root, loc=(sx * 0.48, sy * 0.48, 0.30))
    return root

def build_half_board_slab_v2(name, y_min, y_max, is_red, mat_board, mat_side, col):
    bm = bmesh.new()
    x0, x1 = -4.56, 4.56
    z_bot, z_top, bev = -0.36, 0.0, 0.045

    b0, b1, b2, b3 = bm.verts.new((x0, y_min, z_bot)), bm.verts.new((x1, y_min, z_bot)), bm.verts.new((x1, y_max, z_bot)), bm.verts.new((x0, y_max, z_bot))
    m0, m1, m2, m3 = bm.verts.new((x0, y_min, z_top - bev)), bm.verts.new((x1, y_min, z_top - bev)), bm.verts.new((x1, y_max, z_top - bev)), bm.verts.new((x0, y_max, z_top - bev))
    t0, t1, t2, t3 = bm.verts.new((x0 + bev, y_min + bev, z_top)), bm.verts.new((x1 - bev, y_min + bev, z_top)), bm.verts.new((x1 - bev, y_max - bev, z_top)), bm.verts.new((x0 + bev, y_max - bev, z_top))

    f_top = bm.faces.new((t0, t1, t2, t3))
    f_top.material_index = 0
    for verts in [(b3, b2, b1, b0), (b0, b1, m1, m0), (b1, b2, m2, m1), (b2, b3, m3, m2), (b3, b0, m0, m3),
                  (m0, m1, t1, t0), (m1, m2, t2, t1), (m2, m3, t3, t2), (m3, m0, t0, t3)]:
        sf = bm.faces.new(verts)
        sf.material_index = 1

    uv_layer = bm.loops.layers.uv.new("UVMap")
    for face in bm.faces:
        for loop in face.loops:
            vx, vy, _ = loop.vert.co
            u = (120.0 + ((vx + 4.0) / 8.0) * 1360.0) / 1600.0
            y_pil = 110.0 + (((-0.75 - vy) if is_red else (4.75 - vy)) / 4.0) * 680.0
            loop[uv_layer].uv = (u, 1.0 - (y_pil / 900.0))

    obj = create_obj(name, bm, col, mat=mat_board, smooth=False)
    obj.data.materials.append(mat_side)
    return obj

def build_balustrade_bridge(name, x_pos, col, mat_oak, mat_walnut, mat_brass):
    """Ornate arched Chinese wooden bridge with curved handrails & brass lotus post finials!"""
    root = make_empty(name, (x_pos, 0.0, 0.0), None, col)
    bm = bmesh.new()
    n_steps, w_half, thick = 12, 0.36, 0.065
    lt, rt, lb, rb = [], [], [], []
    for i in range(n_steps + 1):
        t = i / n_steps
        y = -0.58 + t * 1.16
        z = 0.17 * math.sin(t * math.pi) - 0.01
        lt.append(bm.verts.new((-w_half, y, z)))
        rt.append(bm.verts.new((w_half, y, z)))
        lb.append(bm.verts.new((-w_half, y, z - thick)))
        rb.append(bm.verts.new((w_half, y, z - thick)))
    for i in range(n_steps):
        bm.faces.new((lt[i], rt[i], rt[i + 1], lt[i + 1]))
        bm.faces.new((rb[i], lb[i], lb[i + 1], rb[i + 1]))
        bm.faces.new((lb[i], lt[i], lt[i + 1], lb[i + 1]))
        bm.faces.new((rt[i], rb[i], rb[i + 1], rt[i + 1]))
    create_obj(f"{name}_Deck", bm, col, mat=mat_oak, parent=root, smooth=True)

    # Balustrade posts + curved top handrail on both sides
    for sx, sname in [(-1, "L"), (1, "R")]:
        rx = sx * 0.33
        rail_pts = []
        for i in range(7):
            t = i / 6
            y = -0.50 + t * 1.00
            z = 0.17 * math.sin(((y + 0.58) / 1.16) * math.pi) + 0.13
            rail_pts.append((y, z))
        build_curved_plume(f"{name}_Handrail_{sname}", rail_pts, 0.022, 0.022, col, mat_walnut, parent=root, loc=(rx, 0, 0))
        for py in (-0.48, -0.16, 0.16, 0.48):
            pz = 0.17 * math.sin(((py + 0.58) / 1.16) * math.pi)
            make_bevel_box(f"{name}_Newel_{sname}_{py:.2f}", (0.048, 0.048, 0.15), col, mat_walnut, parent=root, loc=(rx, py, pz + 0.06), bevel=0.008)
            make_sphere_part(f"{name}_Finial_{sname}_{py:.2f}", 0.028, col, mat_brass, parent=root, loc=(rx, py, pz + 0.155))
    return root

def build_mechanical_stage_v2():
    stage_col = ensure_collection("Stage_Diorama")

    mat_board_red = make_hd_mat("HD_Board_Red", (0.66, 0.48, 0.29), roughness=0.48, coat=0.22,
                                albedo_file="board_half_red.png", bump_file="wood_grain_bump.png", bump_strength=0.10, bump_scale=1.5)
    mat_board_blk = make_hd_mat("HD_Board_Black", (0.66, 0.48, 0.29), roughness=0.48, coat=0.22,
                                albedo_file="board_half_black.png", bump_file="wood_grain_bump.png", bump_strength=0.10, bump_scale=1.5)
    mat_oak = make_hd_mat("HD_StageOak", (0.58, 0.39, 0.21), roughness=0.52, coat=0.18,
                          bump_file="wood_grain_bump.png", bump_strength=0.18, bump_scale=2.2)
    mat_walnut = make_hd_mat("HD_StageWalnut", (0.20, 0.12, 0.07), roughness=0.46, coat=0.28,
                             bump_file="wood_grain_bump.png", bump_strength=0.20, bump_scale=2.0)
    mat_roof = make_hd_mat("HD_PagodaTile", (0.15, 0.17, 0.20), roughness=0.38, metallic=0.15, coat=0.35,
                           bump_file="armor_scales_bump.png", bump_strength=0.25, bump_scale=4.0)
    mat_brass = make_hd_mat("HD_StageBrass", (0.85, 0.65, 0.25), roughness=0.26, metallic=0.92)
    mat_river = make_hd_mat("HD_JadeRiver", (0.11, 0.52, 0.55), roughness=0.10, coat=0.95,
                            emission_srgb=(0.06, 0.28, 0.32), emission_strength=0.35)
    mat_glow = make_hd_mat("HD_LanternGlow", (1.0, 0.70, 0.26), roughness=0.25,
                           emission_srgb=(1.0, 0.62, 0.18), emission_strength=5.5)
    mat_tassel = make_hd_mat("HD_StageTassel", (0.82, 0.12, 0.10), roughness=0.65)

    # 1. Half-Board Engraved Slabs
    build_half_board_slab_v2("Board_Half_Red", -5.26, -0.44, True, mat_board_red, mat_oak, stage_col)
    build_half_board_slab_v2("Board_Half_Black", 0.44, 5.26, False, mat_board_blk, mat_oak, stage_col)

    # 2. Tiered Carved Walnut Mechanical Chassis & Jade Chu River Gorge
    make_bevel_box("Stage_CoreChassis", (9.50, 10.85, 0.50), stage_col, mat_walnut, loc=(0, 0, -0.58), bevel=0.04)
    make_bevel_box("Stage_BasePlinth", (10.20, 11.55, 0.18), stage_col, mat_walnut, loc=(0, 0, -0.88), bevel=0.035)
    make_bevel_box("Chu_River_Bed", (9.12, 0.92, 0.16), stage_col, mat_river, loc=(0, 0, -0.24), bevel=0.02)

    # Sculpted Mechanical Rolling Wave Slats inside Chu River!
    for i in range(14):
        wx = -3.9 + i * 0.60
        if abs(wx - (-2.0)) < 0.42 or abs(wx - 2.0) < 0.42:
            continue
        wy = 0.12 * math.sin(i * 1.4)
        slat = make_bevel_box(f"River_Wave_{i}", (0.48, 0.12, 0.055), stage_col, mat_river,
                              loc=(wx, wy, -0.155), rot=(0.15 * ((i % 2) * 2 - 1), 0.06, 0.10), bevel=0.018)

    # 3. Ornate Balustrade Arched Bridges
    build_balustrade_bridge("Bridge_West", -2.0, stage_col, mat_oak, mat_walnut, mat_brass)
    build_balustrade_bridge("Bridge_East",  2.0, stage_col, mat_oak, mat_walnut, mat_brass)

    # 4. Outer Frame Rails + Brass Corner Brackets + Crenellated North/South Fortress Parapets
    make_bevel_box("Frame_Rail_South", (9.35, 0.40, 0.78), stage_col, mat_walnut, loc=(0, -5.46, -0.28), bevel=0.03)
    make_bevel_box("Frame_Rail_North", (9.35, 0.40, 0.78), stage_col, mat_walnut, loc=(0,  5.46, -0.28), bevel=0.03)
    make_bevel_box("Frame_Rail_West",  (0.40, 10.55, 0.78), stage_col, mat_walnut, loc=(-4.76, 0, -0.28), bevel=0.03)
    make_bevel_box("Frame_Rail_East",  (0.40, 10.55, 0.78), stage_col, mat_walnut, loc=( 4.76, 0, -0.28), bevel=0.03)

    # Miniature North & South Fortress Crenellations (微缩城墙垛口) + Brass Guide Rods
    for sy, tag_s in [(-5.46, "S"), (5.46, "N")]:
        make_bevel_box(f"BrassTrack_{tag_s}", (8.6, 0.05, 0.05), stage_col, mat_brass, loc=(0, sy + (0.22 if sy > 0 else -0.22), -0.32), bevel=0.01)
        for mx in [-3.6, -2.7, -1.8, -0.9, 0.0, 0.9, 1.8, 2.7, 3.6]:
            make_bevel_box(f"Battlement_{tag_s}_{mx:.1f}", (0.46, 0.24, 0.14), stage_col, mat_oak, loc=(mx, sy, 0.16), bevel=0.015)

    for sx, tag_e in [(-4.76, "W"), (4.76, "E")]:
        make_bevel_box(f"BrassTrack_{tag_e}", (0.05, 9.6, 0.05), stage_col, mat_brass, loc=(sx + (0.22 if sx > 0 else -0.22), 0, -0.32), bevel=0.01)

    # 5. Open-Spoked Interlocking Brass Clockwork Gear Trains on All 4 Sides!
    gear_trains = [
        ("Gear_S1", (-3.25, -5.70, -0.32), (math.pi / 2, 0.00, 0), 16, 0.44),
        ("Gear_S2", (-2.46, -5.70, -0.32), (math.pi / 2, 0.20, 0), 12, 0.34),
        ("Gear_S3", (-1.80, -5.70, -0.32), (math.pi / 2, 0.05, 0), 10, 0.28),
        ("Gear_S4", ( 1.80, -5.70, -0.32), (math.pi / 2, 0.05, 0), 10, 0.28),
        ("Gear_S5", ( 2.46, -5.70, -0.32), (math.pi / 2, 0.20, 0), 12, 0.34),
        ("Gear_S6", ( 3.25, -5.70, -0.32), (math.pi / 2, 0.00, 0), 16, 0.44),
        ("Gear_N1", (-3.10,  5.70, -0.32), (math.pi / 2, 0.00, 0), 16, 0.44),
        ("Gear_N2", ( 3.10,  5.70, -0.32), (math.pi / 2, 0.00, 0), 16, 0.44),
        ("Gear_W1", (-5.00, -3.30, -0.32), (math.pi / 2, 0.00, math.pi / 2), 16, 0.44),
        ("Gear_W2", (-5.00, -2.50, -0.32), (math.pi / 2, 0.22, math.pi / 2), 12, 0.34),
        ("Gear_W3", (-5.00,  0.00, -0.32), (math.pi / 2, 0.10, math.pi / 2), 18, 0.50),
        ("Gear_W4", (-5.00,  2.50, -0.32), (math.pi / 2, 0.22, math.pi / 2), 12, 0.34),
        ("Gear_W5", (-5.00,  3.30, -0.32), (math.pi / 2, 0.00, math.pi / 2), 16, 0.44),
        ("Gear_E1", ( 5.00, -3.30, -0.32), (math.pi / 2, 0.00, math.pi / 2), 16, 0.44),
        ("Gear_E2", ( 5.00, -2.50, -0.32), (math.pi / 2, 0.22, math.pi / 2), 12, 0.34),
        ("Gear_E3", ( 5.00,  0.00, -0.32), (math.pi / 2, 0.10, math.pi / 2), 18, 0.50),
        ("Gear_E4", ( 5.00,  2.50, -0.32), (math.pi / 2, 0.22, math.pi / 2), 12, 0.34),
        ("Gear_E5", ( 5.00,  3.30, -0.32), (math.pi / 2, 0.00, math.pi / 2), 16, 0.44),
    ]
    for gname, gpos, grot, teeth, rad in gear_trains:
        build_spoked_gear(gname, teeth=teeth, r_outer=rad, thickness=0.10, col=stage_col, mat=mat_brass, loc=gpos, rot=grot, spokes=6)

    # 6. Four Swept-Eave Chinese Corner Pavilion Watchtowers with Glowing Palace Lanterns!
    for tname, tx, ty in [("Watchtower_SW", -4.92, -5.60), ("Watchtower_SE", 4.92, -5.60),
                          ("Watchtower_NW", -4.92,  5.60), ("Watchtower_NE", 4.92,  5.60)]:
        build_pavilion_watchtower(tname, (tx, ty), stage_col, mat_walnut, mat_oak, mat_roof, mat_brass, mat_glow, mat_tassel)

    return stage_col
