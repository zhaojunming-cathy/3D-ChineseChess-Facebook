import os
import math
import bpy
import bmesh
from mathutils import Vector, Euler, Matrix

TEX_HD_DIR = "/Users/zhaojunming/AntigravityWorkspace/Normal/xiangqi_3d/textures_hd"

def srgb_to_lin(rgb):
    def conv(c):
        return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
    return tuple(conv(c) for c in rgb)

def ensure_collection(name, parent=None):
    if name in bpy.data.collections:
        return bpy.data.collections[name]
    col = bpy.data.collections.new(name)
    if parent is None:
        bpy.context.scene.collection.children.link(col)
    else:
        parent.children.link(col)
    return col

def load_packed_image(tex_path, non_color=False):
    img_name = "HD_" + os.path.basename(tex_path)
    img = bpy.data.images.get(img_name)
    if img is None:
        img = bpy.data.images.load(tex_path)
        img.name = img_name
    else:
        img.filepath = tex_path
        img.reload()
    if non_color:
        img.colorspace_settings.name = 'Non-Color'
    img.pack()
    return img

def make_hd_mat(name, base_srgb, roughness=0.45, metallic=0.0, coat=0.0,
                albedo_file=None, bump_file=None, bump_strength=0.20, bump_scale=4.0,
                emission_srgb=None, emission_strength=0.0):
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links
    nodes.clear()

    out = nodes.new("ShaderNodeOutputMaterial")
    out.location = (520, 0)
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (180, 0)
    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    lin = srgb_to_lin(base_srgb)
    bsdf.inputs["Base Color"].default_value = (*lin, 1.0)
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = coat
    elif "Clearcoat" in bsdf.inputs:
        bsdf.inputs["Clearcoat"].default_value = coat

    if emission_srgb and emission_strength > 0:
        elin = srgb_to_lin(emission_srgb)
        if "Emission Color" in bsdf.inputs:
            bsdf.inputs["Emission Color"].default_value = (*elin, 1.0)
            bsdf.inputs["Emission Strength"].default_value = emission_strength

    if albedo_file:
        ap = os.path.join(TEX_HD_DIR, albedo_file)
        if os.path.exists(ap):
            tn = nodes.new("ShaderNodeTexImage")
            tn.location = (-260, 140)
            tn.image = load_packed_image(ap, non_color=False)
            links.new(tn.outputs["Color"], bsdf.inputs["Base Color"])

    if bump_file:
        normal_file = bump_file.replace("_bump.png", "_normal.png")
        np_path = os.path.join(TEX_HD_DIR, normal_file)
        bp = os.path.join(TEX_HD_DIR, bump_file)
        if os.path.exists(np_path):
            nn_tex = nodes.new("ShaderNodeTexImage")
            nn_tex.location = (-340, -180)
            nn_tex.image = load_packed_image(np_path, non_color=True)
            nmap = nodes.new("ShaderNodeNormalMap")
            nmap.location = (-60, -180)
            nmap.inputs["Strength"].default_value = min(1.5, bump_strength * 2.8)
            links.new(nn_tex.outputs["Color"], nmap.inputs["Color"])
            links.new(nmap.outputs["Normal"], bsdf.inputs["Normal"])
        elif os.path.exists(bp):
            bn_tex = nodes.new("ShaderNodeTexImage")
            bn_tex.location = (-300, -180)
            bn_tex.image = load_packed_image(bp, non_color=True)
            bump = nodes.new("ShaderNodeBump")
            bump.location = (-40, -180)
            bump.inputs["Strength"].default_value = bump_strength
            bump.inputs["Distance"].default_value = 0.015
            links.new(bn_tex.outputs["Color"], bump.inputs["Height"])
            links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    return mat

