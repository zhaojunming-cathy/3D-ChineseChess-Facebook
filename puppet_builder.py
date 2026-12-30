import os
import math
import bpy
import bmesh
from mathutils import Vector, Euler, Matrix

from stage_builder import ensure_collection, make_pbr_mat, create_mesh_object

TEX_DIR = "/Users/zhaojunming/AntigravityWorkspace/Normal/xiangqi_3d/textures"

def get_shared_materials():
    mats = {
        "oak": make_pbr_mat("Mat_PuppetOak", (0.65, 0.46, 0.26), roughness=0.60),
        "dark_wood": make_pbr_mat("Mat_PuppetDarkWood", (0.28, 0.18, 0.10), roughness=0.58),
        "bamboo": make_pbr_mat("Mat_PuppetBamboo", (0.76, 0.60, 0.32), roughness=0.68),
        "steel": make_pbr_mat("Mat_WeaponSteel", (0.76, 0.79, 0.82), roughness=0.26, metallic=0.92),
        "dark_iron": make_pbr_mat("Mat_DarkIron", (0.22, 0.23, 0.25), roughness=0.38, metallic=0.88),
        "spark": make_pbr_mat("Mat_FuseSpark", (1.0, 0.55, 0.12), roughness=0.2, emission=(1.0, 0.48, 0.08), emission_strength=6.0),
        "beard_black": make_pbr_mat("Mat_OperaBeard", (0.10, 0.09, 0.09), roughness=0.72),
        # Faction armor & trim materials
        "red_armor": make_pbr_mat("Mat_RedLacquer", (0.72, 0.14, 0.12), roughness=0.28, coat=0.65),
        "red_trim": make_pbr_mat("Mat_RedGoldTrim", (0.86, 0.68, 0.22), roughness=0.28, metallic=0.90),
        "black_armor": make_pbr_mat("Mat_BlackLacquer", (0.13, 0.14, 0.16), roughness=0.32, coat=0.55),
        "black_trim": make_pbr_mat("Mat_BlackBronzeTrim", (0.62, 0.46, 0.26), roughness=0.34, metallic=0.86),
    }
    for role in ["general", "guard", "minister", "chariot", "cavalry", "cannoneer", "soldier"]:
        mats[f"face_{role}"] = make_pbr_mat(
            f"Mat_Face_{role}",
            (0.8, 0.7, 0.6),
            roughness=0.45,
            coat=0.25,
            tex_path=os.path.join(TEX_DIR, f"face_{role}.png"),
        )
    flag_map = {
        ("red", "general"): "flag_red_shuai.png",
        ("red", "guard"): "flag_red_shi.png",
        ("red", "minister"): "flag_red_xiang.png",
        ("red", "chariot"): "flag_red_che.png",
        ("red", "cavalry"): "flag_red_ma.png",
        ("red", "cannoneer"): "flag_red_pao.png",
        ("red", "soldier"): "flag_red_bing.png",
        ("black", "general"): "flag_black_jiang.png",
        ("black", "guard"): "flag_black_shi.png",
        ("black", "minister"): "flag_black_xiang.png",
        ("black", "chariot"): "flag_black_che.png",
        ("black", "cavalry"): "flag_black_ma.png",
        ("black", "cannoneer"): "flag_black_pao.png",
        ("black", "soldier"): "flag_black_zu.png",
    }
    for (fac, role), fn in flag_map.items():
        mats[f"flag_{fac}_{role}"] = make_pbr_mat(
            f"Mat_Flag_{fac}_{role}",
            (0.7, 0.2, 0.2),
            roughness=0.72,
            tex_path=os.path.join(TEX_DIR, fn),
        )
    return mats

# --- Geometric primitive helpers ---

def make_empty(name, loc, parent, col):
    obj = bpy.data.objects.new(name, None)
    obj.empty_display_type = 'PLAIN_AXES'
    obj.empty_display_size = 0.12
    col.objects.link(obj)
    obj.parent = parent
    obj.location = loc
    return obj

