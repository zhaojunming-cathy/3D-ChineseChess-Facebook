import os
import math
import bpy
from mathutils import Vector

import stage_builder
import puppet_builder

BASE_DIR = "/Users/zhaojunming/AntigravityWorkspace/Normal/xiangqi_3d"
MODELS_DIR = os.path.join(BASE_DIR, "models")
UNITS_DIR = os.path.join(MODELS_DIR, "units")
RENDERS_DIR = os.path.join(BASE_DIR, "renders")
BLEND_DIR = os.path.join(BASE_DIR, "blend")

for d in (MODELS_DIR, UNITS_DIR, RENDERS_DIR, BLEND_DIR):
    os.makedirs(d, exist_ok=True)

def grid_to_xy(col, row):
    """Maps Xiangqi grid (col 0..8, row 0..9) to exact 3D stage world (X, Y)."""
    x = (col - 4) * 1.0
    if row <= 4:
        y = -4.75 + row * 1.0
    else:
        y = 0.75 + (row - 5) * 1.0
    return x, y

def select_hierarchy(root_obj):
    bpy.ops.object.select_all(action='DESELECT')
    stack = [root_obj]
    while stack:
        o = stack.pop()
        o.select_set(True)
        stack.extend(o.children)
    bpy.context.view_layer.objects.active = root_obj

def select_collection_objects(col):
    bpy.ops.object.select_all(action='DESELECT')
    first = None
    for o in col.all_objects:
        o.select_set(True)
        if first is None:
            first = o
    if first:
        bpy.context.view_layer.objects.active = first

def setup_lighting_and_world():
    scn = bpy.context.scene
    scn.render.engine = "BLENDER_EEVEE"
    scn.render.resolution_x = 1600
    scn.render.resolution_y = 900

    if not scn.world:
        scn.world = bpy.data.worlds.new("World")
    scn.world.use_nodes = True
    bg = scn.world.node_tree.nodes.get("Background")
    if bg:
        bg.inputs[0].default_value = (0.035, 0.038, 0.048, 1.0)
        bg.inputs[1].default_value = 1.0

    def add_light(name, ltype, energy, color, loc, rot=(0, 0, 0)):
        ld = bpy.data.lights.new(name, type=ltype)
        ld.energy = energy
        ld.color = color
        lo = bpy.data.objects.new(name, ld)
        scn.collection.objects.link(lo)
        lo.location = loc
        lo.rotation_euler = rot
        return lo

    add_light("KeySun", "SUN", 3.8, (1.0, 0.94, 0.85), (5, -8, 10), (math.radians(50), math.radians(14), math.radians(24)))
    add_light("FillSun", "SUN", 1.5, (0.82, 0.90, 1.0), (-6, -6, 6), (math.radians(58), 0, math.radians(-38)))
    add_light("RimSun", "SUN", 2.4, (1.0, 0.78, 0.48), (0, 7, 7), (math.radians(54), 0, math.radians(180)))

    # Warm point lights near the 4 corner stage lanterns!
    for idx, (lx, ly) in enumerate([(-4.35, -5.0), (4.35, -5.0), (-4.35, 5.0), (4.35, 5.0)]):
        pl = add_light(f"LanternGlow_{idx}", "POINT", 45.0, (1.0, 0.62, 0.22), (lx, ly, 0.55))

def point_camera(name, loc, target, lens=38):
    scn = bpy.context.scene
    cam_d = bpy.data.cameras.get(name) or bpy.data.cameras.new(name)
    cam_d.lens = lens
    cam_o = bpy.data.objects.get(name) or bpy.data.objects.new(name, cam_d)
    if cam_o.name not in scn.collection.objects:
        scn.collection.objects.link(cam_o)
    cam_o.location = loc
    direction = Vector(target) - cam_o.location
    cam_o.rotation_euler = direction.to_track_quat('-Z', 'Y').to_euler()
    scn.camera = cam_o
    return cam_o