def get_kitbash_materials():
    mats = {
        "oak": make_hd_mat("HD_CarvedOak", (0.66, 0.46, 0.26), roughness=0.52, coat=0.18,
                           bump_file="wood_grain_bump.png", bump_strength=0.18, bump_scale=2.5),
        "walnut": make_hd_mat("HD_DarkWalnut", (0.25, 0.15, 0.09), roughness=0.48, coat=0.25,
                              bump_file="wood_grain_bump.png", bump_strength=0.20, bump_scale=2.0),
        "bamboo": make_hd_mat("HD_WovenBamboo", (0.76, 0.59, 0.31), roughness=0.62,
                              bump_file="armor_scales_bump.png", bump_strength=0.16, bump_scale=6.0),
        "ivory": make_hd_mat("HD_CarvedIvory", (0.95, 0.91, 0.82), roughness=0.30, coat=0.40),
        "steel": make_hd_mat("HD_ForgedSteel", (0.80, 0.83, 0.86), roughness=0.20, metallic=0.95),
        "dark_iron": make_hd_mat("HD_CastIron", (0.18, 0.19, 0.21), roughness=0.34, metallic=0.90,
                                 bump_file="wood_grain_bump.png", bump_strength=0.08, bump_scale=5.0),
        "beard": make_hd_mat("HD_OperaBeard", (0.09, 0.08, 0.08), roughness=0.58,
                             bump_file="wood_grain_bump.png", bump_strength=0.22, bump_scale=8.0),
        "glass_cyan": make_hd_mat("HD_GoggleLens", (0.20, 0.68, 0.82), roughness=0.08, metallic=0.25, coat=1.0,
                                  emission_srgb=(0.12, 0.45, 0.55), emission_strength=0.4),
        "spark": make_hd_mat("HD_FuseSpark", (1.0, 0.58, 0.14), roughness=0.15,
                             emission_srgb=(1.0, 0.48, 0.08), emission_strength=8.0),
        "tassel_red": make_hd_mat("HD_CrimsonTassel", (0.82, 0.12, 0.10), roughness=0.65),
        # Red Faction (朱红大漆 + 山文金甲)
        "red_lacquer": make_hd_mat("HD_RedLacquer", (0.72, 0.11, 0.09), roughness=0.22, coat=0.80,
                                   bump_file="wood_grain_bump.png", bump_strength=0.05, bump_scale=3.0),
        "red_scales": make_hd_mat("HD_RedScaleArmor", (0.68, 0.10, 0.08), roughness=0.26, metallic=0.15, coat=0.65,
                                  bump_file="armor_scales_bump.png", bump_strength=0.32, bump_scale=5.5),
        "red_trim": make_hd_mat("HD_ImperialGold", (0.90, 0.71, 0.24), roughness=0.23, metallic=0.94),
        # Black Faction (玄乌大漆 + 青铜山文甲)
        "black_lacquer": make_hd_mat("HD_BlackLacquer", (0.12, 0.13, 0.15), roughness=0.25, coat=0.75,
                                     bump_file="wood_grain_bump.png", bump_strength=0.06, bump_scale=3.0),
        "black_scales": make_hd_mat("HD_BlackScaleArmor", (0.14, 0.15, 0.18), roughness=0.28, metallic=0.22, coat=0.60,
                                    bump_file="armor_scales_bump.png", bump_strength=0.32, bump_scale=5.5),
        "black_trim": make_hd_mat("HD_AntiqueBronze", (0.68, 0.50, 0.26), roughness=0.27, metallic=0.92),
    }

    for role in ["general", "guard", "minister", "chariot", "cavalry", "cannoneer", "soldier"]:
        mats[f"face_{role}"] = make_hd_mat(
            f"HD_Face_{role}", (0.8, 0.7, 0.6), roughness=0.32, coat=0.45,
            albedo_file=f"face_{role}.png", bump_file="wood_grain_bump.png", bump_strength=0.05, bump_scale=3.0
        )

    flag_map = {
        ("red", "general"): "flag_red_shuai.png", ("red", "guard"): "flag_red_shi.png",
        ("red", "minister"): "flag_red_xiang.png", ("red", "chariot"): "flag_red_che.png",
        ("red", "cavalry"): "flag_red_ma.png", ("red", "cannoneer"): "flag_red_pao.png",
        ("red", "soldier"): "flag_red_bing.png",
        ("black", "general"): "flag_black_jiang.png", ("black", "guard"): "flag_black_shi.png",
        ("black", "minister"): "flag_black_xiang.png", ("black", "chariot"): "flag_black_che.png",
        ("black", "cavalry"): "flag_black_ma.png", ("black", "cannoneer"): "flag_black_pao.png",
        ("black", "soldier"): "flag_black_zu.png",
    }
    for (fac, role), fn in flag_map.items():
        mats[f"flag_{fac}_{role}"] = make_hd_mat(f"HD_Flag_{fac}_{role}", (0.7, 0.2, 0.2), roughness=0.62, albedo_file=fn)

    return mats

# --- Mesh & Loft Primitives ---

def create_obj(name, bm, col, mat=None, parent=None, loc=(0, 0, 0), rot=(0, 0, 0), smooth=True, subsurf=0):
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    if not bm.loops.layers.uv:
        uv_l = bm.loops.layers.uv.new("UVMap")
        for f in bm.faces:
            n = f.normal
            ax, ay, az = abs(n.x), abs(n.y), abs(n.z)
            for lp in f.loops:
                co = lp.vert.co
                if az >= ax and az >= ay:
                    lp[uv_l].uv = (co.x * 4.0, co.y * 4.0)
                elif ax >= ay:
                    lp[uv_l].uv = (co.y * 4.0, co.z * 4.0)
                else:
                    lp[uv_l].uv = (co.x * 4.0, co.z * 4.0)
    mesh = bpy.data.meshes.new(name + "_Mesh")
    bm.to_mesh(mesh)
    bm.free()
    if smooth:
        for p in mesh.polygons:
            p.use_smooth = True
    obj = bpy.data.objects.new(name, mesh)
    col.objects.link(obj)
    if mat:
        obj.data.materials.append(mat)
    if parent:
        obj.parent = parent
    obj.location = loc
    obj.rotation_euler = rot
    if subsurf > 0:
        mod = obj.modifiers.new("Subsurf", 'SUBSURF')
        mod.levels = subsurf
        mod.render_levels = subsurf
    return obj

