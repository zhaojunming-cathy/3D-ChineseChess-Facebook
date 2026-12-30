import os
import json
import math
import bpy
import bmesh
from mathutils import Vector

TEX_V3_DIR = "/Users/zhaojunming/AntigravityWorkspace/Normal/xiangqi_3d/textures_v3"

def load_landmarks():
    with open(os.path.join(TEX_V3_DIR, "v3_face_landmarks.json"), "r") as f:
        return json.load(f)

def load_img(path, non_color=False):
    name = "V3_" + os.path.basename(path)
    img = bpy.data.images.get(name)
    if img is None:
        img = bpy.data.images.load(path)
        img.name = name
    else:
        img.filepath = path
        img.reload()
    if non_color:
        img.colorspace_settings.name = 'Non-Color'
    img.pack()
    return img

def face_tex_key(role, faction):
    if role == "general":
        return f"general_{faction}"
    return role

def make_v3_opera_face_material(role, faction):
    key = face_tex_key(role, faction)
    prefix = f"v3_face_{key}"
    mat_name = f"Mat_V3_OperaFace_{key}"
    mat = bpy.data.materials.get(mat_name) or bpy.data.materials.new(mat_name)
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links
    nodes.clear()

    out = nodes.new("ShaderNodeOutputMaterial")
    out.location = (560, 0)
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (200, 0)
    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = 0.65
        bsdf.inputs["Coat Roughness"].default_value = 0.14
    elif "Clearcoat" in bsdf.inputs:
        bsdf.inputs["Clearcoat"].default_value = 0.65

    t_alb = nodes.new("ShaderNodeTexImage")
    t_alb.location = (-360, 260)
    t_alb.image = load_img(os.path.join(TEX_V3_DIR, f"{prefix}_albedo.png"), non_color=False)
    links.new(t_alb.outputs["Color"], bsdf.inputs["Base Color"])

    t_met = nodes.new("ShaderNodeTexImage")
    t_met.location = (-360, 40)
    t_met.image = load_img(os.path.join(TEX_V3_DIR, f"{prefix}_metallic.png"), non_color=True)
    links.new(t_met.outputs["Color"], bsdf.inputs["Metallic"])

    t_rgh = nodes.new("ShaderNodeTexImage")
    t_rgh.location = (-360, -180)
    t_rgh.image = load_img(os.path.join(TEX_V3_DIR, f"{prefix}_roughness.png"), non_color=True)
    links.new(t_rgh.outputs["Color"], bsdf.inputs["Roughness"])

    t_nrm = nodes.new("ShaderNodeTexImage")
    t_nrm.location = (-580, -400)
    t_nrm.image = load_img(os.path.join(TEX_V3_DIR, f"{prefix}_normal.png"), non_color=True)
    nmap = nodes.new("ShaderNodeNormalMap")
    nmap.location = (-180, -400)
    nmap.inputs["Strength"].default_value = 0.85
    links.new(t_nrm.outputs["Color"], nmap.inputs["Color"])
    links.new(nmap.outputs["Normal"], bsdf.inputs["Normal"])

    return mat

def make_eyeball_material():
    eye_tex = os.path.join(TEX_V3_DIR, "v3_eyeball_iris.png")
    mat_name = "Mat_V3_GlossyEyeball"
    mat = bpy.data.materials.get(mat_name) or bpy.data.materials.new(mat_name)
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links
    nodes.clear()

    out = nodes.new("ShaderNodeOutputMaterial")
    out.location = (420, 0)
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (100, 0)
    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    bsdf.inputs["Roughness"].default_value = 0.04
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = 1.0
        bsdf.inputs["Coat Roughness"].default_value = 0.02

    tn = nodes.new("ShaderNodeTexImage")
    tn.location = (-260, 0)
    tn.image = load_img(eye_tex, non_color=False)
    links.new(tn.outputs["Color"], bsdf.inputs["Base Color"])
    return mat

