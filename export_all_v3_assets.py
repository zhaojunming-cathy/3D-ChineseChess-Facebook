import os
import math
import bpy
from mathutils import Vector

import kitbash_library_v2
import class_gear_and_horse_v2
import stage_builder_v2
import v3_head_sculptor
import v3_rig_and_animation_builder

BASE_DIR = "/Users/zhaojunming/AntigravityWorkspace/Normal/xiangqi_3d"
MODELS_DIR = os.path.join(BASE_DIR, "models")
UNITS_DIR = os.path.join(MODELS_DIR, "units")
RENDERS_DIR = os.path.join(BASE_DIR, "renders")
BLEND_DIR = os.path.join(BASE_DIR, "blend")

for d in (MODELS_DIR, UNITS_DIR, RENDERS_DIR, BLEND_DIR):
    os.makedirs(d, exist_ok=True)

def select_rig_and_children(arm_obj):
    bpy.ops.object.select_all(action='DESELECT')
    arm_obj.select_set(True)
    for ch in arm_obj.children:
        ch.select_set(True)
    bpy.context.view_layer.objects.active = arm_obj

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
        bg.inputs[0].default_value = (0.045, 0.042, 0.052, 1.0)
        bg.inputs[1].default_value = 1.15

    def add_area(name, energy, color, size, loc, target):
        ld = bpy.data.lights.new(name, type='AREA')
        ld.energy, ld.color, ld.size = energy, color, size
        lo = bpy.data.objects.new(name, ld)
        scn.collection.objects.link(lo)
        lo.location = loc
        lo.rotation_euler = (Vector(target) - lo.location).to_track_quat('-Z', 'Y').to_euler()
        return lo

    add_area("Studio_Key",  1050.0, (1.0, 0.95, 0.88), 7.0, (5.0, -9.0, 8.2), (0.0, -0.5, 0.7))
    add_area("Studio_Fill",  480.0, (0.82, 0.90, 1.00), 6.5, (-7.0, -7.0, 5.5), (0.0, -0.5, 0.7))
    add_area("Studio_Rim",   840.0, (1.0, 0.80, 0.50), 7.5, (0.0,  7.5, 6.5), (0.0,  0.0, 0.8))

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

def purge_orphan_actions():
    for act in list(bpy.data.actions):
        if act.users == 0:
            bpy.data.actions.remove(act)

