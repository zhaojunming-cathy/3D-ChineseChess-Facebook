import os
import math
import bpy
import bmesh
from mathutils import Vector, Euler

TEX_DIR = "/Users/zhaojunming/AntigravityWorkspace/Normal/xiangqi_3d/textures"

def ensure_collection(name, parent=None):
    if name in bpy.data.collections:
        col = bpy.data.collections[name]
    else:
        col = bpy.data.collections.new(name)
        if parent is None:
            bpy.context.scene.collection.children.link(col)
        else:
            parent.children.link(col)
    return col

def clear_default_objects():
    # Safely remove default Cube, keep or reset Camera/Lights cleanly without read_factory_settings()
    for obj_name in list(bpy.data.objects.keys()):
        obj = bpy.data.objects[obj_name]
        bpy.data.objects.remove(obj, do_unlink=True)
    for col in list(bpy.data.collections):
        if col.name != "Collection":
            bpy.data.collections.remove(col)

def srgb_to_lin(rgb):
    def conv(c):
        return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
    return tuple(conv(c) for c in rgb)

def make_pbr_mat(name, base_color, roughness=0.5, metallic=0.0, coat=0.0, emission=None, emission_strength=0.0, tex_path=None, alpha=1.0):
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links
    nodes.clear()

    out = nodes.new("ShaderNodeOutputMaterial")
    out.location = (400, 0)
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (80, 0)
    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    lin_col = srgb_to_lin(base_color)
    bsdf.inputs["Base Color"].default_value = (*lin_col, 1.0)
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = coat
    elif "Clearcoat" in bsdf.inputs:
        bsdf.inputs["Clearcoat"].default_value = coat

    if alpha < 1.0:
        bsdf.inputs["Alpha"].default_value = alpha
        if hasattr(mat, "blend_method"):
            mat.blend_method = "BLEND"

    if emission is not None and emission_strength > 0:
        if "Emission Color" in bsdf.inputs:
            bsdf.inputs["Emission Color"].default_value = (*emission, 1.0)
            bsdf.inputs["Emission Strength"].default_value = emission_strength
        elif "Emission" in bsdf.inputs:
            bsdf.inputs["Emission"].default_value = (*emission, 1.0)

    if tex_path and os.path.exists(tex_path):
        tex_node = nodes.new("ShaderNodeTexImage")
        tex_node.location = (-260, 0)
        img_name = os.path.basename(tex_path)
        img = bpy.data.images.get(img_name)
        if img is None:
            img = bpy.data.images.load(tex_path)
        else:
            img.filepath = tex_path
            img.reload()
        img.pack()
        tex_node.image = img
        links.new(tex_node.outputs["Color"], bsdf.inputs["Base Color"])

    return mat

def create_mesh_object(name, bm, collection, material=None, shade_smooth=False):
    mesh = bpy.data.meshes.new(name + "_Mesh")
    bm.to_mesh(mesh)
    bm.free()
    if shade_smooth:
        for poly in mesh.polygons:
            poly.use_smooth = True
    obj = bpy.data.objects.new(name, mesh)
    collection.objects.link(obj)
    if material:
        obj.data.materials.append(material)
    return obj

def build_gear_bmesh(teeth=14, r_inner=0.26, r_root=0.36, r_tip=0.45, thickness=0.10):
    bm = bmesh.new()
    # Create toothed outer ring + inner hub hole
    n_seg = teeth * 4
    verts_top = []
    verts_bot = []
    hole_top = []
    hole_bot = []
    r_hole = r_inner * 0.45

    for i in range(n_seg):
        ang = (2.0 * math.pi * i) / n_seg
        phase = i % 4
        # 0,1 = tooth tip (slightly tapered), 2,3 = tooth valley
        if phase in (0, 1):
            ang_adj = ang + (0.018 if phase == 0 else -0.018)
            r = r_tip
        else:
            ang_adj = ang
            r = r_root
        x, y = r * math.cos(ang_adj), r * math.sin(ang_adj)
        verts_top.append(bm.verts.new((x, y, thickness * 0.5)))
        verts_bot.append(bm.verts.new((x, y, -thickness * 0.5)))

        hx, hy = r_hole * math.cos(ang), r_hole * math.sin(ang)
        hole_top.append(bm.verts.new((hx, hy, thickness * 0.65)))
        hole_bot.append(bm.verts.new((hx, hy, -thickness * 0.65)))

    for i in range(n_seg):
        nxt = (i + 1) % n_seg
        # Outer rim face
        bm.faces.new((verts_bot[i], verts_bot[nxt], verts_top[nxt], verts_top[i]))
        # Top & bottom annulus quads
        bm.faces.new((hole_top[i], hole_top[nxt], verts_top[nxt], verts_top[i]))
        bm.faces.new((verts_bot[i], verts_bot[nxt], hole_bot[nxt], hole_bot[i]))
        # Inner axle hole wall
        bm.faces.new((hole_top[i], hole_bot[i], hole_bot[nxt], hole_top[nxt]))

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm

def build_half_board_slab(name, y_min, y_max, grid_y_start, grid_y_end, is_red, mat_board, mat_side, col):
    """
    Creates a chamfered wooden half-board slab from X in [-4.55, +4.55], Y in [y_min, y_max], Z in [-0.36, 0.0],
    with exact planar UV mapping on the top surface so grid intersections align to sub-millimeter precision!
    Texture grid math:
      W=1600, H=900; x0=120..1480 -> X=-4.0..+4.0; y0=110..790 (in PIL top-down, so V_blender = 1 - y_pil/900)
    """
    bm = bmesh.new()
    x0, x1 = -4.55, 4.55
    z_bot, z_top = -0.36, 0.0
    bev = 0.04

    # Bottom 4 verts
    b0 = bm.verts.new((x0, y_min, z_bot))
    b1 = bm.verts.new((x1, y_min, z_bot))
    b2 = bm.verts.new((x1, y_max, z_bot))
    b3 = bm.verts.new((x0, y_max, z_bot))
    # Mid-shoulder 4 verts
    m0 = bm.verts.new((x0, y_min, z_top - bev))
    m1 = bm.verts.new((x1, y_min, z_top - bev))
    m2 = bm.verts.new((x1, y_max, z_top - bev))
    m3 = bm.verts.new((x0, y_max, z_top - bev))
    # Top 4 verts (slightly inset for clean wood chamfer)
    t0 = bm.verts.new((x0 + bev, y_min + bev, z_top))
    t1 = bm.verts.new((x1 - bev, y_min + bev, z_top))
    t2 = bm.verts.new((x1 - bev, y_max - bev, z_top))
    t3 = bm.verts.new((x0 + bev, y_max - bev, z_top))

    f_top = bm.faces.new((t0, t1, t2, t3))
    f_top.material_index = 0

    side_faces = [
        bm.faces.new((b3, b2, b1, b0)),
        bm.faces.new((b0, b1, m1, m0)),
        bm.faces.new((b1, b2, m2, m1)),
        bm.faces.new((b2, b3, m3, m2)),
        bm.faces.new((b3, b0, m0, m3)),
        bm.faces.new((m0, m1, t1, t0)),
        bm.faces.new((m1, m2, t2, t1)),
        bm.faces.new((m2, m3, t3, t2)),
        bm.faces.new((m3, m0, t0, t3)),
    ]
    for sf in side_faces:
        sf.material_index = 1

    uv_layer = bm.loops.layers.uv.new("UVMap")
    # In PIL: x_pil(X) = 120 + (X - (-4.0)) / 8.0 * 1360 -> u = x_pil / 1600
    # For Red half: PIL row 0 (y_pil=110) is river edge (Y = -0.75 = grid_y_end), PIL row 4 (y_pil=790) is outer edge (Y = -4.75 = grid_y_start)
    # Wait: in Blender V=1 is top of image (y_pil=0), V=0 is bottom of image (y_pil=900)!
    # Let's check generate_textures.py:
    #   Red half: pr0=2, pr1=4 -> palace is at y_pil = 110 + 2*170 .. 110 + 4*170 (bottom of image, near V=0)!
    #   And Red outer back rank (row 0 in Xiangqi, Y = -4.75) has the palace! So Y = -4.75 MUST map to PIL row 4 (y_pil=790 -> V = 1 - 790/900),
    #   and Red riverbank (row 4 in Xiangqi, Y = -0.75) maps to PIL row 0 (y_pil=110 -> V = 1 - 110/900)!
    #   Black half: pr0=0, pr1=2 -> palace is at y_pil = 110 .. 110 + 2*170 (top of image, near V=1)!
    #   And Black outer back rank (row 9 in Xiangqi, Y = +4.75) has the palace! So Y = +4.75 maps to PIL row 0 (y_pil=110 -> V = 1 - 110/900),
    #   and Black riverbank (row 5 in Xiangqi, Y = +0.75) maps to PIL row 4 (y_pil=790 -> V = 1 - 790/900)!
    # Notice BOTH formulas simplify identically to:
    #   If is_red: y_pil(Y) = 110 + ((-0.75 - Y) / 4.0) * 680
    #   If black:  y_pil(Y) = 110 + ((+4.75 - Y) / 4.0) * 680
    for face in bm.faces:
        for loop in face.loops:
            vx, vy, vz = loop.vert.co
            u = (120.0 + ((vx + 4.0) / 8.0) * 1360.0) / 1600.0
            if is_red:
                y_pil = 110.0 + ((-0.75 - vy) / 4.0) * 680.0
            else:
                y_pil = 110.0 + ((4.75 - vy) / 4.0) * 680.0
            v = 1.0 - (y_pil / 900.0)
            loop[uv_layer].uv = (u, v)

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    obj = create_mesh_object(name, bm, col, material=mat_board, shade_smooth=False)
    obj.data.materials.append(mat_side)
    return obj