def make_empty(name, loc, parent, col, rot=(0, 0, 0)):
    obj = bpy.data.objects.new(name, None)
    obj.empty_display_type = 'PLAIN_AXES'
    obj.empty_display_size = 0.08
    col.objects.link(obj)
    if parent:
        obj.parent = parent
    obj.location = loc
    obj.rotation_euler = rot
    return obj

def loft_rings(name, rings_spec, segs, col, mat, parent=None, loc=(0, 0, 0), rot=(0, 0, 0), cap_ends=True, smooth=True):
    """
    General-purpose sculpted loft tool!
    rings_spec: list of (cx, cy, cz, rx, ry) or (cz, rx, ry) tuples defining cross-sections!
    Produces ultra-clean organic carved armor, limbs, vases, boots, and horse bodies!
    """
    bm = bmesh.new()
    all_rings = []
    for item in rings_spec:
        if len(item) == 3:
            cx, cy, cz, rx, ry = 0.0, 0.0, item[0], item[1], item[2]
        else:
            cx, cy, cz, rx, ry = item
        rv = []
        for i in range(segs):
            a = 2.0 * math.pi * i / segs
            rv.append(bm.verts.new((cx + rx * math.cos(a), cy + ry * math.sin(a), cz)))
        all_rings.append(rv)

    for k in range(len(all_rings) - 1):
        r0, r1 = all_rings[k], all_rings[k + 1]
        for i in range(segs):
            ni = (i + 1) % segs
            bm.faces.new((r0[i], r0[ni], r1[ni], r1[i]))

    if cap_ends and len(all_rings) >= 2:
        bm.faces.new(list(reversed(all_rings[0])))
        bm.faces.new(all_rings[-1])

    return create_obj(name, bm, col, mat=mat, parent=parent, loc=loc, rot=rot, smooth=smooth)

def make_curved_plate(name, radius, arc_angle, z_bot, z_top, thickness, flare_bot, col, mat, parent=None, loc=(0, 0, 0), rot=(0, 0, 0)):
    """
    Builds a 3D curved Chinese armor plate (肩吞披膊 / 护胯甲裙 / 护膝瓦 / 盾面)!
    Centered around angle -pi/2 (-Y forward) or +X depending on `rot`, flaring gracefully outward at bottom!
    """
    bm = bmesh.new()
    nu, nv = 8, 5
    outer_grid, inner_grid = [], []
    for iv in range(nv + 1):
        tv = iv / nv  # 0 at bottom, 1 at top
        z = z_bot + tv * (z_top - z_bot)
        r_cur = radius + (1.0 - tv) ** 1.4 * flare_bot
        row_o, row_i = [], []
        for iu in range(nu + 1):
            tu = iu / nu - 0.5
            ang = tu * arc_angle
            ca, sa = math.cos(ang), math.sin(ang)
            # Rounded bottom corner curve
            z_drop = -0.025 * math.cos(tu * math.pi) * (1.0 - tv)
            row_o.append(bm.verts.new((r_cur * sa, -r_cur * ca, z + z_drop)))
            row_i.append(bm.verts.new(((r_cur - thickness) * sa, -(r_cur - thickness) * ca, z + z_drop)))
        outer_grid.append(row_o)
        inner_grid.append(row_i)

    for iv in range(nv):
        for iu in range(nu):
            bm.faces.new((outer_grid[iv][iu], outer_grid[iv][iu + 1], outer_grid[iv + 1][iu + 1], outer_grid[iv + 1][iu]))
            bm.faces.new((inner_grid[iv][iu], inner_grid[iv + 1][iu], inner_grid[iv + 1][iu + 1], inner_grid[iv][iu + 1]))
    # Rim Stitch
    for iu in range(nu):
        bm.faces.new((inner_grid[0][iu], inner_grid[0][iu + 1], outer_grid[0][iu + 1], outer_grid[0][iu]))
        bm.faces.new((outer_grid[nv][iu], outer_grid[nv][iu + 1], inner_grid[nv][iu + 1], inner_grid[nv][iu]))
    for iv in range(nv):
        bm.faces.new((outer_grid[iv][0], inner_grid[iv][0], inner_grid[iv + 1][0], outer_grid[iv + 1][0]))
        bm.faces.new((inner_grid[iv][nu], outer_grid[iv][nu], outer_grid[iv + 1][nu], inner_grid[iv + 1][nu]))

    return create_obj(name, bm, col, mat=mat, parent=parent, loc=loc, rot=rot, smooth=True)

def make_bevel_box(name, size, col, mat, parent=None, loc=(0, 0, 0), rot=(0, 0, 0), bevel=0.012, smooth=True):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co.x *= size[0]
        v.co.y *= size[1]
        v.co.z *= size[2]
    sb = min(bevel, min(size) * 0.30)
    if sb > 0:
        bmesh.ops.bevel(bm, geom=list(bm.edges), offset=sb, segments=3, affect='EDGES')
    return create_obj(name, bm, col, mat=mat, parent=parent, loc=loc, rot=rot, smooth=smooth)