def make_simple_v3_mat(name, srgb, roughness=0.5, metallic=0.0):
    def s2l(c):
        return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    if not bsdf:
        mat.node_tree.nodes.clear()
        out = mat.node_tree.nodes.new("ShaderNodeOutputMaterial")
        bsdf = mat.node_tree.nodes.new("ShaderNodeBsdfPrincipled")
        mat.node_tree.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    bsdf.inputs["Base Color"].default_value = (s2l(srgb[0]), s2l(srgb[1]), s2l(srgb[2]), 1.0)
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    return mat

def sculpt_displacement(nx, ny, nz, rx, ry, rz, hr, face_shape, eye_xn, eye_zn, mouth_zn):
    """
    High-detail 3D anatomical facial bone relief tailored per character archetype ('heroic', 'maiden', 'comic')!
    """
    if face_shape == "maiden":  # 刀马旦精致鹅蛋瓜子脸
        jaw_taper = -0.28 * (max(0.0, -nz) ** 1.35)
        cheek_flare = 0.035 * math.exp(-((nz + 0.04) ** 2) / 0.08)
    elif face_shape == "comic":  # 武丑/兵卒饱满苹果肌喜感脸
        jaw_taper = 0.075 * math.exp(-((nz + 0.24) ** 2) / 0.12) - 0.10 * max(0.0, -nz - 0.58)
        cheek_flare = 0.082 * math.exp(-((nz + 0.10) ** 2) / 0.09)
    else:  # 重将方阔威严国字骨相
        jaw_taper = 0.050 * math.exp(-((nz + 0.44) ** 2) / 0.09) - 0.12 * max(0.0, -nz - 0.62)
        cheek_flare = 0.060 * math.exp(-((nz + 0.05) ** 2) / 0.08)

    x = nx * rx * (1.0 + cheek_flare * math.exp(-((ny + 0.45) ** 2) / 0.25) + jaw_taper)
    y = ny * ry
    z = nz * rz

    if ny < -0.10:
        fw = min(1.0, (-ny - 0.10) / 0.55)
        nose_tip_zn = mouth_zn + 0.22

        # 1) 3D Sculpted Brow Ridge
        brow_str = 0.065 if face_shape == "maiden" else 0.115
        brow_arch_z = eye_zn + 0.16 + 0.11 * (abs(nx) ** 1.4)
        brow_bump = brow_str * hr * math.exp(-((nz - brow_arch_z) ** 2) / 0.011) * math.exp(-((abs(nx) - 0.36) ** 2) / 0.16)

        # 2) Cheekbone (颧骨)
        zygoma = 0.065 * hr * math.exp(-((nz - (eye_zn - 0.16)) ** 2) / 0.022) * math.exp(-((abs(nx) - 0.54) ** 2) / 0.045)

        # 3) Recessed Eyelid Rim & Eye Socket Dip
        d_eye_l = ((nx + eye_xn) / 0.21) ** 2 + ((nz - eye_zn) / 0.105) ** 2
        d_eye_r = ((nx - eye_xn) / 0.21) ** 2 + ((nz - eye_zn) / 0.105) ** 2
        eye_lid_rim = 0.042 * hr * (math.exp(-((d_eye_l - 1.05) ** 2) / 0.18) + math.exp(-((d_eye_r - 1.05) ** 2) / 0.18))
        eye_socket_dip = -0.095 * hr * (math.exp(-(d_eye_l ** 1.5) / 0.65) + math.exp(-(d_eye_r ** 1.5) / 0.65))

        # 4) Sculpted Nose Bridge, Tip & Flanking Alar Nostril Wings (鼻梁、鼻头、双鼻翼)!
        bridge_t = max(0.0, min(1.0, (eye_zn + 0.08 - nz) / max(0.01, (eye_zn + 0.08 - nose_tip_zn))))
        in_bridge = math.exp(-((nz - 0.5 * (eye_zn + 0.06 + nose_tip_zn)) ** 2) / 0.048)
        n_scale = 0.78 if face_shape == "maiden" else (1.12 if face_shape == "comic" else 1.0)
        nose_ridge = (0.085 + 0.085 * bridge_t) * n_scale * hr * math.exp(-(nx ** 2) / 0.011) * in_bridge
        nose_tip = 0.135 * n_scale * hr * math.exp(-(nx ** 2) / 0.014) * math.exp(-((nz - nose_tip_zn) ** 2) / 0.008)
        alar_wings = 0.074 * n_scale * hr * (
            math.exp(-((nx - 0.160) ** 2) / 0.007) + math.exp(-((nx + 0.160) ** 2) / 0.007)
        ) * math.exp(-((nz - (nose_tip_zn + 0.015)) ** 2) / 0.006)

        # 5) Lips & Chin Boss
        lip_mound = 0.058 * hr * math.exp(-(nx ** 2) / 0.048) * math.exp(-((nz - mouth_zn) ** 2) / 0.009)
        chin_boss = 0.072 * hr * math.exp(-(nx ** 2) / 0.060) * math.exp(-((nz - (mouth_zn - 0.23)) ** 2) / 0.018)

        y -= fw * (brow_bump + zygoma + eye_lid_rim + eye_socket_dip + nose_ridge + nose_tip + alar_wings + lip_mound + chin_boss)

    return Vector((x, y, z))