def add_box(name, center, size, col, mat, bevel=0.025):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co.x *= size[0]
        v.co.y *= size[1]
        v.co.z *= size[2]
    if bevel > 0:
        bmesh.ops.bevel(bm, geom=list(bm.edges), offset=bevel, segments=2, affect='EDGES')
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    obj = create_mesh_object(name, bm, col, material=mat, shade_smooth=False)
    obj.location = center
    return obj

def build_arched_bridge(name, x_pos, col, mat_wood, mat_brass):
    """Builds a charming miniature arched wooden bridge across the Chu River canyon (Y from -0.62 to +0.62)."""
    bm = bmesh.new()
    n_steps = 10
    w_half = 0.34
    deck_thick = 0.06
    verts_l_top, verts_r_top, verts_l_bot, verts_r_bot = [], [], [], []
    for i in range(n_steps + 1):
        t = i / n_steps
        y = -0.60 + t * 1.20
        arch_z = 0.16 * math.sin(t * math.pi) - 0.01
        verts_l_top.append(bm.verts.new((-w_half, y, arch_z)))
        verts_r_top.append(bm.verts.new((w_half, y, arch_z)))
        verts_l_bot.append(bm.verts.new((-w_half, y, arch_z - deck_thick)))
        verts_r_bot.append(bm.verts.new((w_half, y, arch_z - deck_thick)))

    for i in range(n_steps):
        bm.faces.new((verts_l_top[i], verts_r_top[i], verts_r_top[i + 1], verts_l_top[i + 1]))
        bm.faces.new((verts_r_bot[i], verts_l_bot[i], verts_l_bot[i + 1], verts_r_bot[i + 1]))
        bm.faces.new((verts_l_bot[i], verts_l_top[i], verts_l_top[i + 1], verts_l_bot[i + 1]))
        bm.faces.new((verts_r_top[i], verts_r_bot[i], verts_r_bot[i + 1], verts_r_top[i + 1]))

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bridge = create_mesh_object(name, bm, col, material=mat_wood)
    bridge.location = (x_pos, 0.0, 0.0)

    # Add 4 tiny brass corner posts on bridge
    for sx in (-1, 1):
        for sy in (-0.48, 0.0, 0.48):
            t = (sy + 0.60) / 1.20
            az = 0.16 * math.sin(t * math.pi) + 0.09
            post = add_box(f"{name}_Post_{sx}_{sy:.1f}", (sx * 0.31, sy, az), (0.06, 0.06, 0.18), col, mat_brass, bevel=0.01)
            post.parent = bridge
    return bridge