def make_capsule_limb(name, radius, length, col, mat, parent=None, loc=(0, 0, 0), rot=(0, 0, 0), taper=1.0):
    """Creates a rounded wooden cylinder/capsule extending from Z=0 to Z=length (or centered if needed)."""
    bm = bmesh.new()
    segs = 14
    rings = [
        (0.0, radius * 0.72),
        (length * 0.12, radius),
        (length * 0.88, radius * taper),
        (length, radius * taper * 0.72),
    ]
    ring_verts = []
    for z, r in rings:
        rv = []
        for i in range(segs):
            a = 2.0 * math.pi * i / segs
            rv.append(bm.verts.new((r * math.cos(a), r * math.sin(a), z)))
        ring_verts.append(rv)
    for k in range(len(ring_verts) - 1):
        r0, r1 = ring_verts[k], ring_verts[k + 1]
        for i in range(segs):
            ni = (i + 1) % segs
            bm.faces.new((r0[i], r0[ni], r1[ni], r1[i]))
    bm.faces.new(list(reversed(ring_verts[0])))
    bm.faces.new(ring_verts[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    obj = create_mesh_object(name, bm, col, material=mat, shade_smooth=True)
    if parent:
        obj.parent = parent
    obj.location = loc
    obj.rotation_euler = rot
    return obj

def make_ball_joint(name, radius, col, mat, parent=None, loc=(0, 0, 0), scale=(1, 1, 1)):
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=14, v_segments=10, radius=radius)
    for v in bm.verts:
        v.co.x *= scale[0]
        v.co.y *= scale[1]
        v.co.z *= scale[2]
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    obj = create_mesh_object(name, bm, col, material=mat, shade_smooth=True)
    if parent:
        obj.parent = parent
    obj.location = loc
    return obj

def make_bevel_box(name, size, col, mat, parent=None, loc=(0, 0, 0), rot=(0, 0, 0), bevel=0.015, smooth=False):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co.x *= size[0]
        v.co.y *= size[1]
        v.co.z *= size[2]
    safe_bev = min(bevel, min(size) * 0.28)
    if safe_bev > 0:
        bmesh.ops.bevel(bm, geom=list(bm.edges), offset=safe_bev, segments=2, affect='EDGES')
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    obj = create_mesh_object(name, bm, col, material=mat, shade_smooth=smooth)
    if parent:
        obj.parent = parent
    obj.location = loc
    obj.rotation_euler = rot
    return obj

def make_lathed_barrel(name, rx, ry, height, col, mat, parent=None, loc=(0, 0, 0), bulge=1.10, top_scale=1.04, bot_scale=0.86):
    """Turned wooden barrel/capsule torso & pelvis — ultra-clean smooth geometry with zero bevel artifacts!"""
    bm = bmesh.new()
    segs = 20
    half_h = height * 0.5
    profile = [
        (-half_h, 0.55 * bot_scale),
        (-half_h * 0.82, 0.90 * bot_scale),
        (-half_h * 0.35, bulge * 0.96),
        (0.0, bulge),
        (half_h * 0.45, bulge * top_scale),
        (half_h * 0.85, 0.92 * top_scale),
        (half_h, 0.58 * top_scale),
    ]
    rings = []
    for z, s in profile:
        rv = []
        for i in range(segs):
            a = 2.0 * math.pi * i / segs
            rv.append(bm.verts.new((rx * s * math.cos(a), ry * s * math.sin(a), z)))
        rings.append(rv)
    for k in range(len(rings) - 1):
        r0, r1 = rings[k], rings[k + 1]
        for i in range(segs):
            ni = (i + 1) % segs
            bm.faces.new((r0[i], r0[ni], r1[ni], r1[i]))
    bm.faces.new(list(reversed(rings[0])))
    bm.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    obj = create_mesh_object(name, bm, col, material=mat, shade_smooth=True)
    if parent:
        obj.parent = parent
    obj.location = loc
    return obj

def make_cone_part(name, r1, r2, depth, col, mat, parent=None, loc=(0, 0, 0), rot=(0, 0, 0), segs=16, smooth=True):
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=segs, radius1=r1, radius2=r2, depth=depth)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    obj = create_mesh_object(name, bm, col, material=mat, shade_smooth=smooth)
    if parent:
        obj.parent = parent
    obj.location = loc
    obj.rotation_euler = rot
    return obj

def make_opera_head(name, rx, ry, rz, col, mat_face, parent=None, loc=(0, 0, 0)):
    """
    Carved wooden puppet head facing local -Y, with front hemisphere planar-projected onto
    the Peking Opera painted face mask and back hemisphere mapped to seamless carved oak wood!
    """
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=22, v_segments=16, radius=1.0)
    for v in bm.verts:
        v.co.x *= rx
        v.co.y *= ry
        v.co.z *= rz

    uv_layer = bm.loops.layers.uv.new("UVMap")
    for face in bm.faces:
        # Check face center Y to avoid seam stretching across Y=0 equator
        cy = sum(v.co.y for v in face.verts) / len(face.verts)
        for loop in face.loops:
            vx, vy, vz = loop.vert.co
            if cy < 0.02 * ry:
                u = 0.5 + (vx / rx) * 0.42
                v = 0.5 + (vz / rz) * 0.42
                loop[uv_layer].uv = (max(0.04, min(0.96, u)), max(0.04, min(0.96, v)))
            else:
                loop[uv_layer].uv = (0.05 + 0.03 * (vx / rx), 0.05 + 0.03 * (vz / rz))

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    obj = create_mesh_object(name, bm, col, material=mat_face, shade_smooth=True)
    if parent:
        obj.parent = parent
    obj.location = loc
    return obj

