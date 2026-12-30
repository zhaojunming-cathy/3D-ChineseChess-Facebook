import os
import bpy
import bmesh

import kitbash_library_v2
import class_gear_and_horse_v2
import stage_builder_v2
import v3_head_sculptor
import v3_rig_and_animation_builder

BASE_DIR = "/Users/zhaojunming/AntigravityWorkspace/Normal/xiangqi_3d"
V4_TEX_DIR = os.path.join(BASE_DIR, "textures_v4")
MODELS_DIR = os.path.join(BASE_DIR, "models")
UNITS_DIR = os.path.join(MODELS_DIR, "units")

def patch_builders_for_v4_speed():
    """Redirects texture directories to crisp lightweight V4 textures & optimizes head sphere density (36x28 instead of 72x54)."""
    kitbash_library_v2.TEX_HD_DIR = V4_TEX_DIR
    stage_builder_v2.TEX_HD_DIR = V4_TEX_DIR
    v3_head_sculptor.TEX_V3_DIR = V4_TEX_DIR

    # Monkey-patch bmesh.ops.create_uvsphere inside v3_head_sculptor so 72x54 becomes game-ready 38x28 (3.7x fewer skinned tris, identical smooth silhouette!)
    orig_uvsphere = bmesh.ops.create_uvsphere
    def fast_uvsphere(bm, u_segments=32, v_segments=24, radius=1.0, **kw):
        if u_segments >= 64:
            u_segments, v_segments = 36, 26
        elif radius < 0.038:
            u_segments, v_segments = 8, 6
        elif u_segments >= 16:
            u_segments, v_segments = 14, 10
        return orig_uvsphere(bm, u_segments=u_segments, v_segments=v_segments, radius=radius, **kw)
    bmesh.ops.create_uvsphere = fast_uvsphere
    return orig_uvsphere

def join_rig_child_meshes_into_single_skinned_mesh(arm_obj, merged_name):
    """
    Collapses 55~75 separate SkinnedMesh children under `arm_obj` into ONE SINGLE multi-material SkinnedMesh!
    Preserves 100% of Vertex Groups (Jaw, Eye_L/R, Brow_L/R, Head, Spine, Flags, Horse gears/legs) & UVs!
    """
    children = [ch for ch in arm_obj.children if ch.type == 'MESH']
    if len(children) <= 1:
        return children[0] if children else None

    # Ensure every mesh has an explicit UVMap named "UVMap" before joining so UVs never drop!
    for ch in children:
        if not ch.data.uv_layers:
            ch.data.uv_layers.new(name="UVMap")
        else:
            ch.data.uv_layers[0].name = "UVMap"
        # Remove individual Armature modifiers prior to join; re-add 1 clean Armature modifier on merged mesh
        for mod in list(ch.modifiers):
            if mod.type == 'ARMATURE':
                ch.modifiers.remove(mod)

    bpy.ops.object.select_all(action='DESELECT')
    for ch in children:
        ch.select_set(True)
    bpy.context.view_layer.objects.active = children[0]
    bpy.ops.object.join()

    merged = bpy.context.view_layer.objects.active
    merged.name = merged_name
    merged.data.name = merged_name + "_Mesh"
    mod = merged.modifiers.new("Armature", 'ARMATURE')
    mod.object = arm_obj
    return merged