def build_corner_turret(name, pos, col, mat_walnut, mat_oak, mat_brass, mat_lantern):
    """Builds a carved wooden mechanical stage corner turret with a warm hanging lantern."""
    root = add_box(name, (pos[0], pos[1], -0.15), (0.78, 0.78, 0.86), col, mat_walnut, bevel=0.03)
    cap = add_box(f"{name}_Cap", (0, 0, 0.48), (0.88, 0.88, 0.12), col, mat_oak, bevel=0.02)
    cap.parent = root
    roof = add_box(f"{name}_Roof", (0, 0, 0.64), (0.62, 0.62, 0.22), col, mat_walnut, bevel=0.03)
    roof.parent = root
    finial = add_box(f"{name}_Finial", (0, 0, 0.82), (0.16, 0.16, 0.18), col, mat_brass, bevel=0.02)
    finial.parent = root

    # Hanging lantern Arm pointing slightly inward toward board center
    sx = -1.0 if pos[0] > 0 else 1.0
    sy = -1.0 if pos[1] > 0 else 1.0
    arm = add_box(f"{name}_Arm", (sx * 0.32, sy * 0.32, 0.72), (0.48, 0.07, 0.07), col, mat_oak, bevel=0.01)
    arm.rotation_euler = (0, 0, math.atan2(sy, sx))
    arm.parent = root

    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=14, v_segments=10, radius=0.14)
    for v in bm.verts:
        v.co.z *= 1.25
    lantern = create_mesh_object(f"{name}_Lantern", bm, col, material=mat_lantern, shade_smooth=True)
    lantern.location = (sx * 0.48, sy * 0.48, 0.50)
    lantern.parent = root
    return root