def make_back_banner(name, col, mat_flag, mat_pole, mat_trim, parent, loc, rot, banner_w=0.28, banner_h=0.44, pole_len=0.88, side_dir=1):
    """
    Creates an authentic Peking Opera back banner (靠旗 / 令旗) lying in the X-Z plane
    so the bold Chinese role character faces directly forward (-Y) AND backward (+Y)!
    side_dir: -1 extends banner outward to -X, +1 extends banner outward to +X.
    """
    pole_root = make_empty(name, loc, parent, col)
    pole_root.rotation_euler = rot

    # Vertical wooden pole from Z=0 to Z=pole_len
    make_capsule_limb(f"{name}_Pole", 0.016, pole_len, col, mat_pole, parent=pole_root)
    # Brass spear-tip finial at top
    make_cone_part(f"{name}_Finial", 0.030, 0.003, 0.11, col, mat_trim, parent=pole_root, loc=(0, 0, pole_len + 0.04))

    if side_dir < 0:
        x_left, x_right = -(0.02 + banner_w), -0.02
        cb_loc = (0.01, 0, pole_len - 0.03)
        cb_rot = (0, -math.pi / 2, 0)
    else:
        x_left, x_right = 0.02, 0.02 + banner_w
        cb_loc = (-0.01, 0, pole_len - 0.03)
        cb_rot = (0, math.pi / 2, 0)

    # Horizontal top crossbar extending outward along X
    make_capsule_limb(f"{name}_Crossbar", 0.013, banner_w + 0.05, col, mat_pole, parent=pole_root,
                      loc=cb_loc, rot=cb_rot)

    # Double-sided slightly curved cloth slab in X-Z plane (front faces -Y, back faces +Y)
    bm = bmesh.new()
    nx, nz = 5, 6
    thick = 0.010
    z_top = pole_len - 0.04
    z_bot = z_top - banner_h

    front_grid = []
    back_grid = []
    for iz in range(nz + 1):
        fz_row, bz_row = [], []
        tz = iz / nz  # 0 at bottom (V=0), 1 at top (V=1)
        z = z_bot + tz * banner_h
        flutter = 0.018 * math.sin(tz * math.pi)
        for ix in range(nx + 1):
            tx = ix / nx  # 0 at x_left (U=0), 1 at x_right (U=1)
            x = x_left + tx * (x_right - x_left)
            wave_y = flutter * math.sin(tx * math.pi * 1.1)
            fz_row.append(bm.verts.new((x, -thick * 0.5 + wave_y, z)))
            bz_row.append(bm.verts.new((x, thick * 0.5 + wave_y, z)))
        front_grid.append(fz_row)
        back_grid.append(bz_row)

    uv_layer = bm.loops.layers.uv.new("UVMap")
    for iz in range(nz):
        for ix in range(nx):
            # Front face (facing -Y): viewer at -Y looking +Y sees +X to the RIGHT -> U = ix / nx!
            v00, v10 = front_grid[iz][ix], front_grid[iz][ix + 1]
            v11, v01 = front_grid[iz + 1][ix + 1], front_grid[iz + 1][ix]
            f = bm.faces.new((v00, v10, v11, v01))
            uvs = [(ix / nx, iz / nz), ((ix + 1) / nx, iz / nz), ((ix + 1) / nx, (iz + 1) / nz), (ix / nx, (iz + 1) / nz)]
            for loop, uv in zip(f.loops, uvs):
                loop[uv_layer].uv = uv

            # Back face (facing +Y): viewer at +Y looking -Y sees -X to the RIGHT -> U = 1 - ix / nx!
            b00, b10 = back_grid[iz][ix], back_grid[iz][ix + 1]
            b11, b01 = back_grid[iz + 1][ix + 1], back_grid[iz + 1][ix]
            fb = bm.faces.new((b00, b01, b11, b10))
            uvs_b = [(1.0 - ix / nx, iz / nz), (1.0 - ix / nx, (iz + 1) / nz), (1.0 - (ix + 1) / nx, (iz + 1) / nz), (1.0 - (ix + 1) / nx, iz / nz)]
            for loop, uv in zip(fb.loops, uvs_b):
                loop[uv_layer].uv = uv

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    cloth = create_mesh_object(f"{name}_Cloth", bm, col, material=mat_flag, shade_smooth=True)
    cloth.parent = pole_root
    return pole_root

# --- Weapon & Class Accessory Builders ---

def build_spear(prefix, col, mats, parent, length=0.95, local_pitch=0.98):
    root = make_empty(f"{prefix}_Spear", (0.0, 0.0, 0.0), parent, col)
    root.rotation_euler = (local_pitch, 0.0, 0.0)
    shaft_z0 = -0.26
    make_capsule_limb(f"{prefix}_SpearShaft", 0.018, length, col, mats["oak"], parent=root, loc=(0, 0, shaft_z0))
    make_cone_part(f"{prefix}_SpearCollar", 0.032, 0.024, 0.06, col, mats["red_armor"], parent=root, loc=(0, 0, shaft_z0 + length))
    make_cone_part(f"{prefix}_SpearBlade", 0.034, 0.003, 0.19, col, mats["steel"], parent=root, loc=(0, 0, shaft_z0 + length + 0.11), segs=4, smooth=False)
    return root

def build_sword(prefix, col, mats, mat_trim, parent):
    root = make_empty(f"{prefix}_Sword", (0, -0.02, -0.02), parent, col)
    root.rotation_euler = (1.35, 0, 0)
    make_capsule_limb(f"{prefix}_Hilt", 0.020, 0.13, col, mats["dark_wood"], parent=root, loc=(0, 0, -0.10))
    make_bevel_box(f"{prefix}_Guard", (0.13, 0.04, 0.035), col, mat_trim, parent=root, loc=(0, 0, 0.04), bevel=0.008)
    make_bevel_box(f"{prefix}_Blade", (0.055, 0.014, 0.50), col, mats["steel"], parent=root, loc=(0, 0, 0.30), bevel=0.004)
    make_cone_part(f"{prefix}_Tip", 0.030, 0.002, 0.10, col, mats["steel"], parent=root, loc=(0, 0, 0.60), segs=4, smooth=False)
    return root

def build_saber(prefix, col, mats, mat_trim, parent):
    root = make_empty(f"{prefix}_Saber", (0, -0.02, -0.02), parent, col)
    root.rotation_euler = (1.38, 0, 0)
    make_capsule_limb(f"{prefix}_SaberHilt", 0.017, 0.11, col, mats["dark_wood"], parent=root, loc=(0, 0, -0.09))
    make_cone_part(f"{prefix}_SaberGuard", 0.052, 0.045, 0.022, col, mat_trim, parent=root, loc=(0, 0, 0.03))
    make_bevel_box(f"{prefix}_SaberBlade", (0.046, 0.012, 0.42), col, mats["steel"], parent=root, loc=(0, -0.015, 0.25), rot=(0.08, 0, 0), bevel=0.003)
    return root