def run_full_pipeline():
    stage_builder.clear_default_objects()
    setup_lighting_and_world()
    stage_col = stage_builder.build_mechanical_stage()
    mats = puppet_builder.get_shared_materials()

    # 1. Export Stage Diorama GLB
    select_collection_objects(stage_col)
    stage_glb = os.path.join(MODELS_DIR, "stage_diorama.glb")
    bpy.ops.export_scene.gltf(
        filepath=stage_glb,
        export_format='GLB',
        use_selection=True,
        export_yup=True,
        export_apply=True,
    )

    # 2. Export all 14 Red & Black Unit Prototypes at (0, 0, 0)
    proto_col = stage_builder.ensure_collection("Unit_Prototypes_Temp")
    roles = ["general", "guard", "minister", "chariot", "cavalry", "cannoneer", "soldier"]
    exported_units = []
    for fac in ("red", "black"):
        for r in roles:
            p = puppet_builder.build_puppet(r, fac, proto_col, mats, location=(0, 0, 0), facing_north=False)
            bpy.context.view_layer.update()
            select_hierarchy(p)
            out_glb = os.path.join(UNITS_DIR, f"{fac}_{r}.glb")
            bpy.ops.export_scene.gltf(
                filepath=out_glb,
                export_format='GLB',
                use_selection=True,
                export_yup=True,
                export_apply=False,  # Keep node hierarchy & pivots intact for Three.js joint animation & ragdoll!
            )
            exported_units.append(os.path.basename(out_glb))
            # Remove temp prototype
            for o in list(proto_col.objects):
                bpy.data.objects.remove(o, do_unlink=True)
    bpy.data.collections.remove(proto_col)

    # 3. Render Polished 7-Class Roster Showcase (all 8 figures framed cleanly!)
    roster_col = stage_builder.ensure_collection("Roster_Temp")
    lineup_specs = [
        ("general",   "red",   -3.55),
        ("guard",     "red",   -2.50),
        ("minister",  "red",   -1.45),
        ("chariot",   "red",   -0.35),
        ("cavalry",   "black",  0.80),
        ("cannoneer", "black",  1.90),
        ("soldier",   "red",    2.82),
        ("soldier",   "black",  3.62),
    ]
    for role, fac, xpos in lineup_specs:
        puppet_builder.build_puppet(role, fac, roster_col, mats, location=(xpos, -1.75, 0.0), facing_north=False)

    point_camera("Cam_Roster", (0.05, -9.20, 2.55), (0.05, -1.75, 0.85), lens=35)
    roster_img = os.path.join(RENDERS_DIR, "render_roster_final.png")
    bpy.context.scene.render.filepath = roster_img
    bpy.ops.render.render(write_still=True)

    for o in list(roster_col.objects):
        bpy.data.objects.remove(o, do_unlink=True)
    bpy.data.collections.remove(roster_col)

    # 4. Populate Full 32-Piece Xiangqi Battle Formation on the 9x10 Mechanical Stage!
    red_col = stage_builder.ensure_collection("Army_Red")
    blk_col = stage_builder.ensure_collection("Army_Black")

    back_rank_order = ["chariot", "cavalry", "minister", "guard", "general", "guard", "minister", "cavalry", "chariot"]

    # Red Army (rows 0, 2, 3) — with central pawn & right cannon advanced into an active opening clash!
    for c, role in enumerate(back_rank_order):
        if role == "cavalry" and c == 7:
            # 馬二进三 opening move!
            gx, gy = grid_to_xy(6, 2)
        else:
            gx, gy = grid_to_xy(c, 0)
        puppet_builder.build_puppet(role, "red", red_col, mats, location=(gx, gy, 0.0), facing_north=True)

    # Red Cannons: 炮二平五 (central cannon!) & left cannon at (1, 2)
    for c in (1, 4):
        gx, gy = grid_to_xy(c, 2)
        puppet_builder.build_puppet("cannoneer", "red", red_col, mats, location=(gx, gy, 0.0), facing_north=True)

    # Red Soldiers: central pawn crossed river / pushed to (4, 4)!
    for c in (0, 2, 4, 6, 8):
        r = 4 if c == 4 else 3
        gx, gy = grid_to_xy(c, r)
        puppet_builder.build_puppet("soldier", "red", red_col, mats, location=(gx, gy, 0.0), facing_north=True)

    # Black Army (rows 9, 7, 6) — Screen Horses defense (屏风马)!
    for c, role in enumerate(back_rank_order):
        if role == "cavalry" and c in (1, 7):
            target_c = 2 if c == 1 else 6
            gx, gy = grid_to_xy(target_c, 7)
        else:
            gx, gy = grid_to_xy(c, 9)
        puppet_builder.build_puppet(role, "black", blk_col, mats, location=(gx, gy, 0.0), facing_north=False)

    for c in (1, 7):
        gx, gy = grid_to_xy(c, 7)
        puppet_builder.build_puppet("cannoneer", "black", blk_col, mats, location=(gx, gy, 0.0), facing_north=False)

    for c in (0, 2, 4, 6, 8):
        r = 5 if c == 4 else 6
        gx, gy = grid_to_xy(c, r)
        puppet_builder.build_puppet("soldier", "black", blk_col, mats, location=(gx, gy, 0.0), facing_north=False)

    # 5. Render Isometric 45° Diorama Overview & River Confrontation Close-up!
    point_camera("Cam_Diorama_Overview", (-7.8, -10.8, 9.6), (0.0, -0.15, 0.35), lens=36)
    overview_img = os.path.join(RENDERS_DIR, "render_full_battle_diorama.png")
    bpy.context.scene.render.filepath = overview_img
    bpy.ops.render.render(write_still=True)

    point_camera("Cam_River_Action", (-3.8, -5.2, 3.2), (0.4, 0.2, 0.65), lens=42)
    closeup_img = os.path.join(RENDERS_DIR, "render_action_closeup.png")
    bpy.context.scene.render.filepath = closeup_img
    bpy.ops.render.render(write_still=True)

    # Leave active camera as the iconic Diorama Overview and save .blend!
    bpy.context.scene.camera = bpy.data.objects["Cam_Diorama_Overview"]
    blend_path = os.path.join(BLEND_DIR, "xiangqi_wooden_puppet_stage.blend")
    bpy.ops.wm.save_as_mainfile(filepath=blend_path)

    return {
        "blend_file": blend_path,
        "stage_glb": stage_glb,
        "exported_units_count": len(exported_units),
        "renders": [roster_img, overview_img, closeup_img],
    }