def make_sphere_part(name, radius, col, mat, parent=None, loc=(0, 0, 0), scale=(1, 1, 1)):
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=18, v_segments=14, radius=radius)
    for v in bm.verts:
        v.co.x *= scale[0]
        v.co.y *= scale[1]
        v.co.z *= scale[2]
    return create_obj(name, bm, col, mat=mat, parent=parent, loc=loc, smooth=True)

# --- High-Craft Kitbash Anatomy Components ---

def build_sculpted_head(name, hr, face_shape, col, mat_face, mat_oak, parent, loc):
    """
    3D Sculpted Wooden Opera Head facing -Y!
    Features 3D brow ridge, recessed eye sockets, 3D sculpted nose bridge, cheekbone contour,
    role-specific jaw taper ('heroic', 'maiden', 'comic'), and 3D carved wooden ears!
    """
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=32, v_segments=24, radius=1.0)

    rx, ry, rz = hr * 0.94, hr * 0.94, hr * 1.12
    for v in bm.verts:
        nx, ny, nz = v.co.x, v.co.y, v.co.z  # unit sphere coords

        # Role jaw & cheek silhouette shaping
        if face_shape == "maiden":  # 刀马旦精致瓜子脸
            jaw_w = 1.0 - 0.32 * max(0.0, -nz) ** 1.3
            chin_pt = 0.06 * max(0.0, -nz - 0.5)
        elif face_shape == "comic":  # 丑角圆润喜感脸
            jaw_w = 1.0 + 0.08 * math.exp(-((nz + 0.20) ** 2) / 0.12) - 0.10 * max(0.0, -nz - 0.5)
            chin_pt = 0.0
        else:  # 武将饱满方阔国字脸
            jaw_w = 1.0 + 0.06 * math.exp(-((nz + 0.25) ** 2) / 0.15) - 0.14 * max(0.0, -nz - 0.55)
            chin_pt = 0.05 * max(0.0, -nz - 0.45)

        x = nx * rx * jaw_w
        y = ny * ry
        z = nz * rz

        # Front facial bone relief (ny < 0 is front -Y face!)
        if ny < -0.15:
            front_w = min(1.0, (-ny - 0.15) / 0.65)
            # 1) 3D Prominent Brow Ridge (z around +0.22..+0.38)
            brow_bump = 0.09 * hr * math.exp(-((nz - 0.26) ** 2) / 0.018) * math.exp(-(nx ** 2) / 0.38)
            # 2) Subtle Eye Socket Recess (z around +0.06, |nx| around 0.34)
            eye_recess = -0.055 * hr * math.exp(-((nz - 0.07) ** 2) / 0.016) * (
                math.exp(-((nx - 0.34) ** 2) / 0.03) + math.exp(-((nx + 0.34) ** 2) / 0.03)
            )
            # 3) 3D Sculpted Nose Bridge & Tip (nx near 0, nz from -0.15 to +0.18)
            nose_bridge = 0.13 * hr * math.exp(-(nx ** 2) / 0.016) * math.exp(-((nz + 0.04) ** 2) / 0.045)
            # 4) Defined Chin & Cheekbones
            chin_bump = (0.06 * hr + chin_pt * hr) * math.exp(-(nx ** 2) / 0.08) * math.exp(-((nz + 0.58) ** 2) / 0.04)

            y -= front_w * (brow_bump + eye_recess + nose_bridge + chin_bump)

        v.co = Vector((x, y, z))

    # Front planar UV projection aligned identically with generate_hd_textures.py!
    uv_layer = bm.loops.layers.uv.new("UVMap")
    for face in bm.faces:
        cy_avg = sum(v.co.y for v in face.verts) / len(face.verts)
        for loop in face.loops:
            vx, vy, vz = loop.vert.co
            if cy_avg < 0.02 * ry:
                u = 0.5 + (vx / (hr * 0.94)) * 0.43
                v = 0.5 + (vz / (hr * 1.12)) * 0.43
                loop[uv_layer].uv = (max(0.04, min(0.96, u)), max(0.04, min(0.96, v)))
            else:
                loop[uv_layer].uv = (0.06 + 0.03 * (vx / rx), 0.06 + 0.03 * (vz / rz))

    head = create_obj(name, bm, col, mat=mat_face, parent=parent, loc=loc, smooth=True)

    # 3D Carved Wooden Ears on ±X (dainty & neatly tucked)!
    for sx, sname in [(-1, "L"), (1, "R")]:
        loft_rings(
            f"{name}_Ear_{sname}",
            [(-0.024, 0.011, 0.016), (-0.006, 0.015, 0.024), (0.018, 0.016, 0.025), (0.032, 0.010, 0.014)],
            12, col, mat_oak, parent=head, loc=(sx * hr * 0.89, 0.03, -0.01), rot=(0, sx * 0.14, 0)
        )
    return head