def build_chariot_wheel_shield(prefix, col, mats, mat_armor, mat_trim, parent, side_sign):
    """Spoked wooden chariot war-wheel shield mounted on forearm!"""
    hub = make_empty(f"{prefix}_WheelShield", (side_sign * 0.07, 0, 0.05), parent, col)
    hub.rotation_euler = (0, math.pi / 2, 0)
    # Outer wooden & iron rim
    bm = bmesh.new()
    segs = 20
    r_out, r_in, w = 0.25, 0.19, 0.055
    vo_t, vo_b, vi_t, vi_b = [], [], [], []
    for i in range(segs):
        a = 2.0 * math.pi * i / segs
        ca, sa = math.cos(a), math.sin(a)
        vo_t.append(bm.verts.new((r_out * ca, r_out * sa, w * 0.5)))
        vo_b.append(bm.verts.new((r_out * ca, r_out * sa, -w * 0.5)))
        vi_t.append(bm.verts.new((r_in * ca, r_in * sa, w * 0.5)))
        vi_b.append(bm.verts.new((r_in * ca, r_in * sa, -w * 0.5)))
    for i in range(segs):
        ni = (i + 1) % segs
        bm.faces.new((vo_b[i], vo_b[ni], vo_t[ni], vo_t[i]))
        bm.faces.new((vi_t[i], vi_t[ni], vi_b[ni], vi_b[i]))
        bm.faces.new((vi_t[i], vo_t[i], vo_t[ni], vi_t[ni]))
        bm.faces.new((vo_b[i], vi_b[i], vi_b[ni], vo_b[ni]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    create_mesh_object(f"{prefix}_WheelRim", bm, col, material=mats["dark_wood"], shade_smooth=True).parent = hub

    # 6 wooden spokes
    for k in range(3):
        spoke = make_bevel_box(f"{prefix}_Spoke_{k}", (0.42, 0.036, 0.036), col, mats["oak"], parent=hub, rot=(0, 0, k * math.pi / 3), bevel=0.006)
    # Brass central hub spike
    make_cone_part(f"{prefix}_HubSpike", 0.075, 0.010, 0.11, col, mat_trim, parent=hub, loc=(0, 0, 0.055 * side_sign),
                   rot=(0 if side_sign > 0 else math.pi, 0, 0))
    return hub

def make_helmet_dome(name, hr, col, mat_helm, mat_trim, parent, brow_z_ratio=0.30):
    """
    Open-face Chinese warrior helmet dome starting above the Peking Opera eyebrows (z >= brow_z_ratio * hr),
    with a metallic brow band and side cheek/ear guards so the painted opera face is 100% visible!
    """
    bm = bmesh.new()
    segs = 20
    rings_n = 7
    rx, ry, rz = hr * 1.03, hr * 1.03, hr * 1.14
    phi_min = math.asin(max(-0.9, min(0.9, brow_z_ratio)))
    phi_max = math.pi * 0.5
    ring_verts = []
    for ir in range(rings_n):
        phi = phi_min + (ir / (rings_n - 1)) * (phi_max - phi_min)
        cp = math.cos(phi)
        z = rz * math.sin(phi)
        rv = []
        for i in range(segs):
            a = 2.0 * math.pi * i / segs
            rv.append(bm.verts.new((rx * cp * math.cos(a), ry * cp * math.sin(a), z)))
        ring_verts.append(rv)
    for k in range(rings_n - 1):
        r0, r1 = ring_verts[k], ring_verts[k + 1]
        for i in range(segs):
            ni = (i + 1) % segs
            bm.faces.new((r0[i], r0[ni], r1[ni], r1[i]))
    bm.faces.new(ring_verts[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    dome = create_mesh_object(name, bm, col, material=mat_helm, shade_smooth=True)
    dome.parent = parent

    # Metallic brow band rim around bottom of helmet dome
    rim_r = hr * 1.05 * math.cos(phi_min)
    rim_z = rz * math.sin(phi_min)
    make_lathed_barrel(f"{name}_BrowBand", rim_r, rim_r, 0.036, col, mat_trim, parent=dome, loc=(0, 0, rim_z), bulge=1.02)

    # Side & back neck-guard plates (顿项/护耳) leaving front face (-Y) wide open
    for sx in (-1, 1):
        make_bevel_box(f"{name}_EarGuard_{sx}", (0.035, hr * 0.85, hr * 0.82), col, mat_helm,
                       parent=dome, loc=(sx * hr * 0.96, 0.04, -0.02), rot=(0, -sx * 0.16, 0), bevel=0.008)
    make_bevel_box(f"{name}_NeckGuard", (hr * 1.45, 0.035, hr * 0.75), col, mat_helm,
                   parent=dome, loc=(0, hr * 0.92, -0.02), rot=(-0.18, 0, 0), bevel=0.008)
    return dome

def build_hand_cannon(prefix, col, mats, mat_trim, parent):
    """Chunky bronze-and-wood portable bombard hand-cannon with glowing fuse on TOP!"""
    root = make_empty(f"{prefix}_Cannon", (0, -0.22, 0.02), parent, col)
    # Forward (-Y) tilting slightly upward! Local +Y becomes UP in world space after +0.43*pi X-rotation!
    root.rotation_euler = (math.pi * 0.43, 0, 0)
    make_cone_part(f"{prefix}_BarrelRear", 0.118, 0.105, 0.24, col, mats["dark_iron"], parent=root, loc=(0, 0, 0.0))
    make_cone_part(f"{prefix}_BarrelFront", 0.105, 0.132, 0.26, col, mats["dark_iron"], parent=root, loc=(0, 0, 0.23))
    make_cone_part(f"{prefix}_MuzzleBore", 0.088, 0.080, 0.04, col, mats["beard_black"], parent=root, loc=(0, 0, 0.35))
    for idx, rz in enumerate([-0.08, 0.10, 0.31]):
        make_cone_part(f"{prefix}_Ring_{idx}", 0.136, 0.136, 0.036, col, mat_trim, parent=root, loc=(0, 0, rz))
    # Glowing fuse on TOP (+Y in local cannon space = +Z upward in world!)
    make_capsule_limb(f"{prefix}_FuseCord", 0.012, 0.09, col, mats["bamboo"], parent=root, loc=(0, 0.11, -0.04), rot=(-math.pi * 0.55, 0, 0))
    make_ball_joint(f"{prefix}_FuseSpark", 0.030, col, mats["spark"], parent=root, loc=(0, 0.20, -0.03))
    return root

def build_mechanical_horse(prefix, col, mats, mat_armor, mat_trim, parent_root):
    """
    Articulated wooden mechanical warhorse (机关木马) facing -Y, standing with hooves at Z=0.0!
    """
    from stage_builder import build_gear_bmesh
    horse = make_empty(f"{prefix}_MechHorse", (0, 0, 0), parent_root, col)

    # Horse barrel torso centered at Z=0.50
    body = make_bevel_box(f"{prefix}_HorseBody", (0.30, 0.64, 0.27), col, mats["oak"], parent=horse, loc=(0, 0.0, 0.50), bevel=0.06, smooth=True)
    # Saddle blanket in faction lacquer
    make_bevel_box(f"{prefix}_Saddle", (0.33, 0.30, 0.10), col, mat_armor, parent=body, loc=(0, 0.02, 0.12), bevel=0.025)
    # Brass gears on hind hips!
    for sx, sname in [(-1, "L"), (1, "R")]:
        gbm = build_gear_bmesh(teeth=10, r_inner=0.05, r_root=0.085, r_tip=0.11, thickness=0.03)
        gobj = create_mesh_object(f"{prefix}_HorseGear_{sname}", gbm, col, material=mat_trim)
        gobj.parent = body
        gobj.location = (sx * 0.165, 0.20, 0.02)
        gobj.rotation_euler = (0, math.pi / 2, 0)

    # Articulated wooden neck & horse head (facing -Y)
    neck = make_bevel_box(f"{prefix}_HorseNeck", (0.17, 0.19, 0.34), col, mats["oak"], parent=body,
                          loc=(0, -0.27, 0.20), rot=(0.42, 0, 0), bevel=0.04, smooth=True)
    make_bevel_box(f"{prefix}_HorseMane", (0.05, 0.08, 0.32), col, mats["dark_wood"], parent=neck, loc=(0, 0.09, 0.02), bevel=0.015)
    hhead = make_bevel_box(f"{prefix}_HorseHead", (0.16, 0.30, 0.16), col, mats["oak"], parent=neck,
                           loc=(0, -0.10, 0.17), rot=(-0.25, 0, 0), bevel=0.035, smooth=True)
    # Armored forehead plate & ears & eyes
    make_bevel_box(f"{prefix}_HorseChamfron", (0.12, 0.22, 0.04), col, mat_trim, parent=hhead, loc=(0, -0.02, 0.08), bevel=0.01)
    for sx in (-1, 1):
        make_cone_part(f"{prefix}_HorseEar_{sx}", 0.028, 0.005, 0.09, col, mats["oak"], parent=hhead, loc=(sx * 0.055, 0.08, 0.11))
        make_ball_joint(f"{prefix}_HorseEye_{sx}", 0.022, col, mats["beard_black"], parent=hhead, loc=(sx * 0.08, -0.04, 0.03))

    # Wooden tail
    make_capsule_limb(f"{prefix}_HorseTail", 0.042, 0.28, col, mats["dark_wood"], parent=body,
                      loc=(0, 0.32, 0.06), rot=(-2.45, 0, 0), taper=0.5)

    # 4 Ball-jointed Wooden Legs reaching down to Z=0.0!
    leg_coords = [
        ("FL", -0.13, -0.22, 0.08),
        ("FR",  0.13, -0.22, -0.06),
        ("BL", -0.13,  0.22, -0.06),
        ("BR",  0.13,  0.22, 0.08),
    ]
    for tag, lx, ly, swing in leg_coords:
        hip = make_ball_joint(f"{prefix}_HorseHip_{tag}", 0.058, col, mats["dark_wood"], parent=horse, loc=(lx, ly, 0.44))
        hip.rotation_euler = (swing, 0, 0)
        make_capsule_limb(f"{prefix}_HorseUpperLeg_{tag}", 0.046, 0.21, col, mats["oak"], parent=hip, loc=(0, 0, -0.21))
        knee = make_ball_joint(f"{prefix}_HorseKnee_{tag}", 0.044, col, mats["dark_wood"], parent=hip, loc=(0, 0, -0.22))
        knee.rotation_euler = (-swing * 0.7, 0, 0)
        make_capsule_limb(f"{prefix}_HorseLowerLeg_{tag}", 0.036, 0.18, col, mats["oak"], parent=knee, loc=(0, 0, -0.18))
        make_cone_part(f"{prefix}_HorseHoof_{tag}", 0.052, 0.042, 0.06, col, mats["dark_wood"], parent=knee, loc=(0, 0, -0.19))

    return horse


def build_puppet(role, faction, col, mats, location=(0, 0, 0), facing_north=True):
    """
    Builds one complete articulated wooden puppet of `role` in ('soldier','cannoneer','chariot','cavalry','minister','guard','general')
    and `faction` in ('red','black'), standing directly on its feet (or horse hooves) at `location` with Z=0.0 sole alignment!
    """
    tag = f"Puppet_{faction.capitalize()}_{role.capitalize()}"
    # Ensure unique object prefix if multiple pawns/rooks/etc. are spawned
    idx = 1
    base_tag = tag
    while tag in bpy.data.objects:
        idx += 1
        tag = f"{base_tag}_{idx}"

    root = make_empty(tag, location, None, col)
    root.rotation_euler = (0, 0, math.pi if facing_north else 0.0)

    mat_armor = mats["red_armor"] if faction == "red" else mats["black_armor"]
    mat_trim = mats["red_trim"] if faction == "red" else mats["black_trim"]
    mat_face = mats[f"face_{role}"]
    mat_flag = mats[f"flag_{faction}_{role}"]

    # Role-specific body proportions (gives instant silhouette recognition!)
    PROPS = {
        "soldier":   {"scale_w": 0.85, "hip_z": 0.34, "torso_h": 0.28, "head_r": 0.145, "double_flag": False},
        "cannoneer": {"scale_w": 1.06, "hip_z": 0.36, "torso_h": 0.31, "head_r": 0.150, "double_flag": True},
        "guard":     {"scale_w": 0.84, "hip_z": 0.42, "torso_h": 0.33, "head_r": 0.135, "double_flag": True},
        "minister":  {"scale_w": 1.18, "hip_z": 0.40, "torso_h": 0.36, "head_r": 0.152, "double_flag": True},
        "chariot":   {"scale_w": 1.22, "hip_z": 0.40, "torso_h": 0.37, "head_r": 0.150, "double_flag": True},
        "general":   {"scale_w": 1.08, "hip_z": 0.43, "torso_h": 0.38, "head_r": 0.152, "double_flag": True},
        "cavalry":   {"scale_w": 0.96, "hip_z": 0.65, "torso_h": 0.33, "head_r": 0.142, "double_flag": True},
    }[role]

    sw = PROPS["scale_w"]
    hip_z = PROPS["hip_z"]
    torso_h = PROPS["torso_h"]
    hr = PROPS["head_r"]

    # If Cavalry, build the mechanical wooden horse underneath first!
    if role == "cavalry":
        build_mechanical_horse(tag, col, mats, mat_armor, mat_trim, root)

    # 1. Turned Wooden Pelvis & Brass/Gold Waist Belt
    pelvis = make_lathed_barrel(f"{tag}_Pelvis", 0.125 * sw, 0.105 * sw, 0.13, col, mat_armor, parent=root, loc=(0, 0, hip_z), bulge=1.06)
    make_lathed_barrel(f"{tag}_BeltRing", 0.134 * sw, 0.114 * sw, 0.045, col, mat_trim, parent=pelvis, loc=(0, 0, 0.02), bulge=1.02)
    make_bevel_box(f"{tag}_BeltBuckle", (0.075, 0.04, 0.06), col, mat_trim, parent=pelvis, loc=(0, -0.115 * sw, 0.02), bevel=0.010)

    # 2. Articulated Wooden Legs & Boots (sole resting cleanly at Z=0.0!)
    if role == "cavalry":
        # Straddling rider legs bent around horse barrel
        for sx, sname in [(-1, "L"), (1, "R")]:
            hip_j = make_ball_joint(f"{tag}_Hip_{sname}", 0.052, col, mats["oak"], parent=pelvis, loc=(sx * 0.14, 0, -0.03))
            hip_j.rotation_euler = (0.35, -sx * 0.48, 0)
            make_capsule_limb(f"{tag}_Thigh_{sname}", 0.048, 0.18, col, mat_armor, parent=hip_j, loc=(0, 0, -0.18))
            knee_j = make_ball_joint(f"{tag}_Knee_{sname}", 0.044, col, mats["oak"], parent=hip_j, loc=(0, 0, -0.19))
            knee_j.rotation_euler = (-0.55, sx * 0.35, 0)
            make_capsule_limb(f"{tag}_Shin_{sname}", 0.042, 0.16, col, mats["oak"], parent=knee_j, loc=(0, 0, -0.16))
            make_bevel_box(f"{tag}_Boot_{sname}", (0.08, 0.13, 0.06), col, mats["dark_wood"], parent=knee_j, loc=(0, -0.02, -0.17), bevel=0.015)
    else:
        leg_len = hip_z - 0.05
        thigh_l = leg_len * 0.50
        shin_l = leg_len * 0.50
        for sx, sname in [(-1, "L"), (1, "R")]:
            hip_j = make_ball_joint(f"{tag}_Hip_{sname}", 0.052 * sw, col, mats["oak"], parent=pelvis, loc=(sx * 0.085 * sw, 0, -0.04))
            make_capsule_limb(f"{tag}_Thigh_{sname}", 0.050 * sw, thigh_l, col, mat_armor if role != "soldier" else mats["oak"],
                              parent=hip_j, loc=(0, 0, -thigh_l))
            knee_j = make_ball_joint(f"{tag}_Knee_{sname}", 0.045 * sw, col, mats["oak"], parent=hip_j, loc=(0, 0, -thigh_l - 0.005))
            make_capsule_limb(f"{tag}_Shin_{sname}", 0.043 * sw, shin_l, col, mats["oak"], parent=knee_j, loc=(0, 0, -shin_l))
            # Wooden puppet boot flat on ground Z=0.0
            make_bevel_box(f"{tag}_Boot_{sname}", (0.095 * sw, 0.155, 0.062), col,
                           mat_armor if role in ("general", "chariot", "minister") else mats["dark_wood"],
                           parent=knee_j, loc=(0, -0.022, -shin_l + 0.018), bevel=0.018)

    # 3. Turned Wooden Capsule Torso & Role Armor
    waist_j = make_ball_joint(f"{tag}_WaistJoint", 0.080 * sw, col, mats["oak"], parent=pelvis, loc=(0, 0, 0.065))
    torso = make_lathed_barrel(f"{tag}_Torso", 0.145 * sw, 0.118 * sw, torso_h, col, mat_armor,
                               parent=waist_j, loc=(0, 0, torso_h * 0.5 + 0.02), bulge=1.08, top_scale=1.06, bot_scale=0.88)
    make_lathed_barrel(f"{tag}_CollarTrim", 0.088 * sw, 0.082 * sw, 0.036, col, mat_trim,
                       parent=torso, loc=(0, 0, torso_h * 0.48), bulge=1.02)

    # Chest emblem / studs
    if role in ("general", "minister"):
        make_ball_joint(f"{tag}_ChestMirror", 0.058, col, mat_trim, parent=torso, loc=(0, -0.10 * sw, 0.03), scale=(1.1, 0.35, 1.1))
        # Armored tassets (护胯甲裙)
        for sx in (-1, 1):
            make_bevel_box(f"{tag}_Tasset_{sx}", (0.11 * sw, 0.18 * sw, 0.15), col, mat_armor, parent=pelvis,
                           loc=(sx * 0.11 * sw, 0, -0.09), rot=(0, -sx * 0.18, 0), bevel=0.015)
    elif role == "chariot":
        # Riveted brass studs across heavy juggernaut barrel chest
        for bx in (-0.07, 0.07):
            for bz in (-0.06, 0.06):
                make_ball_joint(f"{tag}_Stud_{bx}_{bz}", 0.024, col, mat_trim, parent=torso, loc=(bx * sw, -0.105 * sw, bz))

    # 4. Head + Painted Peking Opera Mask + Role Headgear!
    neck_j = make_ball_joint(f"{tag}_NeckJoint", 0.048, col, mats["oak"], parent=torso, loc=(0, 0, torso_h * 0.5 + 0.03))
    head = make_opera_head(f"{tag}_Head", hr * 0.94, hr * 0.92, hr * 1.08, col, mat_face, parent=neck_j, loc=(0, 0, hr * 0.98))

    if role == "soldier":
        # Classic tilted conical bamboo/wooden Douli hat (斗笠)!
        hat = make_cone_part(f"{tag}_DouliHat", 0.25, 0.02, 0.12, col, mats["bamboo"], parent=head, loc=(0, 0.01, hr * 0.78), rot=(-0.10, 0.08, 0))
        make_ball_joint(f"{tag}_HatTopKnot", 0.028, col, mats["dark_wood"], parent=hat, loc=(0, 0, 0.065))
    elif role == "cannoneer":
        # Open-face iron bombardier skullcap + twin brass goggles resting on helmet brow!
        make_helmet_dome(f"{tag}_Cap", hr, col, mats["dark_iron"], mat_trim, parent=head, brow_z_ratio=0.34)
        for sx in (-1, 1):
            make_cone_part(f"{tag}_GoggleRim_{sx}", 0.046, 0.046, 0.038, col, mat_trim, parent=head,
                           loc=(sx * 0.056, -hr * 0.96, hr * 0.52), rot=(math.pi / 2, 0, 0))
    elif role == "guard":
        # Sleek opera warrior coronet + high ponytail plume!
        make_helmet_dome(f"{tag}_Coronet", hr, col, mat_trim, mat_armor, parent=head, brow_z_ratio=0.45)
        make_capsule_limb(f"{tag}_Plume", 0.042, 0.24, col, mat_armor, parent=head, loc=(0, 0.06, hr * 1.05), rot=(-0.85, 0, 0), taper=0.45)
    elif role == "minister":
        # Open-face heavy domed helmet with gold crest ridge
        make_helmet_dome(f"{tag}_Helm", hr, col, mat_armor, mat_trim, parent=head, brow_z_ratio=0.34)
        make_bevel_box(f"{tag}_HelmRidge", (0.038, hr * 1.45, 0.08), col, mat_trim, parent=head, loc=(0, 0.05, hr * 1.02), bevel=0.010)
    elif role == "chariot":
        # Open-face spiked war helm revealing fierce opera flame-brows!
        make_helmet_dome(f"{tag}_WarHelm", hr, col, mat_armor, mat_trim, parent=head, brow_z_ratio=0.35)
        make_cone_part(f"{tag}_HelmSpike", 0.040, 0.004, 0.13, col, mat_trim, parent=head, loc=(0, 0.0, hr * 1.24))
    elif role == "cavalry":
        # Open-face winged lancer helmet + flowing tassel plume
        make_helmet_dome(f"{tag}_CavHelm", hr, col, mat_armor, mat_trim, parent=head, brow_z_ratio=0.34)
        make_capsule_limb(f"{tag}_CavPlume", 0.036, 0.20, col, mat_armor, parent=head, loc=(0, 0.06, hr * 1.12), rot=(-0.75, 0, 0), taper=0.4)
    elif role == "general":
        # Grand Commander Phoenix/Dragon Crown + Long Carved Opera Beard (长髯)!
        make_helmet_dome(f"{tag}_CrownHelm", hr, col, mat_trim, mat_armor, parent=head, brow_z_ratio=0.38)
        make_cone_part(f"{tag}_CrownTop", 0.072, 0.048, 0.13, col, mat_armor, parent=head, loc=(0, 0.02, hr * 1.24))
        for sx in (-1, 1):
            make_bevel_box(f"{tag}_CrownWing_{sx}", (0.10, 0.03, 0.12), col, mat_trim, parent=head,
                           loc=(sx * hr * 1.08, 0.02, hr * 0.88), rot=(0, sx * 0.42, 0), bevel=0.008)
        make_cone_part(f"{tag}_OperaBeard", 0.065, 0.015, 0.26, col, mats["beard_black"], parent=head,
                       loc=(0, -hr * 0.78, -hr * 0.96), rot=(math.pi + 0.14, 0, 0))

    # 5. Shoulders, Articulated Arms & Class Weapons!
    sh_x = 0.158 * sw
    sh_z = torso_h * 0.34
    for sx, sname in [(-1, "L"), (1, "R")]:
        sh_j = make_ball_joint(f"{tag}_Shoulder_{sname}", 0.054 * sw, col, mats["oak"], parent=torso, loc=(sx * sh_x, 0, sh_z))

        # Pauldrons (肩甲)
        if role in ("general", "chariot"):
            pauld = make_bevel_box(f"{tag}_Pauldron_{sname}", (0.14 * sw, 0.19 * sw, 0.07), col, mat_armor,
                                   parent=sh_j, loc=(sx * 0.03, 0, 0.04), rot=(0, sx * 0.32, 0), bevel=0.018)
            make_bevel_box(f"{tag}_PauldronTrim_{sname}", (0.15 * sw, 0.20 * sw, 0.025), col, mat_trim,
                           parent=pauld, loc=(0, 0, -0.025), bevel=0.006)
            if role == "chariot":
                make_cone_part(f"{tag}_ShoulderSpike_{sname}", 0.024, 0.003, 0.07, col, mat_trim, parent=pauld, loc=(0, 0, 0.055))
        elif role == "minister":
            # Signature carved Elephant-Head shoulder pauldrons (木雕象首吞肩)!
            eph = make_ball_joint(f"{tag}_ElephantPauldron_{sname}", 0.082, col, mat_trim, parent=sh_j, loc=(sx * 0.03, 0, 0.03), scale=(1.1, 1.1, 0.9))
            make_capsule_limb(f"{tag}_ElephantTrunk_{sname}", 0.022, 0.11, col, mat_trim, parent=eph,
                              loc=(sx * 0.05, -0.04, -0.06), rot=(0.3, sx * 0.3, 0), taper=0.6)

        # Arm posing per role (negative X rotation swings downward -Z arm FORWARD toward -Y!)
        if role == "cannoneer":
            sh_j.rotation_euler = (-0.58, sx * 0.18, -sx * 0.22)
        elif role == "soldier" and sname == "R":
            sh_j.rotation_euler = (-0.46, -0.08, 0)
        elif role == "cavalry" and sname == "R":
            sh_j.rotation_euler = (-0.50, -0.10, 0)
        elif role == "guard":
            sh_j.rotation_euler = (-0.38, -sx * 0.16, 0)
        elif role == "minister" and sname == "R":
            sh_j.rotation_euler = (-0.42, -0.12, 0)
        elif role == "minister" and sname == "L":
            sh_j.rotation_euler = (-0.32, 0.14, 0)
        elif role == "general" and sname == "R":
            sh_j.rotation_euler = (-0.38, -0.14, 0)
        else:
            sh_j.rotation_euler = (-0.12, -sx * 0.12, 0)

        make_capsule_limb(f"{tag}_UpperArm_{sname}", 0.042 * sw, 0.15, col, mat_armor if role != "soldier" else mats["oak"],
                          parent=sh_j, loc=(0, 0, -0.15))
        elb_j = make_ball_joint(f"{tag}_Elbow_{sname}", 0.038 * sw, col, mats["oak"], parent=sh_j, loc=(0, 0, -0.155))
        elb_j.rotation_euler = (-0.52 if role == "cannoneer" else -0.38, 0, sx * 0.28 if role == "cannoneer" else 0)
        make_capsule_limb(f"{tag}_ForeArm_{sname}", 0.038 * sw, 0.14, col, mats["oak"], parent=elb_j, loc=(0, 0, -0.14))
        hand = make_ball_joint(f"{tag}_Hand_{sname}", 0.040 * sw, col, mats["oak"], parent=elb_j, loc=(0, 0, -0.15))

        # Attach role-specific weapons pointing proudly forward (-Y) & upward (+Z)!
        if role == "soldier" and sname == "R":
            build_spear(tag, col, mats, hand, length=0.92, local_pitch=1.02)
        elif role == "cavalry" and sname == "R":
            build_spear(tag, col, mats, hand, length=1.24, local_pitch=1.28)
        elif role == "general" and sname == "R":
            build_sword(tag, col, mats, mat_trim, hand)
        elif role == "guard":
            build_saber(f"{tag}_{sname}", col, mats, mat_trim, hand)
        elif role == "chariot":
            build_chariot_wheel_shield(f"{tag}_{sname}", col, mats, mat_armor, mat_trim, elb_j, sx)
        elif role == "minister":
            if sname == "R":
                # Golden Melon Battle-Mace (金瓜重锤)!
                mace = make_empty(f"{tag}_Mace", (0, -0.02, -0.02), hand, col)
                mace.rotation_euler = (1.32, 0, 0)
                make_capsule_limb(f"{tag}_MaceShaft", 0.020, 0.44, col, mats["dark_wood"], parent=mace, loc=(0, 0, -0.10))
                make_ball_joint(f"{tag}_MaceHead", 0.095, col, mat_trim, parent=mace, loc=(0, 0, 0.40), scale=(1.0, 1.0, 1.22))
            else:
                # Round carved wooden & brass shield
                shd = make_cone_part(f"{tag}_Shield", 0.21, 0.19, 0.04, col, mat_armor, parent=elb_j,
                                     loc=(-0.07, -0.03, -0.07), rot=(0, -math.pi / 2, 0))
                make_ball_joint(f"{tag}_ShieldBoss", 0.065, col, mat_trim, parent=shd, loc=(0, 0, 0.025), scale=(1, 1, 0.5))

    if role == "cannoneer":
        build_hand_cannon(tag, col, mats, mat_trim, torso)

    # 6. Back Banners (单支令旗 for 兵/卒 vs 双背靠旗 for the 6 Officer Classes!)
    back_mount = make_bevel_box(f"{tag}_FlagSocket", (0.12, 0.07, 0.10), col, mats["dark_wood"],
                                parent=torso, loc=(0, 0.11 * sw, torso_h * 0.15), bevel=0.015)
    if not PROPS["double_flag"]:
        # Single iconic back banner for Pawns (兵 / 卒)!
        make_back_banner(f"{tag}_Banner_C", col, mat_flag, mats["dark_wood"], mat_trim,
                         parent=back_mount, loc=(-0.03, 0.02, 0.02), rot=(-0.14, 0.08, 0.0),
                         banner_w=0.28, banner_h=0.44, pole_len=0.86, side_dir=1)
    else:
        # Majestic V-angled twin opera battle flags (双靠旗) for Officers!
        for sx, sname in [(-1, "L"), (1, "R")]:
            make_back_banner(f"{tag}_Banner_{sname}", col, mat_flag, mats["dark_wood"], mat_trim,
                             parent=back_mount, loc=(sx * 0.045, 0.02, 0.02),
                             rot=(-0.18, sx * 0.22, 0.0),
                             banner_w=0.27, banner_h=0.43, pole_len=0.92, side_dir=sx)

    return root
