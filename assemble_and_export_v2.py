import os
import math
import bpy
from mathutils import Vector

import kitbash_library_v2
import class_gear_and_horse_v2
import stage_builder_v2

BASE_DIR = "/Users/zhaojunming/AntigravityWorkspace/Normal/xiangqi_3d"
MODELS_DIR = os.path.join(BASE_DIR, "models")
UNITS_DIR = os.path.join(MODELS_DIR, "units")
RENDERS_DIR = os.path.join(BASE_DIR, "renders")
BLEND_DIR = os.path.join(BASE_DIR, "blend")

for d in (MODELS_DIR, UNITS_DIR, RENDERS_DIR, BLEND_DIR):
    os.makedirs(d, exist_ok=True)

def grid_to_xy(col, row):
    x = (col - 4) * 1.0
    y = (-4.75 + row * 1.0) if row <= 4 else (0.75 + (row - 5) * 1.0)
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

def setup_cycles_studio():
    scn = bpy.context.scene
    scn.render.engine = 'CYCLES'
    try:
        prefs = bpy.context.preferences.addons['cycles'].preferences
        for dev_type in ('METAL', 'CUDA', 'OPTIX'):
            try:
                prefs.compute_device_type = dev_type
                prefs.get_devices()
                for d in prefs.devices:
                    d.use = True
                scn.cycles.device = 'GPU'
                break
            except Exception:
                continue
    except Exception:
        pass

    scn.cycles.samples = 32
    scn.cycles.use_denoising = True
    scn.render.resolution_x = 1600
    scn.render.resolution_y = 900

    if not scn.world:
        scn.world = bpy.data.worlds.new("World")
    scn.world.use_nodes = True
    bg = scn.world.node_tree.nodes.get("Background")
    if bg:
        bg.inputs[0].default_value = (0.048, 0.046, 0.056, 1.0)
        bg.inputs[1].default_value = 1.15

    def add_area(name, energy, color, size, loc, target):
        ld = bpy.data.lights.new(name, type='AREA')
        ld.energy = energy
        ld.color = color
        ld.size = size
        lo = bpy.data.objects.new(name, ld)
        scn.collection.objects.link(lo)
        lo.location = loc
        lo.rotation_euler = (Vector(target) - lo.location).to_track_quat('-Z', 'Y').to_euler()
        return lo

    add_area("Studio_Key",  1050.0, (1.0, 0.95, 0.88), 7.0, (5.0, -9.0, 8.2), (0.0, -0.5, 0.6))
    add_area("Studio_Fill",  460.0, (0.82, 0.90, 1.00), 6.5, (-7.0, -7.0, 5.5), (0.0, -0.5, 0.6))
    add_area("Studio_Rim",   820.0, (1.0, 0.80, 0.50), 7.5, (0.0,  7.5, 6.5), (0.0,  0.0, 0.8))

def render_cam(cname, loc, target, lens, filepath):
    scn = bpy.context.scene
    cd = bpy.data.cameras.get(cname) or bpy.data.cameras.new(cname)
    cd.lens = lens
    co = bpy.data.objects.get(cname) or bpy.data.objects.new(cname, cd)
    if co.name not in scn.collection.objects:
        scn.collection.objects.link(co)
    co.location = loc
    co.rotation_euler = (Vector(target) - co.location).to_track_quat('-Z', 'Y').to_euler()
    scn.camera = co
    scn.render.filepath = filepath
    bpy.ops.render.render(write_still=True)
    return co

