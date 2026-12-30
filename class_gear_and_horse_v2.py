import math
import bpy
import bmesh
from mathutils import Vector

from kitbash_library_v2 import (
    create_obj, make_empty, loft_rings, make_curved_plate, make_bevel_box,
    make_sphere_part, build_sculpted_head, build_heroic_torso_and_skirt,
    build_armored_leg_and_cloud_boot, build_armored_arm_and_hand,
)

def build_spoked_gear(name, teeth, r_outer, thickness, col, mat, parent=None, loc=(0, 0, 0), rot=(0, 0, 0), spokes=6):
    """High-craft open-spoked mechanical clockwork gear (镂空辐条精密齿轮)!"""
    bm = bmesh.new()
    r_root = r_outer * 0.84
    r_rim_in = r_outer * 0.64
    r_hub_out = r_outer * 0.28
    r_axle = r_outer * 0.12
    n_seg = teeth * 4
    hz = thickness * 0.5

    vo_t, vo_b, vi_t, vi_b = [], [], [], []
    for i in range(n_seg):
        a = 2.0 * math.pi * i / n_seg
        ph = i % 4
        r = r_outer if ph in (0, 1) else r_root
        aa = a + (0.014 if ph == 0 else (-0.014 if ph == 1 else 0.0))
        vo_t.append(bm.verts.new((r * math.cos(aa), r * math.sin(aa), hz)))
        vo_b.append(bm.verts.new((r * math.cos(aa), r * math.sin(aa), -hz)))
        vi_t.append(bm.verts.new((r_rim_in * math.cos(a), r_rim_in * math.sin(a), hz)))
        vi_b.append(bm.verts.new((r_rim_in * math.cos(a), r_rim_in * math.sin(a), -hz)))

    for i in range(n_seg):
        ni = (i + 1) % n_seg
        bm.faces.new((vo_b[i], vo_b[ni], vo_t[ni], vo_t[i]))
        bm.faces.new((vi_t[i], vi_t[ni], vi_b[ni], vi_b[i]))
        bm.faces.new((vi_t[i], vo_t[i], vo_t[ni], vi_t[ni]))
        bm.faces.new((vo_b[i], vi_b[i], vi_b[ni], vo_b[ni]))

    gear_obj = create_obj(name, bm, col, mat=mat, parent=parent, loc=loc, rot=rot, smooth=False)

    # Central hub + radial spokes
    loft_rings(f"{name}_Hub", [(-hz * 1.3, r_hub_out, r_hub_out), (hz * 1.3, r_hub_out, r_hub_out)],
               16, col, mat, parent=gear_obj)
    loft_rings(f"{name}_AxleCap", [(-hz * 1.6, r_axle, r_axle), (hz * 1.6, r_axle, r_axle)],
               12, col, mat, parent=gear_obj)
    for k in range(spokes // 2):
        make_bevel_box(f"{name}_Spoke_{k}", (r_rim_in * 1.92, r_outer * 0.09, thickness * 0.72),
                       col, mat, parent=gear_obj, rot=(0, 0, k * math.pi / (spokes // 2)), bevel=0.004)
    return gear_obj


# --- High-Craft Ornate Helmets, Crowns & Opera Plumes ---

def build_open_war_helm(name, hr, col, mat_helm, mat_trim, parent, brow_ratio=0.34):
    """Sculpted Chinese warrior helmet dome with flared rim, brow peak, and riveted neck-plates!"""
    bm = bmesh.new()
    segs, rings_n = 24, 8
    rx, ry, rz = hr * 1.05, hr * 1.06, hr * 1.16
    phi_min = math.asin(brow_ratio)
    ring_verts = []
    for ir in range(rings_n):
        t = ir / (rings_n - 1)
        phi = phi_min + t * (math.pi * 0.5 - phi_min)
        cp = math.cos(phi)
        flare = 1.0 + 0.05 * max(0.0, 1.0 - t * 3.0)
        z = rz * math.sin(phi)
        rv = []
        for i in range(segs):
            a = 2.0 * math.pi * i / segs
            rv.append(bm.verts.new((rx * cp * flare * math.cos(a), ry * cp * flare * math.sin(a), z)))
        ring_verts.append(rv)
    for k in range(rings_n - 1):
        r0, r1 = ring_verts[k], ring_verts[k + 1]
        for i in range(segs):
            ni = (i + 1) % segs
            bm.faces.new((r0[i], r0[ni], r1[ni], r1[i]))
    bm.faces.new(ring_verts[-1])
    dome = create_obj(name, bm, col, mat=mat_helm, parent=parent, smooth=True)

    rim_r = hr * 1.09 * math.cos(phi_min)
    rim_z = rz * math.sin(phi_min)
    loft_rings(f"{name}_BrowBand", [(-0.018, rim_r, rim_r), (0.018, rim_r * 0.98, rim_r * 0.98)],
               24, col, mat_trim, parent=dome, loc=(0, 0, rim_z))
    # Front forehead crest emblem (吞口额饰)
    make_bevel_box(f"{name}_FrontCrest", (0.052, 0.028, 0.058), col, mat_trim, parent=dome,
                   loc=(0, -rim_r * 0.98, rim_z + 0.015), bevel=0.010)

    # Curved layered cheek/ear & nape lamellar guards (护耳顿项)
    for sx, sname in [(-1, "L"), (1, "R")]:
        make_curved_plate(f"{name}_CheekGuard_{sname}", radius=hr * 1.02, arc_angle=0.85,
                          z_bot=-hr * 0.45, z_top=rim_z, thickness=0.018, flare_bot=0.026,
                          col=col, mat=mat_helm, parent=dome, rot=(0, 0, sx * math.pi * 0.56))
    make_curved_plate(f"{name}_NapeGuard", radius=hr * 1.03, arc_angle=1.35,
                      z_bot=-hr * 0.48, z_top=rim_z, thickness=0.018, flare_bot=0.036,
                      col=col, mat=mat_helm, parent=dome, rot=(0, 0, math.pi))
    return dome

def build_curved_plume(name, pts_yz, r_base, r_tip, col, mat, parent, loc=(0, 0, 0), rot=(0, 0, 0)):
    """Lofts a graceful curved feather/horsehair plume or curved beard strand along (y, z) path!"""
    rings = []
    n = len(pts_yz)
    for i, (py, pz) in enumerate(pts_yz):
        t = i / max(1, n - 1)
        r = r_base * (1.0 - t) * 0.85 + r_tip * t + r_base * 0.35 * math.sin(t * math.pi)
        rings.append((0.0, py, pz, r * 0.75, r))
    return loft_rings(name, rings, 12, col, mat, parent=parent, loc=loc, rot=rot)

def attach_class_headgear(tag, role, hr, head, col, mats, mat_armor, mat_scales, mat_trim):
    if role == "soldier":
        # Authentic Woven Conical Bamboo Douli Hat seated snugly at brow level (hr * 0.52)!
        hat_root = make_empty(f"{tag}_DouliRoot", (0, 0.01, hr * 0.52), head, col, rot=(-0.06, 0.05, 0))
        loft_rings(
            f"{tag}_DouliCone",
            [(0.00, 0.305, 0.305), (0.040, 0.220, 0.220), (0.092, 0.125, 0.125), (0.138, 0.042, 0.042), (0.156, 0.008, 0.008)],
            24, col, mats["bamboo"], parent=hat_root
        )
        loft_rings(f"{tag}_DouliRim", [(-0.008, 0.308, 0.308), (0.008, 0.306, 0.306)], 24, col, mats["walnut"], parent=hat_root)
        make_sphere_part(f"{tag}_DouliKnot", 0.026, col, mats["walnut"], parent=hat_root, loc=(0, 0, 0.160))
        for k in range(12):
            ang = 2.0 * math.pi * k / 12
            make_bevel_box(f"{tag}_Rib_{k}", (0.010, 0.285, 0.008), col, mats["walnut"], parent=hat_root,
                           loc=(0.14 * math.sin(ang), 0.14 * math.cos(ang), 0.070),
                           rot=(-0.46, 0, -ang), bevel=0.002)

    elif role == "general":
        # Phoenix-Wing Golden Commander Crown raised cleanly to brow_ratio=0.52 so forehead dragon/flame emblem shines!
        helm = build_open_war_helm(f"{tag}_CrownHelm", hr, col, mat_trim, mat_armor, head, brow_ratio=0.52)
        loft_rings(f"{tag}_TopCrown", [(0.0, 0.072, 0.072), (0.06, 0.084, 0.084), (0.12, 0.064, 0.064)],
                   16, col, mat_trim, parent=head, loc=(0, 0.02, hr * 1.14))
        make_sphere_part(f"{tag}_CrownPearl", 0.036, col, mats["tassel_red"], parent=head, loc=(0, 0.02, hr * 1.14 + 0.145))
        for sx, sname in [(-1, "L"), (1, "R")]:
            wing = make_empty(f"{tag}_PhoenixWing_{sname}", (sx * hr * 1.05, 0.03, hr * 0.72), head, col, rot=(-0.22, sx * 0.52, -sx * 0.18))
            for f_i, (flen, fz, fang) in enumerate([(0.22, 0.04, 0.0), (0.18, 0.00, 0.18), (0.14, -0.03, 0.35)]):
                make_bevel_box(f"{tag}_WingFeather_{sname}_{f_i}", (flen, 0.014, 0.032), col, mat_trim,
                               parent=wing, loc=(sx * flen * 0.45, 0, fz), rot=(0, -sx * fang, 0), bevel=0.005)
        # Sleek 3-strand Peking Opera Beard tucked neatly UNDER chin (-hr * 1.02) & flanking outer mouth corners!
        loft_rings(
            f"{tag}_BeardCenter",
            [
                (0.0, -hr * 0.66, -hr * 1.02, 0.040, 0.012),
                (0.0, -hr * 0.74, -hr * 1.48, 0.035, 0.011),
                (0.0, -hr * 0.76, -hr * 2.02, 0.024, 0.009),
                (0.0, -hr * 0.70, -hr * 2.52, 0.005, 0.004),
            ],
            12, col, mats["beard"], parent=head
        )
        for sx, sname in [(-1, "L"), (1, "R")]:
            loft_rings(
                f"{tag}_BeardSide_{sname}",
                [
                    (sx * 0.068, -hr * 0.72, -hr * 0.72, 0.020, 0.009),
                    (sx * 0.084, -hr * 0.78, -hr * 1.22, 0.018, 0.008),
                    (sx * 0.094, -hr * 0.76, -hr * 1.78, 0.011, 0.006),
                    (sx * 0.098, -hr * 0.70, -hr * 2.18, 0.003, 0.003),
                ],
                10, col, mats["beard"], parent=head
            )

    elif role == "guard":
        # Daomadan Golden Lotus Coronet + Wide-Sweeping Twin Pheasant Tail Plumes (刀马旦舒展双雉鸡翎)!
        for sx in (-1, 1):
            make_sphere_part(f"{tag}_HairTemple_{sx}", 0.046, col, mats["beard"], parent=head,
                             loc=(sx * hr * 0.86, -0.02, hr * 0.24), scale=(0.55, 0.85, 1.15))
        make_sphere_part(f"{tag}_BackHairBun", 0.095, col, mats["beard"], parent=head, loc=(0, hr * 0.72, hr * 0.22))
        build_open_war_helm(f"{tag}_LotusCoronet", hr * 0.98, col, mat_trim, mat_armor, head, brow_ratio=0.44)
        make_sphere_part(f"{tag}_FrontGem", 0.028, col, mats["tassel_red"], parent=head, loc=(0, -hr * 0.96, hr * 0.56))
        # Sweeping wide 3D pheasant plumes arching gracefully outward (±X) and backward (+Y)!
        for sx, sname in [(-1, "L"), (1, "R")]:
            plume_rings = [
                (sx * 0.03, 0.01, hr * 1.10, 0.014, 0.010),
                (sx * 0.11, 0.06, hr * 1.95, 0.016, 0.009),
                (sx * 0.22, 0.16, hr * 2.55, 0.015, 0.008),
                (sx * 0.34, 0.30, hr * 2.72, 0.012, 0.006),
                (sx * 0.44, 0.44, hr * 2.40, 0.004, 0.003),
            ]
            loft_rings(f"{tag}_PheasantPlume_{sname}", plume_rings, 10, col, mats["tassel_red"], parent=head)

    elif role in ("minister", "chariot", "cavalry", "cannoneer"):
        if role == "minister":
            helm = build_open_war_helm(f"{tag}_JingHelm", hr, col, mat_scales, mat_trim, head, brow_ratio=0.46)
            make_bevel_box(f"{tag}_DragonRidge", (0.036, hr * 1.45, 0.075), col, mat_trim, parent=helm, loc=(0, 0.04, hr * 1.05), bevel=0.012)
            build_curved_plume(f"{tag}_HelmTassel", [(0.0, 0.0), (0.04, 0.09), (0.13, 0.06), (0.20, -0.04)],
                               0.038, 0.010, col, mats["tassel_red"], parent=helm, loc=(0, 0.05, hr * 1.16))
        elif role == "chariot":
            helm = build_open_war_helm(f"{tag}_ShockHelm", hr, col, mat_armor, mat_trim, head, brow_ratio=0.46)
            loft_rings(f"{tag}_HelmSpikeBase", [(0.0, 0.052, 0.052), (0.04, 0.032, 0.032), (0.15, 0.004, 0.004)],
                       12, col, mat_trim, parent=helm, loc=(0, 0.0, hr * 1.14))
            for deg in range(0, 360, 45):
                a = math.radians(deg)
                make_sphere_part(f"{tag}_HelmRivet_{deg}", 0.013, col, mat_trim, parent=helm,
                                 loc=(hr * 1.02 * math.cos(a), hr * 1.02 * math.sin(a), hr * 0.62))
        elif role == "cavalry":
            helm = build_open_war_helm(f"{tag}_CavHelm", hr, col, mat_armor, mat_trim, head, brow_ratio=0.46)
            for sx in (-1, 1):
                make_bevel_box(f"{tag}_HelmWing_{sx}", (0.11, 0.02, 0.08), col, mat_trim, parent=helm,
                               loc=(sx * hr * 1.12, 0.04, hr * 0.68), rot=(-0.2, sx * 0.45, 0), bevel=0.006)
            build_curved_plume(f"{tag}_CavTail", [(0.0, 0.0), (0.06, 0.11), (0.18, 0.10), (0.30, 0.00)],
                               0.040, 0.008, col, mats["tassel_red"], parent=helm, loc=(0, 0.05, hr * 1.14))
        elif role == "cannoneer":
            helm = build_open_war_helm(f"{tag}_BombCap", hr, col, mats["dark_iron"], mat_trim, head, brow_ratio=0.44)
            make_bevel_box(f"{tag}_GoggleBand", (hr * 2.14, hr * 1.95, 0.036), col, mats["walnut"], parent=head, loc=(0, 0.0, hr * 0.60), bevel=0.008)
            for sx, sname in [(-1, "L"), (1, "R")]:
                gx, gy, gz = sx * 0.058, -hr * 0.96, hr * 0.60
                loft_rings(f"{tag}_GoggleBarrel_{sname}", [(-0.022, 0.048, 0.048), (0.022, 0.044, 0.044)],
                           18, col, mat_trim, parent=head, loc=(gx, gy, gz), rot=(math.pi / 2, 0, 0))
                make_sphere_part(f"{tag}_GoggleGlass_{sname}", 0.036, col, mats["glass_cyan"], parent=head,
                                 loc=(gx, gy - 0.016, gz), scale=(1.0, 0.38, 1.0))


# --- High-Craft Sculpted Weapons ---

def build_diamond_jian_sword(prefix, col, mats, mat_trim, parent):
    """Sculpted 4-ridge diamond-blade Chinese Jian sword held proudly out to the right side, completely clear of the face!"""
    root = make_empty(f"{prefix}_JianSword", (0.02, 0, 0), parent, col, rot=(1.15, 0.62, -0.25))
    # Ribbed grip + ring pommel + tassel
    loft_rings(f"{prefix}_Grip", [(-0.12, 0.020, 0.016), (0.03, 0.022, 0.018)], 12, col, mats["walnut"], parent=root)
    make_sphere_part(f"{prefix}_Pommel", 0.028, col, mat_trim, parent=root, loc=(0, 0, -0.13), scale=(1.0, 0.7, 1.0))
    build_curved_plume(f"{prefix}_SwordTassel", [(0.0, 0.0), (0.03, -0.06), (0.05, -0.13)], 0.016, 0.024, col, mats["tassel_red"], parent=root, loc=(0, 0, -0.15))

    # Cloud-wing golden crossguard (如意剑格)
    make_bevel_box(f"{prefix}_Crossguard", (0.16, 0.042, 0.038), col, mat_trim, parent=root, loc=(0, 0, 0.042), bevel=0.012)
    for sx in (-1, 1):
        make_sphere_part(f"{prefix}_GuardScroll_{sx}", 0.026, col, mat_trim, parent=root, loc=(sx * 0.082, 0, 0.052))

    # True 4-facet diamond cross-section steel blade tapering to needle point!
    loft_rings(
        f"{prefix}_DiamondBlade",
        [(0.06, 0.044, 0.014), (0.28, 0.040, 0.013), (0.52, 0.032, 0.010), (0.66, 0.002, 0.002)],
        4, col, mats["steel"], parent=root, smooth=False
    )
    return root

def build_curved_yanling_saber(prefix, col, mats, mat_trim, parent):
    """True curved Chinese Yanling/Willow-Leaf Saber (弧形雁翎弯刀)!"""
    root = make_empty(f"{prefix}_CurvedSaber", (0, 0, 0), parent, col, rot=(1.36, 0, 0))
    loft_rings(f"{prefix}_SaberGrip", [(-0.11, 0.018, 0.015), (0.025, 0.020, 0.017)], 12, col, mats["walnut"], parent=root)
    loft_rings(f"{prefix}_DiscGuard", [(0.022, 0.058, 0.048), (0.040, 0.054, 0.045)], 16, col, mat_trim, parent=root)

    # Curved single-edge saber blade mesh sweeping gracefully along -Y/+Z!
    bm = bmesh.new()
    stations = [
        # (z, y_edge, y_spine, half_thick)
        (0.04, -0.022,  0.020, 0.007),
        (0.16, -0.026,  0.018, 0.007),
        (0.30, -0.036,  0.010, 0.006),
        (0.43, -0.054, -0.006, 0.005),
        (0.53, -0.078, -0.032, 0.004),
        (0.59, -0.092, -0.078, 0.001),
    ]
    rings = []
    for z, ye, ys, ht in stations:
        ym = 0.55 * ys + 0.45 * ye
        r = [
            bm.verts.new((0.0, ye, z)),       # razor cutting edge (-Y front)
            bm.verts.new((ht, ym, z)),        # right cheek ridge
            bm.verts.new((ht * 0.8, ys, z)),  # right spine
            bm.verts.new((-ht * 0.8, ys, z)), # left spine
            bm.verts.new((-ht, ym, z)),       # left cheek ridge
        ]
        rings.append(r)
    for k in range(len(rings) - 1):
        r0, r1 = rings[k], rings[k + 1]
        for i in range(5):
            ni = (i + 1) % 5
            bm.faces.new((r0[i], r0[ni], r1[ni], r1[i]))
    bm.faces.new(rings[-1])
    create_obj(f"{prefix}_CurvedBlade", bm, col, mat=mats["steel"], parent=root, smooth=False)
    return root

def build_melon_mace_and_shield(tag, col, mats, mat_armor, mat_trim, right_hand, left_elbow):
    """8-Fluted Golden Melon Heavy Mace (八棱金瓜重锤) + Domed Riveted Lion-Boss Round Shield!"""
    # 1. Right Hand: 8-Fluted Golden Melon Mace
    mace = make_empty(f"{tag}_MelonMace", (0, 0, 0), right_hand, col, rot=(1.30, 0, 0))
    loft_rings(f"{tag}_MaceShaft", [(-0.16, 0.021, 0.021), (0.34, 0.023, 0.023)], 14, col, mats["walnut"], parent=mace)
    loft_rings(f"{tag}_MaceLotus", [(0.32, 0.032, 0.032), (0.36, 0.062, 0.062)], 16, col, mat_trim, parent=mace)
    # Central core + 8 radial sculpted melon ribs!
    make_sphere_part(f"{tag}_MelonCore", 0.078, col, mat_trim, parent=mace, loc=(0, 0, 0.44), scale=(1.0, 1.0, 1.22))
    for k in range(8):
        ang = 2.0 * math.pi * k / 8
        make_sphere_part(f"{tag}_MelonLobe_{k}", 0.046, col, mat_trim, parent=mace,
                         loc=(0.052 * math.cos(ang), 0.052 * math.sin(ang), 0.44), scale=(0.85, 0.85, 1.85))
    loft_rings(f"{tag}_MaceFinial", [(0.52, 0.036, 0.036), (0.58, 0.004, 0.004)], 12, col, mat_trim, parent=mace)

    # 2. Left Forearm: Domed Convex War-Shield with 12 Brass Rivets & Central Boss
    shd = make_empty(f"{tag}_RoundShield", (-0.075, -0.02, -0.08), left_elbow, col, rot=(0, -math.pi / 2, 0))
    loft_rings(f"{tag}_ShieldDome", [(0.0, 0.225, 0.225), (0.018, 0.215, 0.215), (0.042, 0.14, 0.14), (0.058, 0.01, 0.01)],
               24, col, mat_armor, parent=shd)
    loft_rings(f"{tag}_ShieldRim", [(-0.008, 0.232, 0.232), (0.020, 0.228, 0.228)], 24, col, mat_trim, parent=shd)
    make_sphere_part(f"{tag}_ShieldBoss", 0.068, col, mat_trim, parent=shd, loc=(0, 0, 0.052), scale=(1.0, 1.0, 0.55))
    for k in range(12):
        a = 2.0 * math.pi * k / 12
        make_sphere_part(f"{tag}_ShieldRivet_{k}", 0.012, col, mat_trim, parent=shd, loc=(0.20 * math.cos(a), 0.20 * math.sin(a), 0.022))

def build_12spoke_chariot_wheel(prefix, col, mats, mat_armor, mat_trim, parent, side_sign):
    """High-craft 12-spoke iron-rimmed wooden war-chariot wheel shield with central ramming spike!"""
    hub = make_empty(f"{prefix}_ChariotWheel", (side_sign * 0.075, 0, -0.07), parent, col, rot=(0, math.pi / 2, 0))
    # Iron outer tire + Hardwood felloe ring
    bm = bmesh.new()
    segs = 28
    r_tire, r_wood, r_in, w = 0.265, 0.248, 0.195, 0.058
    vt_t, vt_b, vi_t, vi_b = [], [], [], []
    for i in range(segs):
        a = 2.0 * math.pi * i / segs
        ca, sa = math.cos(a), math.sin(a)
        vt_t.append(bm.verts.new((r_tire * ca, r_tire * sa, w * 0.5)))
        vt_b.append(bm.verts.new((r_tire * ca, r_tire * sa, -w * 0.5)))
        vi_t.append(bm.verts.new((r_in * ca, r_in * sa, w * 0.45)))
        vi_b.append(bm.verts.new((r_in * ca, r_in * sa, -w * 0.45)))
    for i in range(segs):
        ni = (i + 1) % segs
        bm.faces.new((vt_b[i], vt_b[ni], vt_t[ni], vt_t[i]))
        bm.faces.new((vi_t[i], vi_t[ni], vi_b[ni], vi_b[i]))
        bm.faces.new((vi_t[i], vt_t[i], vt_t[ni], vi_t[ni]))
        bm.faces.new((vt_b[i], vi_b[i], vi_b[ni], vt_b[ni]))
    create_obj(f"{prefix}_WheelFelloe", bm, col, mat=mats["walnut"], parent=hub, smooth=True)

    # 12 Turned Wooden Spokes + Brass Rivets + Tiered Hub Spike!
    for k in range(6):
        make_bevel_box(f"{prefix}_Spoke_{k}", (0.41, 0.024, 0.026), col, mats["oak"], parent=hub, rot=(0, 0, k * math.pi / 6), bevel=0.006)
    for k in range(12):
        a = 2.0 * math.pi * k / 12
        make_sphere_part(f"{prefix}_RimStud_{k}", 0.013, col, mat_trim, parent=hub, loc=(0.225 * math.cos(a), 0.225 * math.sin(a), side_sign * 0.028))

    sz = side_sign
    loft_rings(f"{prefix}_AxleHub", [(-0.04, 0.072, 0.072), (0.04, 0.072, 0.072)], 16, col, mat_armor, parent=hub)
    loft_rings(f"{prefix}_HubSpike", [(0.0, 0.058, 0.058), (0.05, 0.036, 0.036), (0.14, 0.003, 0.003)],
               12, col, mat_trim, parent=hub, loc=(0, 0, sz * 0.035), rot=(0 if sz > 0 else math.pi, 0, 0))

def build_tasseled_spear(prefix, col, mats, mat_trim, parent, length=0.98, local_pitch=1.02):
    """Turned ash/oak spear with metallic collar, flaring crimson horsehair tassel (红缨), and 4-facet steel head!"""
    root = make_empty(f"{prefix}_Spear", (0, 0, 0), parent, col, rot=(local_pitch, 0, 0))
    z0 = -0.26
    loft_rings(f"{prefix}_Shaft", [(z0, 0.016, 0.016), (z0 + length * 0.5, 0.019, 0.019), (z0 + length, 0.016, 0.016)],
               12, col, mats["oak"], parent=root)
    # Butt cap + grip ring
    loft_rings(f"{prefix}_ButtCap", [(z0 - 0.03, 0.006, 0.006), (z0 + 0.02, 0.020, 0.020)], 10, col, mat_trim, parent=root)
    # Flaring Crimson Horsehair Tassel (立体红缨)!
    zt = z0 + length
    loft_rings(f"{prefix}_RedTassel", [(zt - 0.05, 0.046, 0.046), (zt - 0.01, 0.034, 0.034), (zt + 0.03, 0.022, 0.022)],
               14, col, mats["tassel_red"], parent=root)
    loft_rings(f"{prefix}_Collar", [(zt + 0.01, 0.024, 0.024), (zt + 0.045, 0.020, 0.020)], 12, col, mat_trim, parent=root)
    # Forged 4-facet diamond steel spearhead
    loft_rings(f"{prefix}_Blade", [(zt + 0.04, 0.014, 0.008), (zt + 0.09, 0.038, 0.014), (zt + 0.25, 0.002, 0.002)],
               4, col, mats["steel"], parent=root, smooth=False)
    return root

def build_tiger_bombard_cannon(prefix, col, mats, mat_trim, parent):
    """True hollow-bored multi-ringed bronze/cast-iron Tiger Bombard hand-cannon with sparking top fuse!"""
    root = make_empty(f"{prefix}_TigerCannon", (0, -0.22, 0.06), parent, col, rot=(math.pi * 0.44, 0, 0))
    make_sphere_part(f"{prefix}_Cascabel", 0.044, col, mat_trim, parent=root, loc=(0, 0, -0.15))
    # Loft outer barrel contour AND turn inward at z=0.39 down into deep recessed hollow bore (z=0.06)!
    loft_rings(
        f"{prefix}_CannonBarrel",
        [
            (-0.12, 0.105, 0.105),
            ( 0.02, 0.118, 0.118),
            ( 0.16, 0.098, 0.098),
            ( 0.31, 0.116, 0.116),
            ( 0.36, 0.138, 0.138),
            ( 0.39, 0.134, 0.134),
            ( 0.39, 0.084, 0.084),  # thick muzzle lip turning inward!
            ( 0.35, 0.080, 0.080),
            ( 0.06, 0.072, 0.072),  # deep dark recessed cannon bore!
        ],
        24, col, mats["dark_iron"], parent=root
    )
    for idx, rz in enumerate([-0.08, 0.06, 0.20, 0.35]):
        rr = 0.126 if idx < 3 else 0.144
        ri = 0.092
        loft_rings(
            f"{prefix}_BrassBand_{idx}",
            [(rz - 0.015, ri, ri), (rz - 0.015, rr, rr), (rz + 0.015, rr, rr), (rz + 0.015, ri, ri)],
            24, col, mat_trim, parent=root, cap_ends=False
        )
    for sx in (-1, 1):
        loft_rings(f"{prefix}_Trunnion_{sx}", [(0.0, 0.032, 0.032), (0.055, 0.028, 0.028)], 12, col, mat_trim,
                   parent=root, loc=(sx * 0.11, 0, 0.06), rot=(0, sx * math.pi / 2, 0))
    build_curved_plume(f"{prefix}_Fuse", [(0.11, -0.04), (0.16, -0.02), (0.20, -0.05)], 0.012, 0.010, col, mats["bamboo"], parent=root)
    make_sphere_part(f"{prefix}_Spark", 0.028, col, mats["spark"], parent=root, loc=(0, 0.20, -0.05))
    return root


# --- Streamlined Sculpted Mechanical Warhorse (流线型精雕齿轮机关战马) ---

def build_sculpted_mech_horse(prefix, col, mats, mat_armor, mat_scales, mat_trim, parent_root):
    """
    Replaces blocky v1 box-horse with an anatomical multi-station lofted wooden mechanical warhorse!
    Features muscular chest & croup, S-arched equine neck, tapered muzzle with brass bit & reins,
    ornate Chamfron face armor, layered carved wooden mane, high-pommel war saddle with brass stirrups,
    dual interlocking open-spoked clockwork gears on flanks, and sculpted equine legs with iron hooves!
    """
    horse = make_empty(f"{prefix}_MechHorse", (0, 0, 0), parent_root, col)

    # 1. Anatomical Equine Torso Loft along Y (from -0.34 front chest to +0.34 croup) at Z=0.51!
    bm = bmesh.new()
    segs = 22
    # (cy, cz_offset, rx_width, rz_height)
    body_stations = [
        (-0.36,  0.02, 0.075, 0.080),  # front breast point
        (-0.28,  0.01, 0.155, 0.155),  # muscular pectoral chest
        (-0.14,  0.00, 0.168, 0.165),  # deep ribcage
        ( 0.02, -0.01, 0.152, 0.148),  # saddle waist taper
        ( 0.18,  0.01, 0.166, 0.160),  # powerful hindquarters / croup
        ( 0.31,  0.00, 0.135, 0.135),  # rear hip rounding
        ( 0.37, -0.01, 0.055, 0.055),  # dock
    ]
    rings = []
    for cy, czo, rx, rz in body_stations:
        rv = []
        for i in range(segs):
            a = 2.0 * math.pi * i / segs
            rv.append(bm.verts.new((rx * math.cos(a), cy, 0.51 + czo + rz * math.sin(a))))
        rings.append(rv)
    for k in range(len(rings) - 1):
        r0, r1 = rings[k], rings[k + 1]
        for i in range(segs):
            ni = (i + 1) % segs
            bm.faces.new((r0[i], r1[i], r1[ni], r0[ni]))
    bm.faces.new(rings[0])
    bm.faces.new(list(reversed(rings[-1])))
    body = create_obj(f"{prefix}_HorseBody", bm, col, mat=mats["oak"], parent=horse, smooth=True)

    # 2. High-Pommel War Saddle, Lamellar Saddlecloth & Hanging Brass Stirrups!
    make_curved_plate(f"{prefix}_SaddleCloth_L", radius=0.156, arc_angle=1.35, z_bot=-0.13, z_top=0.05,
                      thickness=0.016, flare_bot=0.035, col=col, mat=mat_scales, parent=body, loc=(0, 0.01, 0.53), rot=(0, 0, -math.pi * 0.5))
    make_curved_plate(f"{prefix}_SaddleCloth_R", radius=0.156, arc_angle=1.35, z_bot=-0.13, z_top=0.05,
                      thickness=0.016, flare_bot=0.035, col=col, mat=mat_scales, parent=body, loc=(0, 0.01, 0.53), rot=(0, 0, math.pi * 0.5))
    make_bevel_box(f"{prefix}_SaddleSeat", (0.24, 0.26, 0.06), col, mats["walnut"], parent=body, loc=(0, 0.01, 0.65), bevel=0.018)
    make_bevel_box(f"{prefix}_Pommel", (0.18, 0.045, 0.09), col, mat_trim, parent=body, loc=(0, -0.11, 0.69), rot=(0.25, 0, 0), bevel=0.012)
    make_bevel_box(f"{prefix}_Cantle", (0.20, 0.050, 0.10), col, mat_trim, parent=body, loc=(0, 0.13, 0.69), rot=(-0.28, 0, 0), bevel=0.012)

    # 3. Dual Interlocking Open-Spoked Brass Clockwork Gears on Both Flanks!
    for sx, sname in [(-1, "L"), (1, "R")]:
        build_spoked_gear(f"{prefix}_FlankGearBig_{sname}", teeth=12, r_outer=0.112, thickness=0.026,
                          col=col, mat=mat_trim, parent=body, loc=(sx * 0.168, 0.20, 0.52), rot=(0, math.pi / 2, 0), spokes=6)
        build_spoked_gear(f"{prefix}_FlankGearSmall_{sname}", teeth=8, r_outer=0.072, thickness=0.026,
                          col=col, mat=mat_trim, parent=body, loc=(sx * 0.162, -0.22, 0.51), rot=(0, math.pi / 2, 0.35), spokes=4)

    # 4. Graceful S-Arched Equine Neck & Layered Carved Wooden Mane!
    neck = loft_rings(
        f"{prefix}_HorseNeck",
        [
            (0.0, -0.24, 0.56, 0.115, 0.125),
            (0.0, -0.30, 0.66, 0.098, 0.112),
            (0.0, -0.35, 0.77, 0.082, 0.098),
            (0.0, -0.38, 0.87, 0.070, 0.084),
        ],
        18, col, mats["oak"], parent=horse
    )
    # 5 Layered Carved Mane Locks along neck crest
    for mi, (my, mz, mr) in enumerate([(-0.18, 0.63, 0.045), (-0.23, 0.71, 0.046), (-0.28, 0.79, 0.044), (-0.32, 0.86, 0.040), (-0.36, 0.92, 0.035)]):
        make_bevel_box(f"{prefix}_ManeLock_{mi}", (0.042, 0.085, mr * 1.8), col, mats["walnut"],
                       parent=horse, loc=(0, my, mz), rot=(0.45, 0, 0), bevel=0.012)

    # 5. Sculpted Tapered Equine Head + Metallic Chamfron Face-Armor + Ears + Brass Bridle Bit!
    head_pivot = make_empty(f"{prefix}_HorseHeadPivot", (0, -0.38, 0.88), horse, col, rot=(0.42, 0, 0))
    # Tapered loft from broad poll/cheek (z=0.04) down-forward along -Y to narrow sculpted muzzle (y=-0.30)!
    bm_h = bmesh.new()
    h_stations = [
        ( 0.04,  0.02, 0.082, 0.086),  # poll & cranium
        (-0.05,  0.00, 0.086, 0.088),  # wide jaw / cheek jowl
        (-0.15, -0.02, 0.064, 0.068),  # nasal bridge taper
        (-0.25, -0.03, 0.054, 0.056),  # muzzle / nostrils flare
        (-0.30, -0.03, 0.036, 0.038),  # upper/lower lip tip
    ]
    hrings = []
    for cy, cz, rx, rz in h_stations:
        rv = []
        for i in range(18):
            a = 2.0 * math.pi * i / 18
            rv.append(bm_h.verts.new((rx * math.cos(a), cy, cz + rz * math.sin(a))))
        hrings.append(rv)
    for k in range(len(hrings) - 1):
        r0, r1 = hrings[k], hrings[k + 1]
        for i in range(18):
            ni = (i + 1) % 18
            bm_h.faces.new((r0[i], r1[i], r1[ni], r0[ni]))
    bm_h.faces.new(hrings[0])
    bm_h.faces.new(list(reversed(hrings[-1])))
    create_obj(f"{prefix}_HorseSkull", bm_h, col, mat=mats["oak"], parent=head_pivot, smooth=True)

    # Ornate Metallic Chamfron Face-Plate (金属马面甲)
    make_bevel_box(f"{prefix}_Chamfron", (0.095, 0.22, 0.026), col, mat_trim, parent=head_pivot, loc=(0, -0.12, 0.058), rot=(-0.16, 0, 0), bevel=0.008)
    for sx in (-1, 1):
        # Alert pointed equine ears
        loft_rings(f"{prefix}_Ear_{sx}", [(0.0, 0.024, 0.018), (0.05, 0.020, 0.014), (0.11, 0.003, 0.003)],
                   10, col, mats["oak"], parent=head_pivot, loc=(sx * 0.052, 0.02, 0.075), rot=(-0.2, sx * 0.24, 0))
        # Expressive dark eyes + brass bridle bit rings at mouth corners!
        make_sphere_part(f"{prefix}_Eye_{sx}", 0.022, col, mats["beard"], parent=head_pivot, loc=(sx * 0.078, -0.07, 0.025))
        loft_rings(f"{prefix}_BitRing_{sx}", [(-0.006, 0.024, 0.024), (0.006, 0.024, 0.024)],
                   12, col, mat_trim, parent=head_pivot, loc=(sx * 0.056, -0.23, -0.04), rot=(0, math.pi / 2, 0))

    # Flowing S-curved carved wooden horse tail!
    build_curved_plume(f"{prefix}_HorseTail", [(0.0, 0.0), (0.08, -0.05), (0.14, -0.18), (0.12, -0.32)],
                       0.048, 0.014, col, mats["walnut"], parent=horse, loc=(0, 0.35, 0.52))

    # 6. Four Sculpted Articulated Equine Legs with Fetlock Joints & Iron-Shod Hooves at Z=0.0!
    leg_specs = [
        ("FL", -0.125, -0.23, -0.08),
        ("FR",  0.125, -0.23,  0.06),
        ("BL", -0.125,  0.22,  0.06),
        ("BR",  0.125,  0.22, -0.08),
    ]
    for ltag, lx, ly, pose_ang in leg_specs:
        hip = make_sphere_part(f"{prefix}_HorseHip_{ltag}", 0.056, col, mats["walnut"], parent=horse, loc=(lx, ly, 0.45))
        hip.rotation_euler = (pose_ang, 0, 0)
        # Muscular upper gaskin/forearm tapering down to knee
        loft_rings(f"{prefix}_HorseUpper_{ltag}", [(-0.21, 0.038, 0.040), (-0.10, 0.052, 0.056), (0.0, 0.050, 0.052)],
                   14, col, mats["oak"], parent=hip)
        knee = make_sphere_part(f"{prefix}_HorseKnee_{ltag}", 0.042, col, mats["walnut"], parent=hip, loc=(0, 0, -0.215))
        knee.rotation_euler = (-pose_ang * 0.85, 0, 0)
        # Sleek cannon bone + flared hoof landing on Z=0.0
        loft_rings(f"{prefix}_HorseCannon_{ltag}", [(-0.18, 0.032, 0.034), (0.0, 0.036, 0.038)],
                   14, col, mats["oak"], parent=knee)
        loft_rings(f"{prefix}_HorseHoof_{ltag}", [(-0.235, 0.052, 0.056), (-0.18, 0.038, 0.040)],
                   14, col, mats["dark_iron"], parent=knee)

    return horse


# --- Master Embroidered Back Banners (带流苏飘带与雕花旗顶的弧形刺绣靠旗) ---

def build_ornate_back_banner(name, col, mat_flag, mat_pole, mat_trim, mat_tassel, parent, loc, rot,
                             banner_w=0.29, banner_h=0.45, pole_len=0.94, side_dir=1):
    pole_root = make_empty(name, loc, parent, col, rot=rot)
    # Turned bamboo-segmented flagpole + dragon-spear brass finial + crimson tassel tuft!
    loft_rings(f"{name}_Pole", [(0.0, 0.017, 0.017), (pole_len, 0.014, 0.014)], 12, col, mat_pole, parent=pole_root)
    for ring_z in (0.28, 0.56, pole_len - 0.05):
        loft_rings(f"{name}_PoleRing_{int(ring_z*100)}", [(ring_z - 0.01, 0.021, 0.021), (ring_z + 0.01, 0.021, 0.021)],
                   12, col, mat_trim, parent=pole_root)
    loft_rings(f"{name}_SpearFinial", [(pole_len, 0.026, 0.026), (pole_len + 0.04, 0.032, 0.014), (pole_len + 0.14, 0.002, 0.002)],
               8, col, mat_trim, parent=pole_root)
    loft_rings(f"{name}_FinialTassel", [(pole_len - 0.03, 0.034, 0.034), (pole_len + 0.01, 0.018, 0.018)],
               12, col, mat_tassel, parent=pole_root)

    if side_dir < 0:
        x_left, x_right = -(0.022 + banner_w), -0.022
        cb_x0, cb_x1 = -0.01, -(0.05 + banner_w)
    else:
        x_left, x_right = 0.022, 0.022 + banner_w
        cb_x0, cb_x1 = 0.01, (0.05 + banner_w)

    # Ornate crossbar with brass end-cap
    cb_len = abs(cb_x1 - cb_x0)
    loft_rings(f"{name}_Crossbar", [(0.0, 0.014, 0.014), (cb_len, 0.012, 0.012)], 10, col, mat_pole,
               parent=pole_root, loc=(cb_x0, 0, pole_len - 0.035), rot=(0, (-math.pi / 2 if side_dir < 0 else math.pi / 2), 0))
    make_sphere_part(f"{name}_CrossbarCap", 0.022, col, mat_trim, parent=pole_root, loc=(cb_x1, 0, pole_len - 0.035))

    # Double-sided billowing embroidered banner + fluttering side streamer (飘带)!
    bm = bmesh.new()
    nx, nz = 6, 7
    thick = 0.010
    z_top = pole_len - 0.045
    z_bot = z_top - banner_h
    front_g, back_g = [], []
    for iz in range(nz + 1):
        tz = iz / nz
        z = z_bot + tz * banner_h
        flutter = 0.022 * math.sin(tz * math.pi)
        fr, br = [], []
        for ix in range(nx + 1):
            tx = ix / nx
            x = x_left + tx * (x_right - x_left)
            wy = flutter * math.sin(tx * math.pi * 1.15)
            fr.append(bm.verts.new((x, -thick * 0.5 + wy, z)))
            br.append(bm.verts.new((x, thick * 0.5 + wy, z)))
        front_g.append(fr)
        back_g.append(br)

    uv_layer = bm.loops.layers.uv.new("UVMap")
    for iz in range(nz):
        for ix in range(nx):
            f = bm.faces.new((front_g[iz][ix], front_g[iz][ix + 1], front_g[iz + 1][ix + 1], front_g[iz + 1][ix]))
            for loop, uv in zip(f.loops, [(ix / nx, iz / nz), ((ix + 1) / nx, iz / nz), ((ix + 1) / nx, (iz + 1) / nz), (ix / nx, (iz + 1) / nz)]):
                loop[uv_layer].uv = uv
            fb = bm.faces.new((back_g[iz][ix], back_g[iz + 1][ix], back_g[iz + 1][ix + 1], back_g[iz][ix + 1]))
            for loop, uv in zip(fb.loops, [(1.0 - ix / nx, iz / nz), (1.0 - ix / nx, (iz + 1) / nz), (1.0 - (ix + 1) / nx, (iz + 1) / nz), (1.0 - (ix + 1) / nx, iz / nz)]):
                loop[uv_layer].uv = uv
    create_obj(f"{name}_Cloth", bm, col, mat=mat_flag, parent=pole_root, smooth=True)
    return pole_root


# --- Complete V2 High-Craft Puppet Builder ---

def build_puppet_v2(role, faction, col, mats, location=(0, 0, 0), facing_north=True):
    tag = f"Puppet_{faction.capitalize()}_{role.capitalize()}"
    idx = 1
    base_tag = tag
    while tag in bpy.data.objects:
        idx += 1
        tag = f"{base_tag}_{idx}"

    root = make_empty(tag, location, None, col, rot=(0, 0, math.pi if facing_north else 0.0))

    mat_armor = mats["red_lacquer"] if faction == "red" else mats["black_lacquer"]
    mat_scales = mats["red_scales"] if faction == "red" else mats["black_scales"]
    mat_trim = mats["red_trim"] if faction == "red" else mats["black_trim"]
    mat_face = mats[f"face_{role}"]
    mat_flag = mats[f"flag_{faction}_{role}"]

    SPECS = {
        "soldier":   {"sw": 0.86, "hip_z": 0.35, "torso_h": 0.29, "hr": 0.146, "face_shape": "comic",  "double_flag": False},
        "cannoneer": {"sw": 1.05, "hip_z": 0.37, "torso_h": 0.31, "hr": 0.150, "face_shape": "comic",  "double_flag": True},
        "guard":     {"sw": 0.84, "hip_z": 0.43, "torso_h": 0.34, "hr": 0.136, "face_shape": "maiden", "double_flag": True},
        "minister":  {"sw": 1.18, "hip_z": 0.41, "torso_h": 0.36, "hr": 0.152, "face_shape": "heroic", "double_flag": True},
        "chariot":   {"sw": 1.20, "hip_z": 0.41, "torso_h": 0.37, "hr": 0.150, "face_shape": "heroic", "double_flag": True},
        "general":   {"sw": 1.10, "hip_z": 0.44, "torso_h": 0.38, "hr": 0.152, "face_shape": "heroic", "double_flag": True},
        "cavalry":   {"sw": 0.96, "hip_z": 0.69, "torso_h": 0.33, "hr": 0.142, "face_shape": "heroic", "double_flag": True},
    }[role]

    sw, hip_z, torso_h, hr = SPECS["sw"], SPECS["hip_z"], SPECS["torso_h"], SPECS["hr"]

    if role == "cavalry":
        build_sculpted_mech_horse(tag, col, mats, mat_armor, mat_scales, mat_trim, root)

    # 1. Heroic Cuirass Torso + Girdle + Lamellar Skirt Tassets
    pelvis, torso = build_heroic_torso_and_skirt(tag, role, sw, hip_z, torso_h, col, mats, mat_armor, mat_scales, mat_trim, root)

    # 2. Legs & Upturned Cloud-Toe Boots
    if role == "cavalry":
        for sx, sname in [(-1, "L"), (1, "R")]:
            hip_j = make_sphere_part(f"{tag}_Hip_{sname}", 0.052, col, mats["oak"], parent=pelvis, loc=(sx * 0.14, 0, -0.03))
            hip_j.rotation_euler = (0.32, -sx * 0.50, 0)
            loft_rings(f"{tag}_Thigh_{sname}", [(-0.18, 0.044, 0.044), (0.0, 0.054, 0.054)], 14, col, mat_armor, parent=hip_j)
            knee_j = make_sphere_part(f"{tag}_Knee_{sname}", 0.044, col, mats["oak"], parent=hip_j, loc=(0, 0, -0.185))
            knee_j.rotation_euler = (-0.52, sx * 0.36, 0)
            loft_rings(f"{tag}_Shin_{sname}", [(-0.16, 0.038, 0.040), (0.0, 0.046, 0.048)], 14, col, mat_armor, parent=knee_j)
            make_bevel_box(f"{tag}_Boot_{sname}", (0.085, 0.145, 0.060), col, mats["walnut"], parent=knee_j, loc=(0, -0.02, -0.17), bevel=0.015)
    else:
        for sx, sname in [(-1, "L"), (1, "R")]:
            build_armored_leg_and_cloud_boot(tag, sname, sx, role, sw, hip_z, col, mats, mat_armor, mat_trim, pelvis)

    # 3. 3D Sculpted Wooden Opera Head + Ornate Crown/Helmet/Douli
    neck_j = make_sphere_part(f"{tag}_NeckJoint", 0.050, col, mats["oak"], parent=torso, loc=(0, 0, torso_h + 0.022))
    head = build_sculpted_head(f"{tag}_Head", hr, SPECS["face_shape"], col, mat_face, mats["oak"], parent=neck_j, loc=(0, 0, hr * 0.96))
    attach_class_headgear(tag, role, hr, head, col, mats, mat_armor, mat_scales, mat_trim)

    # 4. Sculpted Pauldrons, Bracer Arms, Puppet Fists & High-Craft Weapons!
    sh_x = (0.162 if role == "guard" else 0.182) * sw
    sh_z = torso_h * 0.80
    left_elbow_ref, right_hand_ref = None, None

    for sx, sname in [(-1, "L"), (1, "R")]:
        if role == "cannoneer":
            ap, ep = (-0.58, sx * 0.18, -sx * 0.22), (-0.52, 0, sx * 0.28)
        elif role == "soldier" and sname == "R":
            ap, ep = (-0.46, -0.08, 0), (-0.38, 0, 0)
        elif role == "cavalry" and sname == "R":
            ap, ep = (-0.50, -0.10, 0), (-0.38, 0, 0)
        elif role == "guard":
            ap, ep = (-0.38, -sx * 0.18, 0), (-0.38, 0, 0)
        elif role == "minister":
            ap = (-0.42, -0.12, 0) if sname == "R" else (-0.34, 0.16, 0)
            ep = (-0.38, 0, 0)
        elif role == "general" and sname == "R":
            ap, ep = (-0.34, -0.32, -0.15), (-0.32, 0, 0)
        else:
            ap, ep = (-0.14, -sx * 0.12, 0), (-0.28, 0, 0)

        _, elb_j, wrist = build_armored_arm_and_hand(
            tag, sname, sx, role, sw, (sx * sh_x, 0, sh_z), ap, ep, col, mats, mat_armor, mat_scales, mat_trim, torso
        )
        if sname == "L":
            left_elbow_ref = elb_j
        else:
            right_hand_ref = wrist

        if role == "soldier" and sname == "R":
            build_tasseled_spear(tag, col, mats, mat_trim, wrist, length=0.95, local_pitch=1.02)
        elif role == "cavalry" and sname == "R":
            build_tasseled_spear(tag, col, mats, mat_trim, wrist, length=1.28, local_pitch=1.26)
        elif role == "general" and sname == "R":
            build_diamond_jian_sword(tag, col, mats, mat_trim, wrist)
        elif role == "guard":
            build_curved_yanling_saber(f"{tag}_{sname}", col, mats, mat_trim, wrist)
        elif role == "chariot":
            build_12spoke_chariot_wheel(f"{tag}_{sname}", col, mats, mat_armor, mat_trim, elb_j, sx)

    if role == "minister":
        build_melon_mace_and_shield(tag, col, mats, mat_armor, mat_trim, right_hand_ref, left_elbow_ref)
    elif role == "cannoneer":
        build_tiger_bombard_cannon(tag, col, mats, mat_trim, torso)

    # 5. Carved Tiger-Plaque Back Flag Socket & Embroidered Battle Banners (靠旗/令旗)!
    back_mount = make_bevel_box(f"{tag}_FlagPlaque", (0.13, 0.06, 0.12), col, mat_trim,
                                parent=torso, loc=(0, 0.125 * sw, torso_h * 0.58), bevel=0.015)
    if not SPECS["double_flag"]:
        build_ornate_back_banner(f"{tag}_Banner_C", col, mat_flag, mats["walnut"], mat_trim, mats["tassel_red"],
                                 parent=back_mount, loc=(-0.03, 0.02, 0.02), rot=(-0.13, 0.07, 0.0),
                                 banner_w=0.29, banner_h=0.45, pole_len=0.88, side_dir=1)
    else:
        for sx, sname in [(-1, "L"), (1, "R")]:
            build_ornate_back_banner(f"{tag}_Banner_{sname}", col, mat_flag, mats["walnut"], mat_trim, mats["tassel_red"],
                                     parent=back_mount, loc=(sx * 0.048, 0.02, 0.02), rot=(-0.17, sx * 0.23, 0.0),
                                     banner_w=0.28, banner_h=0.44, pole_len=0.95, side_dir=sx)

    return root