def build_heroic_torso_and_skirt(tag, role, sw, hip_z, torso_h, col, mats, mat_armor, mat_scales, mat_trim, root):
    """
    Replaces v1's round beach-ball torso with an authentic sculpted Chinese warrior cuirass (胸背大铠)
    or crossed-lapel martial tunic (交领战袄 for soldier), complete with waist girdle, beast buckle,
    curved lamellar thigh tassets (山文甲裙), and front battle apron (前挡战袍)!
    Returns: (pelvis_obj, torso_obj)
    """
    # 1. Sculpted Pelvis Core + Ornate Waist Girdle (玉带腰封)
    pelvis = loft_rings(
        f"{tag}_Pelvis",
        [(-0.06, 0.115 * sw, 0.095 * sw), (-0.01, 0.138 * sw, 0.112 * sw), (0.055, 0.126 * sw, 0.104 * sw)],
        20, col, mat_armor, parent=root, loc=(0, 0, hip_z)
    )
    # Gold/Bronze Girdle Belt + Lion/Cloud Waist Buckle
    loft_rings(
        f"{tag}_WaistBelt",
        [(-0.024, 0.142 * sw, 0.118 * sw), (0.0, 0.148 * sw, 0.122 * sw), (0.026, 0.142 * sw, 0.118 * sw)],
        20, col, mat_trim, parent=pelvis, loc=(0, 0, 0.022)
    )
    make_bevel_box(f"{tag}_BeltClasp", (0.082 * sw, 0.036, 0.066), col, mat_trim, parent=pelvis, loc=(0, -0.122 * sw, 0.022), bevel=0.012)

    # Layered Lamellar Skirt Tassets (左右弧形山文甲裙) & Front Battle Apron (战袍前挡)!
    if role != "soldier":
        skirt_len = 0.20 if role in ("general", "minister", "chariot") else 0.15
        for sx, sname in [(-1, "L"), (1, "R")]:
            tasset = make_curved_plate(
                f"{tag}_Tasset_{sname}", radius=0.135 * sw, arc_angle=1.35,
                z_bot=-skirt_len, z_top=0.01, thickness=0.022, flare_bot=0.055 * sw,
                col=col, mat=mat_scales, parent=pelvis, loc=(0, 0, 0.0), rot=(0, 0, sx * math.pi * 0.48)
            )
            # Bottom gold border rim on tasset
            make_curved_plate(
                f"{tag}_TassetTrim_{sname}", radius=0.137 * sw + 0.050 * sw, arc_angle=1.37,
                z_bot=-skirt_len - 0.012, z_top=-skirt_len + 0.018, thickness=0.026, flare_bot=0.005,
                col=col, mat=mat_trim, parent=pelvis, loc=(0, 0, 0.0), rot=(0, 0, sx * math.pi * 0.48)
            )
        # Front embroidered battle-apron hanging between legs (前挡)
        if role != "cavalry":
            ap_len = skirt_len * 1.12
            make_curved_plate(
                f"{tag}_FrontApron", radius=0.124 * sw, arc_angle=0.72,
                z_bot=-ap_len, z_top=0.0, thickness=0.018, flare_bot=0.032,
                col=col, mat=mat_armor, parent=pelvis
            )
            make_curved_plate(
                f"{tag}_FrontApronTrim", radius=0.126 * sw + 0.030, arc_angle=0.74,
                z_bot=-ap_len - 0.012, z_top=-ap_len + 0.018, thickness=0.022, flare_bot=0.003,
                col=col, mat=mat_trim, parent=pelvis
            )
    else:
        # Soldier wears a nimble split martial tunic hem (短打战袄下摆)
        make_curved_plate(
            f"{tag}_TunicHem_F", radius=0.126 * sw, arc_angle=1.65,
            z_bot=-0.10, z_top=0.01, thickness=0.016, flare_bot=0.028,
            col=col, mat=mat_armor, parent=pelvis
        )
        make_curved_plate(
            f"{tag}_TunicHem_B", radius=0.126 * sw, arc_angle=1.65,
            z_bot=-0.10, z_top=0.01, thickness=0.016, flare_bot=0.028,
            col=col, mat=mat_armor, parent=pelvis, rot=(0, 0, math.pi)
        )

    # 2. Exposed Turned Oak Waist Ball-Joint + Heroic Inverted-Trapezoid Cuirass Torso!
    waist_j = make_sphere_part(f"{tag}_WaistJoint", 0.088 * sw, col, mats["oak"], parent=pelvis, loc=(0, 0, 0.058))

    if role == "guard":
        # Agile S-curve feminine Daomadan warrior breastplate
        torso_profile = [
            (0.00,             0.112 * sw, 0.092 * sw),
            (torso_h * 0.25,   0.126 * sw, 0.102 * sw),
            (torso_h * 0.62,   0.152 * sw, 0.124 * sw),
            (torso_h * 0.86,   0.146 * sw, 0.112 * sw),
            (torso_h * 1.00,   0.086 * sw, 0.078 * sw),
        ]
    else:
        # Broad-shouldered heroic V-tapered warrior chest cuirass!
        torso_profile = [
            (0.00,             0.122 * sw, 0.100 * sw),
            (torso_h * 0.22,   0.142 * sw, 0.116 * sw),
            (torso_h * 0.64,   0.172 * sw, 0.136 * sw),
            (torso_h * 0.88,   0.164 * sw, 0.124 * sw),
            (torso_h * 1.00,   0.095 * sw, 0.085 * sw),
        ]

    torso = loft_rings(f"{tag}_Torso", torso_profile, 24, col, mat_armor, parent=waist_j, loc=(0, 0, 0.015))

    # Sculpted Collar Armor / Cross-Lapels (立领护颈 / 兵卒贴身交领衣襟)
    if role == "soldier":
        # Tailored thin V-neck crossed cloth collar hugging the chest cleanly!
        loft_rings(f"{tag}_ClothCollar", [(0.0, 0.096 * sw, 0.086 * sw), (0.034, 0.088 * sw, 0.080 * sw)],
                   20, col, mats["bamboo"], parent=torso, loc=(0, 0, torso_h * 0.92))
        for sx, y_off in [(-1, -0.002), (1, -0.005)]:
            make_bevel_box(f"{tag}_Lapel_{sx}", (0.024, 0.008, torso_h * 0.56), col, mats["bamboo"],
                           parent=torso, loc=(sx * 0.038, -0.134 * sw + y_off, torso_h * 0.64),
                           rot=(-0.10, sx * 0.30, -sx * 0.12), bevel=0.003)
    else:
        # Raised metallic armored collar & breastplate details
        loft_rings(
            f"{tag}_ArmorCollar",
            [(0.0, 0.098 * sw, 0.088 * sw), (0.042, 0.086 * sw, 0.078 * sw)],
            20, col, mat_trim, parent=torso, loc=(0, 0, torso_h * 0.94)
        )
        # Sculpted Round Heart-Guard Mirror (护心镜) on General, Minister, Cavalry, Guard
        if role in ("general", "minister", "cavalry", "guard"):
            mg_r = 0.068 if role in ("general", "minister") else 0.052
            make_sphere_part(f"{tag}_HeartMirrorRim", mg_r * 1.18, col, mat_trim, parent=torso,
                             loc=(0, -0.134 * sw, torso_h * 0.58), scale=(1.0, 0.28, 1.0))
            make_sphere_part(f"{tag}_HeartMirrorBoss", mg_r * 0.85, col, mats["steel"] if role != "general" else mat_trim,
                             parent=torso, loc=(0, -0.144 * sw, torso_h * 0.58), scale=(1.0, 0.42, 1.0))
        elif role == "chariot":
            # Heavy riveted breastplate bands + 6 brass studs
            make_curved_plate(f"{tag}_ChestBand", radius=0.174 * sw, arc_angle=1.55,
                              z_bot=torso_h * 0.32, z_top=torso_h * 0.72, thickness=0.016, flare_bot=0.0,
                              col=col, mat=mat_scales, parent=torso)
            for bx in (-0.075, 0.0, 0.075):
                for bz in (0.42, 0.64):
                    make_sphere_part(f"{tag}_Stud_{bx}_{bz}", 0.020, col, mat_trim, parent=torso,
                                     loc=(bx * sw, -0.142 * sw, torso_h * bz))

    return pelvis, torso