def build_mechanical_stage():
    stage_col = ensure_collection("Stage_Diorama")

    mat_board_red = make_pbr_mat("Mat_Board_Red", (0.66, 0.48, 0.29), roughness=0.58, coat=0.15,
                                 tex_path=os.path.join(TEX_DIR, "board_half_red.png"))
    mat_board_black = make_pbr_mat("Mat_Board_Black", (0.66, 0.48, 0.29), roughness=0.58, coat=0.15,
                                   tex_path=os.path.join(TEX_DIR, "board_half_black.png"))
    mat_oak = make_pbr_mat("Mat_CarvedOak", (0.58, 0.39, 0.21), roughness=0.62)
    mat_walnut = make_pbr_mat("Mat_DarkWalnut", (0.24, 0.14, 0.08), roughness=0.55, coat=0.2)
    mat_brass = make_pbr_mat("Mat_BrassGear", (0.78, 0.58, 0.24), roughness=0.32, metallic=0.88)
    mat_river = make_pbr_mat("Mat_ChuRiverWater", (0.14, 0.54, 0.56), roughness=0.14, coat=0.8,
                             emission=(0.06, 0.28, 0.30), emission_strength=0.35)
    mat_lantern = make_pbr_mat("Mat_WarmLantern", (1.0, 0.68, 0.25), roughness=0.3,
                               emission=(1.0, 0.62, 0.18), emission_strength=3.2)

    # 1. Red & Black Half-Board Slabs (Grid Y: Red -4.75..-0.75, Black +0.75..+4.75; River canyon Y: -0.45..+0.45)
    build_half_board_slab("Board_Half_Red", -5.25, -0.42, -4.75, -0.75, True, mat_board_red, mat_oak, stage_col)
    build_half_board_slab("Board_Half_Black", 0.42, 5.25, 0.75, 4.75, False, mat_board_black, mat_oak, stage_col)

    # 2. Sunken Base Chassis & Glowing Jade Chu River Bed
    add_box("Stage_UnderChassis", (0, 0, -0.56), (9.60, 10.90, 0.44), stage_col, mat_walnut, bevel=0.04)
    add_box("Chu_River_Stream", (0, 0, -0.24), (9.10, 0.90, 0.16), stage_col, mat_river, bevel=0.02)

    # Mechanical wooden wave slats inside Chu River gorge
    for i, wx in enumerate([-3.5, -2.8, -1.1, -0.35, 0.35, 1.1, 2.8, 3.5]):
        slat = add_box(f"River_WaveSlat_{i}", (wx, 0.08 * ((i % 2) * 2 - 1), -0.17), (0.46, 0.10, 0.05), stage_col, mat_river, bevel=0.015)
        slat.rotation_euler = (0, 0.08 * ((i % 2) * 2 - 1), 0.12)

    # 3. Two Arched Bridges across Chu River at col 2 (X=-2.0) and col 6 (X=+2.0)
    build_arched_bridge("Bridge_West", -2.0, stage_col, mat_oak, mat_brass)
    build_arched_bridge("Bridge_East", 2.0, stage_col, mat_oak, mat_brass)

    # 4. Outer Walnut Frame Rails with Gear Recess Channels
    add_box("Frame_Rail_South", (0, -5.46, -0.26), (9.40, 0.42, 0.76), stage_col, mat_walnut, bevel=0.03)
    add_box("Frame_Rail_North", (0, 5.46, -0.26), (9.40, 0.42, 0.76), stage_col, mat_walnut, bevel=0.03)
    add_box("Frame_Rail_West", (-4.76, 0, -0.26), (0.42, 10.60, 0.76), stage_col, mat_walnut, bevel=0.03)
    add_box("Frame_Rail_East", (4.76, 0, -0.26), (0.42, 10.60, 0.76), stage_col, mat_walnut, bevel=0.03)

    # 5. Interlocking Brass Mechanical Gears mounted along all 4 outer sides!
    gear_specs = [
        # South & North front/back visible gear trains
        ("Gear_S1", (-3.1, -5.70, -0.30), (math.pi / 2, 0, 0), 14, 0.42),
        ("Gear_S2", (-2.28, -5.70, -0.30), (math.pi / 2, 0.22, 0), 12, 0.36),
        ("Gear_S3", (2.28, -5.70, -0.30), (math.pi / 2, 0.15, 0), 12, 0.36),
        ("Gear_S4", (3.1, -5.70, -0.30), (math.pi / 2, 0, 0), 14, 0.42),
        ("Gear_N1", (-3.1, 5.70, -0.30), (math.pi / 2, 0, 0), 14, 0.42),
        ("Gear_N2", (3.1, 5.70, -0.30), (math.pi / 2, 0, 0), 14, 0.42),
        # West & East side gear trains
        ("Gear_W1", (-5.00, -3.2, -0.30), (math.pi / 2, 0, math.pi / 2), 14, 0.42),
        ("Gear_W2", (-5.00, -2.35, -0.30), (math.pi / 2, 0.2, math.pi / 2), 12, 0.36),
        ("Gear_W3", (-5.00, 0.0, -0.30), (math.pi / 2, 0.1, math.pi / 2), 16, 0.48),
        ("Gear_W4", (-5.00, 2.35, -0.30), (math.pi / 2, 0.2, math.pi / 2), 12, 0.36),
        ("Gear_W5", (-5.00, 3.2, -0.30), (math.pi / 2, 0, math.pi / 2), 14, 0.42),
        ("Gear_E1", (5.00, -3.2, -0.30), (math.pi / 2, 0, math.pi / 2), 14, 0.42),
        ("Gear_E2", (5.00, -2.35, -0.30), (math.pi / 2, 0.2, math.pi / 2), 12, 0.36),
        ("Gear_E3", (5.00, 0.0, -0.30), (math.pi / 2, 0.1, math.pi / 2), 16, 0.48),
        ("Gear_E4", (5.00, 2.35, -0.30), (math.pi / 2, 0.2, math.pi / 2), 12, 0.36),
        ("Gear_E5", (5.00, 3.2, -0.30), (math.pi / 2, 0, math.pi / 2), 14, 0.42),
    ]
    for gname, gpos, grot, teeth, r_tip in gear_specs:
        gbm = build_gear_bmesh(teeth=teeth, r_inner=r_tip * 0.55, r_root=r_tip * 0.80, r_tip=r_tip, thickness=0.11)
        gobj = create_mesh_object(gname, gbm, stage_col, material=mat_brass)
        gobj.location = gpos
        gobj.rotation_euler = grot

    # 6. 4 Corner Mechanical Watchtower Turrets with glowing warm stage lanterns
    for cname, cx, cy in [
        ("Turret_SW", -4.85, -5.50),
        ("Turret_SE", 4.85, -5.50),
        ("Turret_NW", -4.85, 5.50),
        ("Turret_NE", 4.85, 5.50),
    ]:
        build_corner_turret(cname, (cx, cy), stage_col, mat_walnut, mat_oak, mat_brass, mat_lantern)

    return stage_col