def export_all_v3():
    stage_builder_v2.clear_scene_clean()
    purge_orphan_actions()
    setup_cycles_studio()

    stage_col = stage_builder_v2.build_mechanical_stage_v2()
    mats = kitbash_library_v2.get_kitbash_materials()

    # 1. Export Ornate V3 Stage Diorama GLB
    select_collection_objects(stage_col)
    stage_glb = os.path.join(MODELS_DIR, "stage_diorama.glb")
    bpy.ops.export_scene.gltf(
        filepath=stage_glb,
        export_format='GLB',
        use_selection=True,
        export_yup=True,
        export_apply=True,
    )

    # 2. Build, Rig, Bake 5 Actions & Export ALL 14 Red & Black V3 Unit GLBs!
    roles = ["general", "guard", "minister", "chariot", "cavalry", "cannoneer", "soldier"]
    proto_col = kitbash_library_v2.ensure_collection("V3_Export_Temp")
    exported = []

    for fac in ("red", "black"):
        for r in roles:
            # Remove previous actions so action names inside each GLB are exact ('Idle_Stance', 'Select_Pose', 'Run_Charge', 'Attack_Skill', 'Hit_React')!
            for act in list(bpy.data.actions):
                bpy.data.actions.remove(act)

            bpy.context.scene.frame_set(1)
            rig = v3_rig_and_animation_builder.build_rigged_v3_unit(r, fac, proto_col, mats)
            bpy.context.view_layer.update()
            select_rig_and_children(rig)

            out_glb = os.path.join(UNITS_DIR, f"{fac}_{r}.glb")
            bpy.ops.export_scene.gltf(
                filepath=out_glb,
                export_format='GLB',
                use_selection=True,
                export_yup=True,
                export_animations=True,
                export_animation_mode='NLA_TRACKS',
            )
            exported.append(os.path.basename(out_glb))

            for o in list(proto_col.objects):
                bpy.data.objects.remove(o, do_unlink=True)

    bpy.data.collections.remove(proto_col)

    # 3. Build V3 Showcase Lineup on the Stage for Cycles QA Verification Renders!
    showcase_col = kitbash_library_v2.ensure_collection("V3_Rigged_Showcase")
    lineup_specs = [
        ("general",   "red",   -3.55),
        ("guard",     "red",   -2.50),
        ("minister",  "red",   -1.42),
        ("chariot",   "red",   -0.32),
        ("cavalry",   "black",  0.82),
        ("cannoneer", "black",  1.92),
        ("soldier",   "red",    2.84),
        ("soldier",   "black",  3.62),
    ]
    rigs_by_key = {}
    for role, fac, xpos in lineup_specs:
        rig = v3_rig_and_animation_builder.build_rigged_v3_unit(role, fac, showcase_col, mats)
        rig.location = (xpos, -1.75, 0.0)
        rigs_by_key[(fac, role)] = rig

    bpy.context.scene.frame_set(1)
    r_left  = os.path.join(RENDERS_DIR, "v3_qa_officers_lineup.png")
    r_right = os.path.join(RENDERS_DIR, "v3_qa_specialists_lineup.png")
    render_cam("Cam_V3_Left",  (-1.95, -5.75, 1.48), (-1.95, -1.75, 0.80), 40, r_left)
    render_cam("Cam_V3_Right", ( 2.25, -5.75, 1.50), ( 2.25, -1.75, 0.82), 40, r_right)

    # 4. Macro Benchmark Render: Red General (Closed-Jaw Dignified Stance) vs Black General (Roaring Open-Jaw Lunging Dragon Slash!)
    blk_gen = v3_rig_and_animation_builder.build_rigged_v3_unit("general", "black", showcase_col, mats)
    red_gen = rigs_by_key[("red", "general")]
    red_gen.location = (-0.52, -3.20, 0.0)
    blk_gen.location = ( 0.52, -3.20, 0.0)
    # Activate Black General's Attack_Skill track at strike frame 23!
    for trk in blk_gen.animation_data.nla_tracks:
        if "Attack_Skill" in trk.name and len(trk.strips) > 0:
            blk_gen.animation_data.action = trk.strips[0].action
            if hasattr(blk_gen.animation_data, "action_slot") and hasattr(trk.strips[0], "action_slot"):
                try:
                    blk_gen.animation_data.action_slot = trk.strips[0].action_slot
                except Exception:
                    pass
            break
    bpy.context.scene.frame_set(23)
    r_macro = os.path.join(RENDERS_DIR, "v3_qa_generals_macro.png")
    render_cam("Cam_V3_Macro", (0.0, -5.55, 1.05), (0.0, -3.20, 0.82), 52, r_macro)

    # Reset frame & leave clean showcase scene saved in .blend!
    blk_gen.animation_data.action = None
    bpy.context.scene.frame_set(1)
    red_gen.location = (-3.55, -1.75, 0.0)
    blk_gen.location = (-3.55,  1.75, 0.0)
    blk_gen.rotation_euler = (0, 0, 0)

    r_stage = os.path.join(RENDERS_DIR, "v3_qa_stage_overview.png")
    main_cam = render_cam("Cam_V3_Overview", (-7.8, -10.8, 9.4), (0.0, -0.3, 0.4), 35, r_stage)
    bpy.context.scene.camera = main_cam

    blend_path = os.path.join(BLEND_DIR, "xiangqi_wooden_puppet_stage.blend")
    bpy.ops.wm.save_as_mainfile(filepath=blend_path)

    return {
        "exported_count": len(exported),
        "stage_glb": stage_glb,
        "renders": [r_macro, r_left, r_right, r_stage],
        "blend": blend_path,
    }