def build_armored_leg_and_cloud_boot(tag, sname, sx, role, sw, hip_z, col, mats, mat_armor, mat_trim, pelvis):
    """
    Articulated wooden puppet leg with thigh armor, sculpted knee-guard plate (护膝),
    tapered shin greave (绑腿胫甲), and upturned Chinese cloud-toe combat boot (翘头战靴) resting at Z=0.0!
    """
    leg_span = hip_z - 0.055
    thigh_l = leg_span * 0.50
    shin_l = leg_span * 0.50

    hip_j = make_sphere_part(f"{tag}_Hip_{sname}", 0.054 * sw, col, mats["oak"], parent=pelvis, loc=(sx * 0.088 * sw, 0, -0.042))

    # Tapered sculpted thigh
    loft_rings(
        f"{tag}_Thigh_{sname}",
        [(-thigh_l, 0.048 * sw, 0.048 * sw), (-thigh_l * 0.5, 0.062 * sw, 0.060 * sw), (0.0, 0.056 * sw, 0.056 * sw)],
        16, col, mat_armor if role != "soldier" else mats["walnut"], parent=hip_j
    )

    knee_j = make_sphere_part(f"{tag}_Knee_{sname}", 0.048 * sw, col, mats["oak"], parent=hip_j, loc=(0, 0, -thigh_l - 0.004))
    # Sculpted Knee-Guard Tile (护膝瓦) on Officers!
    if role != "soldier":
        make_curved_plate(f"{tag}_KneeGuard_{sname}", radius=0.056 * sw, arc_angle=1.3,
                          z_bot=-0.038, z_top=0.038, thickness=0.014, flare_bot=0.008,
                          col=col, mat=mat_trim, parent=knee_j)

    # Tapered Shin Greave (护腿胫甲) with upper & lower metallic cuff bands
    shin_mat = mat_armor if role != "soldier" else mats["oak"]
    loft_rings(
        f"{tag}_Shin_{sname}",
        [(-shin_l, 0.042 * sw, 0.044 * sw), (-shin_l * 0.45, 0.054 * sw, 0.056 * sw), (0.0, 0.048 * sw, 0.048 * sw)],
        16, col, shin_mat, parent=knee_j
    )
    loft_rings(f"{tag}_GreaveCuff_{sname}", [(-0.015, 0.056 * sw, 0.058 * sw), (0.015, 0.056 * sw, 0.058 * sw)],
               16, col, mat_trim, parent=knee_j, loc=(0, 0, -shin_l * 0.25))

    # Sculpted Chinese Cloud-Toe Combat Boot (翘头云纹战靴) resting flat on Z=0.0!
    boot_mat = mats["walnut"] if role == "soldier" else (mats["black_lacquer"] if faction_is_red(mat_armor) else mats["walnut"])
    boot_root = make_empty(f"{tag}_Boot_{sname}", (0, 0, -shin_l - 0.012), knee_j, col)
    # Boot ankle & vamp loft
    make_bevel_box(f"{tag}_BootBody_{sname}", (0.098 * sw, 0.165, 0.068), col, boot_mat, parent=boot_root, loc=(0, -0.025, 0.012), bevel=0.020)
    # Thick Ivory/Oak Sole
    make_bevel_box(f"{tag}_BootSole_{sname}", (0.104 * sw, 0.175, 0.022), col, mats["oak"], parent=boot_root, loc=(0, -0.026, -0.022), bevel=0.008)
    # Upturned Chinese Cloud-Toe Tip (翘头靴尖)!
    make_sphere_part(f"{tag}_BootCloudToe_{sname}", 0.038 * sw, col, mat_trim if role in ("general", "minister", "guard") else boot_mat,
                     parent=boot_root, loc=(0, -0.112, 0.022), scale=(1.15, 1.0, 0.85))
    return hip_j, knee_j