def run_v2_pipeline():
    stage_builder_v2.clear_scene_clean()
    setup_cycles_studio()
    stage_col = stage_builder_v2.build_mechanical_stage_v2()
    mats = kitbash_library_v2.get_kitbash_materials()

    # 1. Export Stage V2 GLB
    select_collection_objects(stage_col)
    stage_glb = os.path.join(MODELS_DIR, "stage_diorama.glb")
    bpy.ops.export_scene.gltf(filepath=stage_glb, export_format='GLB', use_selection=True, export_yup=True, export_apply=True)

    # 2. Export all 14 V2 High-Craft Unit GLBs (with normal maps & hierarchy intact!)
    proto_col = kitbash_library_v2.ensure_collection("Temp_Proto_V2")
    roles = ["general", "guard", "minister", "chariot", "cavalry", "cannoneer", "soldier"]
    for fac in ("red", "black"):
        for r in roles:
            p = class_gear_and_horse_v2.build_puppet_v2(r, fac, proto_col, mats, location=(0, 0, 0), facing_north=False)
            bpy.context.view_layer.update()
            select_hierarchy(p)
            bpy.ops.export_scene.gltf(
                filepath=os.path.join(UNITS_DIR, f"{fac}_{r}.glb"),
                export_format='GLB',
                use_selection=True,
                export_yup=True,
                export_apply=False,
            )
            for o in list(proto_col.objects):
                bpy.data.objects.remove(o, do_unlink=True)
    bpy.data.collections.remove(proto_col)

    # 3. Render Final Polished Cycles 7-Class Roster & Close-ups!
    roster_col = kitbash_library_v2.ensure_collection("Temp_Roster_V2")
    specs = [
        ("general",   "red",   -3.55),
        ("guard",     "red",   -2.50),
        ("minister",  "red",   -1.42),
        ("chariot",   "red",   -0.32),
        ("cavalry",   "black",  0.82),
        ("cannoneer", "black",  1.92),
        ("soldier",   "red",    2.84),
        ("soldier",   "black",  3.62),
    ]
    for role, fac, xpos in specs:
        class_gear_and_horse_v2.build_puppet_v2(role, fac, roster_col, mats, location=(xpos, -1.75, 0.0), facing_north=False)

    r_roster = os.path.join(RENDERS_DIR, "v2_final_roster.png")
    r_left   = os.path.join(RENDERS_DIR, "v2_final_officers_closeup.png")
    r_right  = os.path.join(RENDERS_DIR, "v2_final_specialists_closeup.png")

    render_cam("Cam_Roster",  (0.05, -9.35, 2.35), (0.05, -1.75, 0.82), 34, r_roster)
    render_cam("Cam_Left4",   (-2.00, -5.85, 1.48), (-2.00, -1.75, 0.78), 40, r_left)
    render_cam("Cam_Right4",  (2.25, -5.85, 1.50), (2.25, -1.75, 0.80), 40, r_right)

    for o in list(roster_col.objects):
        bpy.data.objects.remove(o, do_unlink=True)
    bpy.data.collections.remove(roster_col)

    # 4. Assemble Full 32-Piece V2 Diorama Scene in Blender & Render Overview!
    red_col = kitbash_library_v2.ensure_collection("Army_Red")
    blk_col = kitbash_library_v2.ensure_collection("Army_Black")
    back_rank = ["chariot", "cavalry", "minister", "guard", "general", "guard", "minister", "cavalry", "chariot"]

    for c, role in enumerate(back_rank):
        gx, gy = grid_to_xy(6, 2) if (role == "cavalry" and c == 7) else grid_to_xy(c, 0)
        class_gear_and_horse_v2.build_puppet_v2(role, "red", red_col, mats, location=(gx, gy, 0.0), facing_north=True)
    for c in (1, 4):
        gx, gy = grid_to_xy(c, 2)
        class_gear_and_horse_v2.build_puppet_v2("cannoneer", "red", red_col, mats, location=(gx, gy, 0.0), facing_north=True)
    for c in (0, 2, 4, 6, 8):
        gx, gy = grid_to_xy(c, 4 if c == 4 else 3)
        class_gear_and_horse_v2.build_puppet_v2("soldier", "red", red_col, mats, location=(gx, gy, 0.0), facing_north=True)

    for c, role in enumerate(back_rank):
        gx, gy = grid_to_xy(2 if c == 1 else 6, 7) if (role == "cavalry" and c in (1, 7)) else grid_to_xy(c, 9)
        class_gear_and_horse_v2.build_puppet_v2(role, "black", blk_col, mats, location=(gx, gy, 0.0), facing_north=False)
    for c in (1, 7):
        gx, gy = grid_to_xy(c, 7)
        class_gear_and_horse_v2.build_puppet_v2("cannoneer", "black", blk_col, mats, location=(gx, gy, 0.0), facing_north=False)
    for c in (0, 2, 4, 6, 8):
        gx, gy = grid_to_xy(c, 5 if c == 4 else 6)
        class_gear_and_horse_v2.build_puppet_v2("soldier", "black", blk_col, mats, location=(gx, gy, 0.0), facing_north=False)

    r_overview = os.path.join(RENDERS_DIR, "v2_final_stage_overview.png")
    main_cam = render_cam("Cam_Stage_Overview", (-8.2, -11.2, 9.8), (0.0, -0.1, 0.35), 35, r_overview)
    bpy.context.scene.camera = main_cam

    blend_path = os.path.join(BLEND_DIR, "xiangqi_wooden_puppet_stage.blend")
    bpy.ops.wm.save_as_mainfile(filepath=blend_path)
    return {"blend": blend_path, "renders": [r_roster, r_left, r_right, r_overview]}