def build_v3_articulated_head(prefix, role, faction, face_shape, hr, col, oak_mat, parent=None, loc=(0, 0, 0)):
    """
    Universal V3 High-Craft Articulated Marionette Head Builder (Zero PIL inside Blender!):
    Builds UpperSkull (with real carved 3D eye-socket cutouts & marionette jaw housing),
    ArticulatedJaw (with beveled wooden side walls & lower teeth), UpperTeeth,
    independent 3D glossy Eyeballs (Eye_L/R), 3D sculpted Brows (Brow_L/R), and anatomical Ears!
    """
    landmarks_all = load_landmarks()
    tkey = face_tex_key(role, faction)
    lm = landmarks_all[tkey]
    G = lm["grid_size"]
    egrid = lm["grid"]

    u_scale = lm["u_scale"]
    v_scale = lm["v_scale"]
    eye_xn = abs(0.5 - lm["eye_u"]) / u_scale
    eye_zn = (lm["eye_v_bl"] - 0.5) / v_scale
    mouth_zn = (lm["mouth_v_bl"] - 0.5) / v_scale
    jaw_xn = 0.285 if face_shape == "maiden" else 0.358

    mat_face = make_v3_opera_face_material(role, faction)
    mat_eye = make_eyeball_material()
    mat_cavity = make_simple_v3_mat("Mat_V3_MouthCavity", (0.035, 0.018, 0.018), roughness=0.88)
    mat_teeth = make_simple_v3_mat("Mat_V3_IvoryTeeth", (0.94, 0.90, 0.80), roughness=0.26)
    mat_brow = make_simple_v3_mat("Mat_V3_OperaInkBrow", (0.05, 0.04, 0.04), roughness=0.38)

    rx, ry, rz = hr * 0.95, hr * 0.96, hr * 1.15

    def calc_uv(nx_b, ny_b, nz_b):
        if ny_b < 0.04:
            u = 0.5 + nx_b * u_scale
            v = 0.5 + nz_b * v_scale
            return (max(0.02, min(0.98, u)), max(0.02, min(0.98, v)))
        return (0.05 + 0.03 * nx_b, 0.50 + 0.35 * nz_b)

    def is_eye_opening_uv(u, v):
        gx = max(0, min(G - 1, int(u * G)))
        gy = max(0, min(G - 1, int(v * G)))
        return egrid[gy][gx] == 1

    # 1. Upper Skull (72x54 high-density quad mesh)
    bm_skull = bmesh.new()
    bmesh.ops.create_uvsphere(bm_skull, u_segments=72, v_segments=54, radius=1.0)
    unit_coords = {}
    for v in bm_skull.verts:
        nx, ny, nz = v.co.x, v.co.y, v.co.z
        unit_coords[v] = (nx, ny, nz)
        v.co = sculpt_displacement(nx, ny, nz, rx, ry, rz, hr, face_shape, eye_xn, eye_zn, mouth_zn)

    def is_marionette_jaw_face(cnx, cny, cnz):
        return (cny < -0.15) and (abs(cnx) < jaw_xn) and (cnz < mouth_zn) and (cnz > -0.93)

    uv_sk = bm_skull.loops.layers.uv.new("UVMap")
    eye_faces, jaw_faces = [], []
    for f in bm_skull.faces:
        cnx = sum(unit_coords[v][0] for v in f.verts) / len(f.verts)
        cny = sum(unit_coords[v][1] for v in f.verts) / len(f.verts)
        cnz = sum(unit_coords[v][2] for v in f.verts) / len(f.verts)
        cu, cv = calc_uv(cnx, cny, cnz)
        for lp in f.loops:
            lp[uv_sk].uv = calc_uv(*unit_coords[lp.vert])

        if cny < -0.25 and is_eye_opening_uv(cu, cv):
            eye_faces.append(f)
        elif is_marionette_jaw_face(cnx, cny, cnz):
            jaw_faces.append(f)

    if eye_faces:
        b_edges = [e for e in bm_skull.edges if (sum((f in eye_faces) for f in e.link_faces) == 1)]
        bmesh.ops.delete(bm_skull, geom=eye_faces, context='FACES')
        if b_edges:
            ret = bmesh.ops.extrude_edge_only(bm_skull, edges=b_edges)
            for ev in [ele for ele in ret["geom"] if isinstance(ele, bmesh.types.BMVert)]:
                ev.co.y += 0.036
            for ef in [ele for ele in ret["geom"] if isinstance(ele, bmesh.types.BMFace)]:
                ef.material_index = 1

    valid_jf = [f for f in jaw_faces if f.is_valid]
    if valid_jf:
        jb_edges = [e for e in bm_skull.edges if e.is_valid and (sum((f in valid_jf) for f in e.link_faces) == 1)]
        bmesh.ops.delete(bm_skull, geom=valid_jf, context='FACES')
        if jb_edges:
            ret_j = bmesh.ops.extrude_edge_only(bm_skull, edges=jb_edges)
            for jv in [ele for ele in ret_j["geom"] if isinstance(ele, bmesh.types.BMVert)]:
                jv.co.y += 0.055
            for jf in [ele for ele in ret_j["geom"] if isinstance(ele, bmesh.types.BMFace)]:
                jf.material_index = 1

    bmesh.ops.recalc_face_normals(bm_skull, faces=bm_skull.faces)
    m_skull = bpy.data.meshes.new(f"{prefix}_Head_Mesh")
    bm_skull.to_mesh(m_skull)
    bm_skull.free()
    for p in m_skull.polygons:
        p.use_smooth = True
    skull_obj = bpy.data.objects.new(f"{prefix}_Head", m_skull)
    col.objects.link(skull_obj)
    skull_obj.data.materials.append(mat_face)
    skull_obj.data.materials.append(mat_cavity)
    if parent:
        skull_obj.parent = parent
    skull_obj.location = loc

    # Inner Oral Cavity Back Wall + Upper Carved Teeth Row (merged directly or parented cleanly)
    bm_ut = bmesh.new()
    ret_ob = bmesh.ops.create_cube(bm_ut, size=1.0)
    for v in ret_ob["verts"]:
        v.co.x *= rx * jaw_xn * 2.02
        v.co.y = -ry * 0.50 + v.co.y * 0.03
        v.co.z = rz * (mouth_zn - 0.18) + v.co.z * (rz * 0.44)
    for f in bm_ut.faces:
        f.material_index = 0
    for ti in range(6):
        tx = (-2.5 + ti) * (0.0100 if face_shape == "maiden" else 0.0124)
        ret_t = bmesh.ops.create_cube(bm_ut, size=1.0)
        for v in ret_t["verts"]:
            v.co.x = tx + v.co.x * 0.0095
            v.co.y = -ry * 0.78 + abs(tx) * 0.18 + v.co.y * 0.009
            v.co.z = rz * mouth_zn + 0.006 + v.co.z * 0.011
        for f in bm_ut.faces[-6:]:
            f.material_index = 1
    bmesh.ops.recalc_face_normals(bm_ut, faces=bm_ut.faces)
    m_ut = bpy.data.meshes.new(f"{prefix}_UpperTeeth_Mesh")
    bm_ut.to_mesh(m_ut)
    bm_ut.free()
    ut_obj = bpy.data.objects.new(f"{prefix}_UpperTeeth", m_ut)
    col.objects.link(ut_obj)
    ut_obj.data.materials.append(mat_cavity)
    ut_obj.data.materials.append(mat_teeth)
    ut_obj.parent = skull_obj

    # 2. Articulated Marionette Lower Jaw (`ArticulatedJaw`) — Exact Complementary Partition (Zero Gap When Closed!)
    jaw_pivot = Vector((0.0, -ry * 0.36, rz * (mouth_zn + 0.04)))
    bm_jaw = bmesh.new()
    bmesh.ops.create_uvsphere(bm_jaw, u_segments=72, v_segments=54, radius=1.0)
    u_coords_j = {}
    for v in bm_jaw.verts:
        nx, ny, nz = v.co.x, v.co.y, v.co.z
        u_coords_j[v] = (nx, ny, nz)
        pt = sculpt_displacement(nx * 0.994, ny, nz, rx, ry, rz, hr, face_shape, eye_xn, eye_zn, mouth_zn)
        v.co = pt - jaw_pivot

    uv_j = bm_jaw.loops.layers.uv.new("UVMap")
    del_jf = []
    for f in bm_jaw.faces:
        cnx = sum(u_coords_j[v][0] for v in f.verts) / len(f.verts)
        cny = sum(u_coords_j[v][1] for v in f.verts) / len(f.verts)
        cnz = sum(u_coords_j[v][2] for v in f.verts) / len(f.verts)
        for lp in f.loops:
            lp[uv_j].uv = calc_uv(*u_coords_j[lp.vert])
        if not is_marionette_jaw_face(cnx, cny, cnz):
            del_jf.append(f)

    bmesh.ops.delete(bm_jaw, geom=del_jf, context='FACES')
    jaw_perim = [e for e in bm_jaw.edges if len(e.link_faces) == 1]
    if jaw_perim:
        ret_jb = bmesh.ops.extrude_edge_only(bm_jaw, edges=jaw_perim)
        for ev in [ele for ele in ret_jb["geom"] if isinstance(ele, bmesh.types.BMVert)]:
            ev.co.y += 0.045
        for ef in [ele for ele in ret_jb["geom"] if isinstance(ele, bmesh.types.BMFace)]:
            ef.material_index = 1

    for ti in range(6):
        tx = (-2.5 + ti) * (0.0098 if face_shape == "maiden" else 0.0120)
        ret_lt = bmesh.ops.create_cube(bm_jaw, size=1.0)
        for v in ret_lt["verts"]:
            v.co.x = tx + v.co.x * 0.0092
            v.co.y = (-ry * 0.79 + abs(tx) * 0.18 + v.co.y * 0.009) - jaw_pivot.y
            v.co.z = (rz * mouth_zn - 0.008 + v.co.z * 0.010) - jaw_pivot.z
        for f in bm_jaw.faces[-6:]:
            f.material_index = 2

    bmesh.ops.recalc_face_normals(bm_jaw, faces=bm_jaw.faces)
    m_jaw = bpy.data.meshes.new(f"{prefix}_Jaw_Mesh")
    bm_jaw.to_mesh(m_jaw)
    bm_jaw.free()
    for p in m_jaw.polygons:
        p.use_smooth = True
    jaw_obj = bpy.data.objects.new(f"{prefix}_Jaw", m_jaw)
    col.objects.link(jaw_obj)
    jaw_obj.data.materials.append(mat_face)
    jaw_obj.data.materials.append(oak_mat)
    jaw_obj.data.materials.append(mat_teeth)
    jaw_obj.parent = skull_obj
    jaw_obj.location = jaw_pivot

    # 3. Independent 3D Glossy Eyeballs (`Eye_L`, `Eye_R`)
    eye_objs, eye_pivots = {}, {}
    eye_rad = hr * (0.205 if face_shape == "comic" else 0.188)
    surf_pt = sculpt_displacement(eye_xn, -math.sqrt(max(0.02, 1.0 - eye_xn**2 - eye_zn**2)), eye_zn,
                                  rx, ry, rz, hr, face_shape, eye_xn, eye_zn, mouth_zn)
    eyeball_y = surf_pt.y + eye_rad * 0.77

    for sx, sname in [(-1, "L"), (1, "R")]:
        bm_e = bmesh.new()
        bmesh.ops.create_uvsphere(bm_e, u_segments=26, v_segments=18, radius=eye_rad)
        uv_e = bm_e.loops.layers.uv.new("UVMap")
        for f in bm_e.faces:
            for lp in f.loops:
                vx, vy, vz = lp.vert.co
                if vy < 0:
                    lp[uv_e].uv = (max(0.01, min(0.99, 0.5 + (vx / eye_rad) * 0.48)),
                                   max(0.01, min(0.99, 0.5 + (vz / eye_rad) * 0.48)))
                else:
                    lp[uv_e].uv = (0.04, 0.04)
        bmesh.ops.recalc_face_normals(bm_e, faces=bm_e.faces)
        me = bpy.data.meshes.new(f"{prefix}_Eye_{sname}_Mesh")
        bm_e.to_mesh(me)
        bm_e.free()
        for p in me.polygons:
            p.use_smooth = True
        eo = bpy.data.objects.new(f"{prefix}_Eye_{sname}", me)
        col.objects.link(eo)
        eo.data.materials.append(mat_eye)
        eo.parent = skull_obj
        epiv = Vector((sx * abs(surf_pt.x) * 0.99, eyeball_y, rz * eye_zn))
        eo.location = epiv
        eye_objs[sname] = eo
        eye_pivots[sname] = epiv

    # 4. Expressive 3D Sculpted Brow Plates (`Brow_L`, `Brow_R`) aligned higher along silkworm brow arch!
    brow_objs, brow_pivots = {}, {}
    for sx, sname in [(-1, "L"), (1, "R")]:
        bm_b = bmesh.new()
        segs_b = 8
        rings_b = []
        bpiv = Vector((sx * rx * 0.20, -ry * 0.94, rz * (eye_zn + 0.22)))
        for ib in range(segs_b):
            t = ib / (segs_b - 1)
            nx_b = sx * (0.15 + t * 0.54)
            nz_b = eye_zn + 0.20 + (t ** 1.3) * (0.12 if face_shape == "comic" else 0.22)
            ny_b = -math.sqrt(max(0.04, 1.0 - min(0.92, nx_b**2 + nz_b**2)))
            sp = sculpt_displacement(nx_b, ny_b, nz_b, rx, ry, rz, hr, face_shape, eye_xn, eye_zn, mouth_zn) - bpiv
            th_z = (0.004 if face_shape == "maiden" else 0.007) * (1.0 - t * 0.75) + 0.002 * math.sin(t * math.pi)
            th_y = 0.004 * (1.0 - t * 0.5)
            rings_b.append([
                bm_b.verts.new((sp.x, sp.y - th_y, sp.z + th_z)),
                bm_b.verts.new((sp.x, sp.y + th_y * 0.5, sp.z + th_z)),
                bm_b.verts.new((sp.x, sp.y + th_y * 0.5, sp.z - th_z)),
                bm_b.verts.new((sp.x, sp.y - th_y, sp.z - th_z)),
            ])
        for k in range(segs_b - 1):
            r0, r1 = rings_b[k], rings_b[k + 1]
            for i in range(4):
                ni = (i + 1) % 4
                bm_b.faces.new((r0[i], r0[ni], r1[ni], r1[i]))
        bm_b.faces.new(list(reversed(rings_b[0])))
        bm_b.faces.new(rings_b[-1])
        bmesh.ops.recalc_face_normals(bm_b, faces=bm_b.faces)
        mb = bpy.data.meshes.new(f"{prefix}_Brow_{sname}_Mesh")
        bm_b.to_mesh(mb)
        bm_b.free()
        for p in mb.polygons:
            p.use_smooth = True
        bo = bpy.data.objects.new(f"{prefix}_Brow_{sname}", mb)
        col.objects.link(bo)
        bo.data.materials.append(mat_brow)
        bo.parent = skull_obj
        bo.location = bpiv
        brow_objs[sname] = bo
        brow_pivots[sname] = bpiv

    # 5. Anatomical Carved Wooden Ears (`Ear_L`, `Ear_R`)
    for sx, sname in [(-1, "L"), (1, "R")]:
        bm_ear = bmesh.new()
        ear_stations = [
            (0.0,   0.000, -0.032, 0.010, 0.013),
            (0.004, 0.002, -0.012, 0.013, 0.020),
            (0.007, 0.004,  0.010, 0.015, 0.024),
            (0.003, 0.002,  0.028, 0.011, 0.017),
        ]
        er_rings = []
        for cx_e, cy_e, cz_e, rx_e, ry_e in ear_stations:
            rv = []
            for i in range(14):
                a = 2.0 * math.pi * i / 14
                rv.append(bm_ear.verts.new((sx * cx_e + rx_e * math.cos(a), cy_e + ry_e * math.sin(a), cz_e)))
            er_rings.append(rv)
        for k in range(len(er_rings) - 1):
            r0, r1 = er_rings[k], er_rings[k + 1]
            for i in range(14):
                ni = (i + 1) % 14
                bm_ear.faces.new((r0[i], r0[ni], r1[ni], r1[i]))
        bm_ear.faces.new(list(reversed(er_rings[0])))
        bm_ear.faces.new(er_rings[-1])
        bmesh.ops.recalc_face_normals(bm_ear, faces=bm_ear.faces)
        me_ear = bpy.data.meshes.new(f"{prefix}_Ear_{sname}_Mesh")
        bm_ear.to_mesh(me_ear)
        bm_ear.free()
        for p in me_ear.polygons:
            p.use_smooth = True
        eo_ear = bpy.data.objects.new(f"{prefix}_Ear_{sname}", me_ear)
        col.objects.link(eo_ear)
        eo_ear.data.materials.append(oak_mat)
        eo_ear.parent = skull_obj
        eo_ear.location = (sx * rx * 0.94, 0.02, -0.01)
        eo_ear.rotation_euler = (0, sx * 0.14, -sx * 0.10)

    return {
        "skull": skull_obj,
        "upper_teeth": ut_obj,
        "jaw": jaw_obj,
        "jaw_pivot": jaw_pivot,
        "eyes": eye_objs,
        "eye_pivots": eye_pivots,
        "brows": brow_objs,
        "brow_pivots": brow_pivots,
    }