def faction_is_red(mat_armor):
    return "Red" in mat_armor.name


def build_armored_arm_and_hand(tag, sname, sx, role, sw, sh_pos, arm_pose, elb_pose, col, mats, mat_armor, mat_scales, mat_trim, torso):
    """
    Builds shoulder socket + class pauldron (双层披膊肩吞 or 立体金象首吞肩!) + upper arm sleeve +
    oak elbow joint + gold-cuffed tapered bracer (护腕) + sculpted wooden fist with thumb & fingers!
    Returns: (sh_j, elb_j, hand_grip_empty)
    """
    sh_j = make_sphere_part(f"{tag}_Shoulder_{sname}", 0.056 * sw, col, mats["oak"], parent=torso, loc=sh_pos)
    sh_j.rotation_euler = arm_pose

    # Sculpted Shoulder Pauldrons (吞肩铠) attached to Torso near shoulder (so pauldrons stay heroic & level even when arms swing!)
    pauld_anchor = make_empty(f"{tag}_PauldronMount_{sname}", (sh_pos[0] * 0.96, 0, sh_pos[2] + 0.02), torso, col)
    if role in ("general", "chariot", "cavalry"):
        p_arc = 1.65 if role != "cavalry" else 1.35
        make_curved_plate(f"{tag}_PauldronTop_{sname}", radius=0.072 * sw, arc_angle=p_arc,
                          z_bot=-0.075, z_top=0.035, thickness=0.018, flare_bot=0.055,
                          col=col, mat=mat_scales, parent=pauld_anchor, rot=(0, 0, sx * math.pi * 0.5))
        make_curved_plate(f"{tag}_PauldronRim_{sname}", radius=0.074 * sw + 0.050, arc_angle=p_arc + 0.04,
                          z_bot=-0.085, z_top=-0.060, thickness=0.022, flare_bot=0.005,
                          col=col, mat=mat_trim, parent=pauld_anchor, rot=(0, 0, sx * math.pi * 0.5))
        if role == "chariot":
            # Spiked juggernaut shoulder boss
            loft_rings(f"{tag}_PauldSpike_{sname}", [(0.0, 0.026, 0.026), (0.075, 0.003, 0.003)],
                       10, col, mat_trim, parent=pauld_anchor, loc=(sx * 0.065, 0, 0.03), rot=(0, sx * 0.55, 0))
    elif role == "guard":
        # Elegant upturned lotus-petal shoulder wing (刀马旦云肩)
        make_curved_plate(f"{tag}_CloudShoulder_{sname}", radius=0.062 * sw, arc_angle=1.45,
                          z_bot=-0.045, z_top=0.028, thickness=0.015, flare_bot=0.048,
                          col=col, mat=mat_armor, parent=pauld_anchor, rot=(0, 0, sx * math.pi * 0.5))
        make_curved_plate(f"{tag}_CloudShoulderTrim_{sname}", radius=0.064 * sw + 0.044, arc_angle=1.48,
                          z_bot=-0.054, z_top=-0.034, thickness=0.018, flare_bot=0.004,
                          col=col, mat=mat_trim, parent=pauld_anchor, rot=(0, 0, sx * math.pi * 0.5))
    elif role == "minister":
        # HIGH-CRAFT 3D SCULPTED GOLDEN ELEPHANT-HEAD PAULDRON angled 38° toward front (-Y) so trunk & tusks show prominently!
        esk = make_sphere_part(f"{tag}_ElephSkull_{sname}", 0.076, col, mat_trim, parent=pauld_anchor,
                               loc=(sx * 0.042, -0.018, 0.005), scale=(1.05, 1.08, 0.96))
        esk.rotation_euler = (0, 0, sx * 0.65)
        for ey_s in (-1, 1):
            make_sphere_part(f"{tag}_ElephEar_{sname}_{ey_s}", 0.052, col, mat_trim, parent=esk,
                             loc=(sx * 0.005, ey_s * 0.066, 0.0), scale=(0.82, 0.24, 1.12))
        # Curved curling elephant trunk extending outward-forward & curling up!
        for k, (tx, tz, tr) in enumerate([(0.055, -0.032, 0.028), (0.084, -0.068, 0.022), (0.102, -0.098, 0.018), (0.118, -0.084, 0.014)]):
            make_sphere_part(f"{tag}_ElephTrunk_{sname}_{k}", tr, col, mat_trim, parent=esk, loc=(sx * tx, -0.01, tz))
        # Gleaming white curved ivory tusks flanking trunk clearly visible from front!
        for ty_s in (-1, 1):
            loft_rings(f"{tag}_ElephTusk_{sname}_{ty_s}", [(0.0, 0.015, 0.015), (0.055, 0.011, 0.011), (0.11, 0.002, 0.002)],
                       10, col, mats["ivory"], parent=esk, loc=(sx * 0.050, ty_s * 0.036 - 0.005, -0.038),
                       rot=(ty_s * 0.12, sx * 1.35, 0))
    elif role == "cannoneer":
        # Compact iron-studded bombardier shoulder pad
        make_curved_plate(f"{tag}_BombPad_{sname}", radius=0.064 * sw, arc_angle=1.3,
                          z_bot=-0.052, z_top=0.025, thickness=0.016, flare_bot=0.030,
                          col=col, mat=mats["dark_iron"], parent=pauld_anchor, rot=(0, 0, sx * math.pi * 0.5))

    # Upper Arm Sleeve
    loft_rings(
        f"{tag}_UpperArm_{sname}",
        [(-0.150, 0.042 * sw, 0.042 * sw), (-0.075, 0.052 * sw, 0.052 * sw), (0.0, 0.048 * sw, 0.048 * sw)],
        16, col, mat_armor if role != "soldier" else mats["oak"], parent=sh_j
    )

    # Oak Elbow Joint + Tapered Armored Vambrace Bracer (金箍收口护腕)
    elb_j = make_sphere_part(f"{tag}_Elbow_{sname}", 0.042 * sw, col, mats["oak"], parent=sh_j, loc=(0, 0, -0.155))
    elb_j.rotation_euler = elb_pose

    bracer_mat = mat_armor if role != "soldier" else mats["walnut"]
    loft_rings(
        f"{tag}_Bracer_{sname}",
        [(-0.140, 0.038 * sw, 0.040 * sw), (-0.065, 0.050 * sw, 0.052 * sw), (-0.01, 0.045 * sw, 0.045 * sw)],
        16, col, bracer_mat, parent=elb_j
    )
    # Dual Metallic Bracer Cuffs
    for cz in (-0.030, -0.125):
        loft_rings(f"{tag}_BracerRing_{sname}_{abs(int(cz*100))}", [(-0.010, 0.051 * sw, 0.053 * sw), (0.010, 0.051 * sw, 0.053 * sw)],
                   16, col, mat_trim, parent=elb_j, loc=(0, 0, cz))

    # Sculpted Wooden Puppet Fist (Palm + Curled Fingers Block + Carved Thumb!)
    wrist = make_empty(f"{tag}_Hand_{sname}", (0, 0, -0.158), elb_j, col)
    make_bevel_box(f"{tag}_Palm_{sname}", (0.052 * sw, 0.062 * sw, 0.058 * sw), col, mats["oak"], parent=wrist, loc=(0, -0.006, -0.010), bevel=0.015)
    make_bevel_box(f"{tag}_Fingers_{sname}", (0.048 * sw, 0.036 * sw, 0.052 * sw), col, mats["oak"], parent=wrist, loc=(-sx * 0.012, -0.032, -0.012), bevel=0.012)
    make_bevel_box(f"{tag}_Thumb_{sname}", (0.026 * sw, 0.042 * sw, 0.026 * sw), col, mats["oak"], parent=wrist, loc=(-sx * 0.026, -0.018, 0.014), rot=(0.25, 0, sx * 0.35), bevel=0.008)

    return sh_j, elb_j, wrist