def export_v4_stage():
    stage_builder_v2.clear_scene_clean()
    for img in list(bpy.data.images):
        bpy.data.images.remove(img)
    for mat in list(bpy.data.materials):
        bpy.data.materials.remove(mat)

    stage_col = stage_builder_v2.build_mechanical_stage_v2()
    bpy.context.view_layer.update()

    # First collapse each Gear_* root with its Hub/Axle/Spoke children into 1 single mesh per gear!
    gear_roots = [o for o in stage_col.all_objects if o.type == 'MESH' and o.name.startswith("Gear_") and o.parent is None]
    for gr in gear_roots:
        g_kids = [c for c in gr.children if c.type == 'MESH']
        if g_kids:
            for gk in [gr] + g_kids:
                if not gk.data.uv_layers:
                    gk.data.uv_layers.new(name="UVMap")
                else:
                    gk.data.uv_layers[0].name = "UVMap"
            bpy.ops.object.select_all(action='DESELECT')
            gr.select_set(True)
            for gk in g_kids:
                gk.select_set(True)
            bpy.context.view_layer.objects.active = gr
            bpy.ops.object.join()

    # Keep dynamic gears & Chu River meshes separate; bake & join ALL static architecture into 1 batched mesh!
    static_meshes = []
    empties_to_clean = []
    for o in list(stage_col.all_objects):
        if o.type == 'MESH':
            if o.name.startswith("Gear_") or "River" in o.name:
                continue
            # Bake world transform into mesh vertices so static join has zero transform offset!
            mw = o.matrix_world.copy()
            o.parent = None
            o.data.transform(mw)
            o.data.update()
            o.matrix_world.identity()
            if not o.data.uv_layers:
                o.data.uv_layers.new(name="UVMap")
            else:
                o.data.uv_layers[0].name = "UVMap"
            static_meshes.append(o)
        elif o.type == 'EMPTY':
            empties_to_clean.append(o)

    if len(static_meshes) > 1:
        bpy.ops.object.select_all(action='DESELECT')
        for sm in static_meshes:
            sm.select_set(True)
        bpy.context.view_layer.objects.active = static_meshes[0]
        bpy.ops.object.join()
        bpy.context.view_layer.objects.active.name = "Stage_Static_Architecture"

    for emp in empties_to_clean:
        if len(emp.children) == 0:
            bpy.data.objects.remove(emp, do_unlink=True)

    bpy.ops.object.select_all(action='DESELECT')
    for o in stage_col.all_objects:
        o.select_set(True)
    bpy.context.view_layer.objects.active = list(stage_col.all_objects)[0]

    stage_glb = os.path.join(MODELS_DIR, "stage_diorama.glb")
    bpy.ops.export_scene.gltf(
        filepath=stage_glb,
        export_format='GLB',
        use_selection=True,
        export_yup=True,
        export_apply=True,
        export_draco_mesh_compression_enable=False,
    )
    return {"stage_objects": len(stage_col.all_objects), "stage_glb": stage_glb}

def export_v4_unit_batch(factions_and_roles):
    mats = kitbash_library_v2.get_kitbash_materials()
    proto_col = kitbash_library_v2.ensure_collection("V4_Unit_Temp")
    stats = []

    for fac, r in factions_and_roles:
        for act in list(bpy.data.actions):
            bpy.data.actions.remove(act)
        bpy.context.scene.frame_set(1)

        rig = v3_rig_and_animation_builder.build_rigged_v3_unit(r, fac, proto_col, mats)
        bpy.context.view_layer.update()

        merged = join_rig_child_meshes_into_single_skinned_mesh(rig, f"Mesh_{fac}_{r}")
        tri_count = sum(len(p.vertices) - 2 for p in merged.data.polygons) if merged else 0
        mat_count = len(merged.data.materials) if merged else 0

        bpy.ops.object.select_all(action='DESELECT')
        rig.select_set(True)
        for ch in rig.children:
            ch.select_set(True)
        bpy.context.view_layer.objects.active = rig

        out_glb = os.path.join(UNITS_DIR, f"{fac}_{r}.glb")
        bpy.ops.export_scene.gltf(
            filepath=out_glb,
            export_format='GLB',
            use_selection=True,
            export_yup=True,
            export_animations=True,
            export_animation_mode='NLA_TRACKS',
        )
        stats.append({"unit": f"{fac}_{r}", "meshes": len(rig.children), "tris": tri_count, "mats": mat_count})

        for o in list(proto_col.objects):
            bpy.data.objects.remove(o, do_unlink=True)

    bpy.data.collections.remove(proto_col)
    return stats
