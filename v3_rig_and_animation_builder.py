import os
import math
import bpy
from mathutils import Vector, Euler, Quaternion, Matrix

import kitbash_library_v2
import class_gear_and_horse_v2
import v3_head_sculptor

def collect_hierarchy_meshes(root_obj):
    meshes = []
    empties = []
    stack = [root_obj]
    while stack:
        o = stack.pop()
        if o.type == 'MESH':
            meshes.append(o)
        else:
            empties.append(o)
        stack.extend(list(o.children))
    return meshes, empties

def classify_mesh_to_bone(mesh_obj, role):
    """
    Maps every sculpted sub-mesh of a V3 puppet (and mechanical warhorse for cavalry)
    to its exact controlling bone in our 34-bone (or 44-bone cavalry) Armature!
    Returns either a single bone_name (100% rigid skinning) or ('SMOOTH_CHAIN', [b1, b2, b3], z_min, z_max)
    for flexible billowing banners, pheasant plumes, and long opera beard!
    """
    # Walk up parent names to classify reliably!
    chain_names = []
    cur = mesh_obj
    while cur is not None:
        chain_names.append(cur.name)
        cur = cur.parent
    full_path = "/".join(reversed(chain_names))
    nm = mesh_obj.name

    # 1. Smooth multi-bone flexible cloth/plume parts!
    if "_Banner_L" in full_path and "_Cloth" in nm:
        return ("SMOOTH_Z", ["Flag_L_01", "Flag_L_02", "Flag_L_03"])
    if "_Banner_R" in full_path and "_Cloth" in nm:
        return ("SMOOTH_Z", ["Flag_R_01", "Flag_R_02", "Flag_R_03"])
    if "_Banner_C" in full_path and "_Cloth" in nm:
        return ("SMOOTH_Z", ["Flag_C_01", "Flag_C_02", "Flag_C_03"])
    if "PheasantPlume_L" in nm:
        return ("SMOOTH_Z", ["Head", "Plume_L_01", "Plume_L_02"])
    if "PheasantPlume_R" in nm:
        return ("SMOOTH_Z", ["Head", "Plume_R_01", "Plume_R_02"])
    if "BeardCenter" in nm:
        return ("SMOOTH_Z", ["Jaw", "Beard_01", "Beard_02"])
    if "BeardSide" in nm:
        return ("SMOOTH_Z", ["Head", "Beard_01", "Beard_02"])

    # 2. Rigid Banner poles & finials follow base Flag bone
    if "_Banner_L" in full_path:
        return "Flag_L_01"
    if "_Banner_R" in full_path:
        return "Flag_R_01"
    if "_Banner_C" in full_path:
        return "Flag_C_01"

    # 3. Mechanical Warhorse bones (for Cavalry!)
    if "_MechHorse" in full_path:
        for leg_tag in ("FL", "FR", "BL", "BR"):
            if f"HorseKnee_{leg_tag}" in full_path or f"HorseCannon_{leg_tag}" in nm or f"HorseHoof_{leg_tag}" in nm:
                return f"Horse_Shin_{leg_tag}"
            if f"HorseHip_{leg_tag}" in full_path or f"HorseUpper_{leg_tag}" in nm:
                return f"Horse_Thigh_{leg_tag}"
        if "FlankGearBig_L" in full_path:
            return "Horse_Gear_L"
        if "FlankGearBig_R" in full_path:
            return "Horse_Gear_R"
        if "HorseHeadPivot" in full_path:
            return "Horse_Head"
        if "HorseNeck" in nm or "ManeLock" in nm:
            return "Horse_Neck"
        if "HorseTail" in nm:
            return "Horse_Tail"
        return "Horse_Body"

    # 4. Facial Expression Bones (Articulated Jaw, 3D Eyeballs, 3D Brows, Head!)
    if nm.endswith("_Jaw"):
        return "Jaw"
    if nm.endswith("_Eye_L"):
        return "Eye_L"
    if nm.endswith("_Eye_R"):
        return "Eye_R"
    if nm.endswith("_Brow_L"):
        return "Brow_L"
    if nm.endswith("_Brow_R"):
        return "Brow_R"
    if "_Head" in full_path:
        return "Head"
    if "_NeckJoint" in nm:
        return "Neck"

    # 5. Weapons, Hands, Forearms, Upper Arms & Pauldrons!
    if "_TigerCannon" in full_path:
        return "Weapon_Cannon"
    if any(w in full_path for w in ("_JianSword", "_MelonMace", "_Spear")):
        return "Weapon_R"
    if "_R_CurvedSaber" in full_path:
        return "Weapon_R"
    if "_L_CurvedSaber" in full_path:
        return "Weapon_L"
    if "_Hand_L" in full_path:
        return "Hand_L"
    if "_Hand_R" in full_path:
        return "Hand_R"
    if "_Elbow_L" in full_path:
        return "ForeArm_L"
    if "_Elbow_R" in full_path:
        return "ForeArm_R"
    if "_Shoulder_L" in full_path:
        return "UpperArm_L"
    if "_Shoulder_R" in full_path:
        return "UpperArm_R"
    if "_PauldronMount_L" in full_path:
        return "Clavicle_L"
    if "_PauldronMount_R" in full_path:
        return "Clavicle_R"

    # 6. Armor Tasset Skirt Plates & Legs!
    if "Tasset_L" in nm or "TassetTrim_L" in nm:
        return "Tasset_L"
    if "Tasset_R" in nm or "TassetTrim_R" in nm:
        return "Tasset_R"
    if "FrontApron" in nm or "TunicHem_F" in nm:
        return "Tasset_F"
    if "_Knee_L" in full_path:
        return "Shin_L"
    if "_Knee_R" in full_path:
        return "Shin_R"
    if "_Hip_L" in full_path:
        return "Thigh_L"
    if "_Hip_R" in full_path:
        return "Thigh_R"

    # 7. Spine & Pelvis
    if "_Torso" in full_path:
        return "Spine_02_Chest"
    if "_WaistJoint" in full_path:
        return "Spine_01"
    return "Pelvis_COG"


def build_rigged_v3_unit(role, faction, target_col, mats):
    """
    1. Builds the complete sculpted V3 Puppet (using V3 Articulated Marionette Head + Ornate Kitbash Armor/Weapons/Horse).
    2. Constructs the custom-fitted 34-bone (45-bone for Cavalry) Blender Armature matching exact joint world pivots!
    3. Bakes world transforms onto clean grouped SkinnedMeshes with hybrid Rigid + Smooth vertex weights.
    4. Creates & bakes 5 expressive Peking-Opera NLA Action Clips (`Idle_Stance`, `Select_Pose`, `Run_Charge`, `Attack_Skill`, `Hit_React`)!
    """
    temp_col = kitbash_library_v2.ensure_collection("_TmpBuildV3")
    # Build V2 body + swap head for V3 Articulated Marionette Head!
    puppet_root = class_gear_and_horse_v2.build_puppet_v2(role, faction, temp_col, mats, location=(0, 0, 0), facing_north=False)
    bpy.context.view_layer.update()

    # Locate old head & neck joint to replace with V3 Articulated Head!
    old_head = None
    neck_joint = None
    for o in list(temp_col.objects):
        if o.name.endswith("_Head") and o.type == 'MESH':
            old_head = o
        elif o.name.endswith("_NeckJoint"):
            neck_joint = o

    SPECS = {
        "soldier":   {"hr": 0.148, "face_shape": "comic",  "double_flag": False, "sw": 0.86, "hip_z": 0.35, "torso_h": 0.29},
        "cannoneer": {"hr": 0.152, "face_shape": "comic",  "double_flag": True,  "sw": 1.05, "hip_z": 0.37, "torso_h": 0.31},
        "guard":     {"hr": 0.138, "face_shape": "maiden", "double_flag": True,  "sw": 0.84, "hip_z": 0.43, "torso_h": 0.34},
        "minister":  {"hr": 0.154, "face_shape": "heroic", "double_flag": True,  "sw": 1.18, "hip_z": 0.41, "torso_h": 0.36},
        "chariot":   {"hr": 0.152, "face_shape": "heroic", "double_flag": True,  "sw": 1.20, "hip_z": 0.41, "torso_h": 0.37},
        "general":   {"hr": 0.155, "face_shape": "heroic", "double_flag": True,  "sw": 1.10, "hip_z": 0.44, "torso_h": 0.38},
        "cavalry":   {"hr": 0.144, "face_shape": "heroic", "double_flag": True,  "sw": 0.96, "hip_z": 0.69, "torso_h": 0.33},
    }[role]
    hr = SPECS["hr"]

    head_info = None
    if old_head and neck_joint:
        head_local_loc = old_head.location.copy()
        v3h = v3_head_sculptor.build_v3_articulated_head(
            f"V3_{faction}_{role}", role, faction, SPECS["face_shape"], hr, temp_col, mats["oak"],
            parent=neck_joint, loc=head_local_loc
        )
        new_skull = v3h["skull"]
        # Re-parent crown/helmet/douli/beard/plumes from old_head onto new_skull!
        for ch in list(old_head.children):
            ch.parent = new_skull
        bpy.data.objects.remove(old_head, do_unlink=True)
        head_info = v3h

    bpy.context.view_layer.update()

    # Helper to read exact world-space pivot of any sub-object by suffix
    all_objs = list(temp_col.objects)
    def find_world_pos(suffix, fallback):
        for o in all_objs:
            if o.name.endswith(suffix):
                return o.matrix_world.translation.copy()
        return Vector(fallback)

    hip_z = SPECS["hip_z"]
    sw = SPECS["sw"]
    torso_h = SPECS["torso_h"]

    p_pelvis = find_world_pos("_Pelvis", (0, 0, hip_z))
    p_waist  = find_world_pos("_WaistJoint", (0, 0, hip_z + 0.06))
    p_chest  = p_waist + Vector((0, 0, torso_h * 0.32))
    p_neck   = find_world_pos("_NeckJoint", (0, 0, hip_z + 0.08 + torso_h))
    p_head   = head_info["skull"].matrix_world.translation.copy()
    p_jaw    = head_info["jaw"].matrix_world.translation.copy()
    p_eye_l  = head_info["eyes"]["L"].matrix_world.translation.copy()
    p_eye_r  = head_info["eyes"]["R"].matrix_world.translation.copy()
    p_brow_l = head_info["brows"]["L"].matrix_world.translation.copy()
    p_brow_r = head_info["brows"]["R"].matrix_world.translation.copy()

    # --- Create Armature in Edit Mode ---
    rig_name = f"Rig_{faction.capitalize()}_{role.capitalize()}"
    arm_data = bpy.data.armatures.new(rig_name + "_Data")
    arm_obj = bpy.data.objects.new(rig_name, arm_data)
    target_col.objects.link(arm_obj)

    bpy.ops.object.select_all(action='DESELECT')
    arm_obj.select_set(True)
    bpy.context.view_layer.objects.active = arm_obj
    bpy.ops.object.mode_set(mode='EDIT')
    eb = arm_data.edit_bones

    def add_bone(bname, head_v, tail_v, parent_name=None):
        b = eb.new(bname)
        b.head = Vector(head_v)
        tv = Vector(tail_v)
        if (tv - b.head).length < 0.015:
            tv = b.head + Vector((0, 0, 0.05))
        b.tail = tv
        # Enforce deterministic roll=0 so vertical bones have +X=Right, +Y=AlongBone(Yaw/Twist), +Z=Pitch/Roll cleanly!
        b.roll = 0.0
        b.use_connect = False
        if parent_name and parent_name in eb:
            b.parent = eb[parent_name]
        return b

    add_bone("Root", (0, 0, 0), (0, 0, 0.12), None)
    pelvis_parent = "Root"

    if role == "cavalry":
        add_bone("Horse_Body", (0, 0, 0.51), (0, -0.28, 0.51), "Root")
        add_bone("Horse_Neck", (0, -0.24, 0.56), (0, -0.38, 0.88), "Horse_Body")
        add_bone("Horse_Head", (0, -0.38, 0.88), (0, -0.64, 0.78), "Horse_Neck")
        add_bone("Horse_Tail", (0, 0.35, 0.52), (0, 0.48, 0.24), "Horse_Body")
        p_gl = find_world_pos("_FlankGearBig_L", (-0.168, 0.20, 0.52))
        p_gr = find_world_pos("_FlankGearBig_R", ( 0.168, 0.20, 0.52))
        # Gear axis along +X so local Y axis aligns with axle for clean spin!
        add_bone("Horse_Gear_L", p_gl, p_gl + Vector((-0.08, 0, 0)), "Horse_Body")
        add_bone("Horse_Gear_R", p_gr, p_gr + Vector(( 0.08, 0, 0)), "Horse_Body")
        for ltag, lx, ly in [("FL", -0.125, -0.23), ("FR", 0.125, -0.23), ("BL", -0.125, 0.22), ("BR", 0.125, 0.22)]:
            ph = find_world_pos(f"_HorseHip_{ltag}", (lx, ly, 0.45))
            pk = find_world_pos(f"_HorseKnee_{ltag}", (lx, ly, 0.235))
            add_bone(f"Horse_Thigh_{ltag}", ph, pk, "Horse_Body")
            add_bone(f"Horse_Shin_{ltag}", pk, (pk.x, pk.y, 0.01), f"Horse_Thigh_{ltag}")
        pelvis_parent = "Horse_Body"

    add_bone("Pelvis_COG", p_pelvis, p_waist, pelvis_parent)
    add_bone("Spine_01", p_waist, p_chest, "Pelvis_COG")
    add_bone("Spine_02_Chest", p_chest, p_neck, "Spine_01")
    add_bone("Neck", p_neck, p_head, "Spine_02_Chest")
    add_bone("Head", p_head, p_head + Vector((0, 0, hr * 1.15)), "Neck")

    # Facial Expression Bones!
    add_bone("Jaw", p_jaw, p_jaw + Vector((0, -0.09, -0.04)), "Head")
    add_bone("Eye_L", p_eye_l, p_eye_l + Vector((0, -0.05, 0)), "Head")
    add_bone("Eye_R", p_eye_r, p_eye_r + Vector((0, -0.05, 0)), "Head")
    add_bone("Brow_L", p_brow_l, p_brow_l + Vector((-0.05, 0, 0.02)), "Head")
    add_bone("Brow_R", p_brow_r, p_brow_r + Vector(( 0.05, 0, 0.02)), "Head")

    if role == "general":
        b0 = p_head + Vector((0, -hr * 0.72, -hr * 0.70))
        add_bone("Beard_01", b0, b0 + Vector((0, 0, -0.14)), "Head")
        add_bone("Beard_02", b0 + Vector((0, 0, -0.14)), b0 + Vector((0, 0, -0.28)), "Beard_01")
    elif role == "guard":
        for sx, sn in [(-1, "L"), (1, "R")]:
            pl0 = p_head + Vector((sx * 0.04, 0.02, hr * 1.10))
            pl1 = p_head + Vector((sx * 0.22, 0.16, hr * 2.40))
            pl2 = p_head + Vector((sx * 0.44, 0.44, hr * 2.40))
            add_bone(f"Plume_{sn}_01", pl0, pl1, "Head")
            add_bone(f"Plume_{sn}_02", pl1, pl2, f"Plume_{sn}_01")

    # Back Banners 3-bone flexible chains!
    if not SPECS["double_flag"]:
        fb = find_world_pos("_Banner_C", p_chest + Vector((-0.03, 0.12, 0.10)))
        add_bone("Flag_C_01", fb, fb + Vector((0, 0.04, 0.30)), "Spine_02_Chest")
        add_bone("Flag_C_02", fb + Vector((0, 0.04, 0.30)), fb + Vector((0, 0.08, 0.60)), "Flag_C_01")
        add_bone("Flag_C_03", fb + Vector((0, 0.08, 0.60)), fb + Vector((0, 0.12, 0.90)), "Flag_C_02")
    else:
        for sx, sn in [(-1, "L"), (1, "R")]:
            fb = find_world_pos(f"_Banner_{sn}", p_chest + Vector((sx * 0.05, 0.13, 0.10)))
            v_dir = Vector((sx * 0.07, 0.05, 0.31))
            add_bone(f"Flag_{sn}_01", fb, fb + v_dir, "Spine_02_Chest")
            add_bone(f"Flag_{sn}_02", fb + v_dir, fb + v_dir * 2.0, f"Flag_{sn}_01")
            add_bone(f"Flag_{sn}_03", fb + v_dir * 2.0, fb + v_dir * 3.0, f"Flag_{sn}_02")

    # Arms, Clavicles & Weapons
    for sx, sn in [(-1, "L"), (1, "R")]:
        psh = find_world_pos(f"_Shoulder_{sn}", p_chest + Vector((sx * 0.18 * sw, 0, 0.12)))
        pel = find_world_pos(f"_Elbow_{sn}", psh + Vector((0, -0.05, -0.15)))
        phd = find_world_pos(f"_Hand_{sn}", pel + Vector((0, -0.08, -0.14)))
        pcl = Vector((sx * 0.05, psh.y, psh.z))
        add_bone(f"Clavicle_{sn}", pcl, psh, "Spine_02_Chest")
        add_bone(f"UpperArm_{sn}", psh, pel, f"Clavicle_{sn}")
        add_bone(f"ForeArm_{sn}", pel, phd, f"UpperArm_{sn}")
        add_bone(f"Hand_{sn}", phd, phd + Vector((0, -0.06, -0.03)), f"ForeArm_{sn}")
        add_bone(f"Weapon_{sn}", phd, phd + Vector((0, -0.15, 0.15)), f"Hand_{sn}")

    if role == "cannoneer":
        pcn = find_world_pos("_TigerCannon", p_chest + Vector((0, -0.22, 0.05)))
        add_bone("Weapon_Cannon", pcn, pcn + Vector((0, -0.25, 0.08)), "Spine_02_Chest")

    # Armor Skirt Tassets & Legs
    add_bone("Tasset_F", p_pelvis + Vector((0, -0.11 * sw, 0)), p_pelvis + Vector((0, -0.13 * sw, -0.18)), "Pelvis_COG")
    for sx, sn in [(-1, "L"), (1, "R")]:
        add_bone(f"Tasset_{sn}", p_pelvis + Vector((sx * 0.12 * sw, 0, 0)), p_pelvis + Vector((sx * 0.16 * sw, 0, -0.18)), "Pelvis_COG")
        pth = find_world_pos(f"_Hip_{sn}", p_pelvis + Vector((sx * 0.09 * sw, 0, -0.04)))
        pkn = find_world_pos(f"_Knee_{sn}", (pth.x, pth.y, pth.z * 0.5))
        pft = find_world_pos(f"_Boot_{sn}", (pkn.x, pkn.y, 0.03))
        add_bone(f"Thigh_{sn}", pth, pkn, "Pelvis_COG")
        add_bone(f"Shin_{sn}", pkn, pft, f"Thigh_{sn}")

    bpy.ops.object.mode_set(mode='OBJECT')

    # --- Skin Every Sub-Mesh Cleanly to the Armature (Pre-sample Hierarchy & World Matrices BEFORE mutating parents!) ---
    meshes, empties = collect_hierarchy_meshes(puppet_root)
    pre_bone_specs = {m_obj: classify_mesh_to_bone(m_obj, role) for m_obj in meshes}
    pre_world_mats = {m_obj: m_obj.matrix_world.copy() for m_obj in meshes}

    for m_obj in meshes:
        b_spec = pre_bone_specs[m_obj]
        mw = pre_world_mats[m_obj]
        m_obj.parent = None
        # Bake mesh vertices into Armature object space (identity transform at origin!)
        m_obj.data.transform(mw)
        m_obj.data.update()
        m_obj.matrix_world = Matrix.Identity(4)

        # Link into target_col & unlink from temp_col
        if m_obj.name not in target_col.objects:
            target_col.objects.link(m_obj)
        if m_obj.name in temp_col.objects:
            temp_col.objects.unlink(m_obj)

        m_obj.parent = arm_obj
        mod = m_obj.modifiers.new("Armature", 'ARMATURE')
        mod.object = arm_obj

        n_verts = len(m_obj.data.vertices)
        all_v_idx = list(range(n_verts))
        if isinstance(b_spec, tuple) and b_spec[0] == "SMOOTH_Z":
            b_chain = b_spec[1]
            vgs = [m_obj.vertex_groups.new(name=bn) for bn in b_chain]
            zs = [v.co.z for v in m_obj.data.vertices]
            z_min, z_max = min(zs), max(zs)
            span = max(0.01, z_max - z_min)
            # Note: For beard (hanging downward), top is near Head (z_max), bottom is tip (z_min)!
            is_hanging_down = ("Beard" in m_obj.name)
            for vi, v in enumerate(m_obj.data.vertices):
                t = (z_max - v.co.z) / span if is_hanging_down else (v.co.z - z_min) / span
                t = max(0.0, min(1.0, t))
                if t < 0.5:
                    u = t * 2.0
                    vgs[0].add([vi], 1.0 - u, 'REPLACE')
                    vgs[1].add([vi], u, 'REPLACE')
                else:
                    u = (t - 0.5) * 2.0
                    vgs[1].add([vi], 1.0 - u, 'REPLACE')
                    vgs[2].add([vi], u, 'REPLACE')
        else:
            vg = m_obj.vertex_groups.new(name=b_spec)
            vg.add(all_v_idx, 1.0, 'REPLACE')

    # Clean up helper empties & temp collection
    for emp in list(temp_col.objects):
        bpy.data.objects.remove(emp, do_unlink=True)
    bpy.data.collections.remove(temp_col)

    # --- Bake 5 Expressive Peking-Opera NLA Animations onto `arm_obj`! ---
    bake_5_opera_actions(arm_obj, role, faction, SPECS["double_flag"])
    return arm_obj


def set_pose_rot(pb, rx_deg, ry_deg, rz_deg, frame):
    q = Euler((math.radians(rx_deg), math.radians(ry_deg), math.radians(rz_deg)), 'XYZ').to_quaternion()
    pb.rotation_mode = 'QUATERNION'
    pb.rotation_quaternion = q
    pb.keyframe_insert(data_path="rotation_quaternion", frame=frame)

def set_pose_loc(pb, dx, dy, dz, frame):
    pb.location = Vector((dx, dy, dz))
    pb.keyframe_insert(data_path="location", frame=frame)

def reset_all_pose_bones(arm_obj, frame=None):
    for pb in arm_obj.pose.bones:
        pb.rotation_mode = 'QUATERNION'
        pb.rotation_quaternion = Quaternion((1, 0, 0, 0))
        pb.location = Vector((0, 0, 0))
        if frame is not None:
            pb.keyframe_insert(data_path="rotation_quaternion", frame=frame)
            if pb.name in ("Pelvis_COG", "Horse_Body", "Weapon_Cannon"):
                pb.keyframe_insert(data_path="location", frame=frame)

def stash_action_to_nla(arm_obj, action, track_name):
    ad = arm_obj.animation_data
    track = ad.nla_tracks.new()
    track.name = track_name
    start_f = max(1, int(action.frame_range[0]))
    strip = track.strips.new(track_name, start_f, action)
    strip.name = track_name
    if hasattr(strip, "action_slot") and hasattr(action, "slots") and len(action.slots) > 0:
        try:
            strip.action_slot = action.slots[0]
        except Exception:
            pass
    track.mute = False

def bake_5_opera_actions(arm_obj, role, faction, double_flag):
    if not arm_obj.animation_data:
        arm_obj.animation_data_create()
    pbs = arm_obj.pose.bones
    prefix = f"{faction}_{role}_"

    def pb(name):
        return pbs.get(name)

    flag_chains = [("Flag_L_01", "Flag_L_02", "Flag_L_03"), ("Flag_R_01", "Flag_R_02", "Flag_R_03")] if double_flag else [("Flag_C_01", "Flag_C_02", "Flag_C_03")]

    def key_flags(f, pitch1, pitch2, pitch3, sway=0.0):
        for idx_c, (f1, f2, f3) in enumerate(flag_chains):
            s = -1 if idx_c == 0 else 1
            if pb(f1): set_pose_rot(pb(f1), pitch1, sway * s, 0, f)
            if pb(f2): set_pose_rot(pb(f2), pitch2, sway * 1.3 * s, 0, f)
            if pb(f3): set_pose_rot(pb(f3), pitch3, sway * 1.6 * s, 0, f)

    # =========================================================================
    # 1. Idle_Stance (48 frames seamless loop: breathing, eye glance, flag breeze)
    # =========================================================================
    act_idle = bpy.data.actions.new(name="Idle_Stance")
    arm_obj.animation_data.action = act_idle
    for f, ph in [(1, 0.0), (13, 0.5 * math.pi), (25, math.pi), (37, 1.5 * math.pi), (49, 2.0 * math.pi)]:
        reset_all_pose_bones(arm_obj)
        breathe = math.sin(ph)
        sway = math.cos(ph)
        set_pose_loc(pb("Pelvis_COG"), 0, 0, -0.010 * abs(breathe), f)
        set_pose_rot(pb("Spine_01"), 1.8 * breathe, 2.0 * sway, 0, f)
        set_pose_rot(pb("Spine_02_Chest"), -2.5 * breathe, 3.0 * sway, 0, f)
        set_pose_rot(pb("Head"), 1.5 * breathe, -5.5 * sway, 0, f)
        set_pose_rot(pb("Eye_L"), 0, 0, -6.0 * sway, f)
        set_pose_rot(pb("Eye_R"), 0, 0, -6.0 * sway, f)
        set_pose_rot(pb("Jaw"), 0.0, 0, 0, f)
        set_pose_rot(pb("UpperArm_L"), -3.0 * breathe, -2.0, 0, f)
        set_pose_rot(pb("UpperArm_R"), -3.5 * breathe,  2.0, 0, f)
        key_flags(f, 3.0 * breathe, 5.0 * sway, -6.0 * breathe, sway=3.5 * sway)
        if role == "cavalry" and pb("Horse_Head"):
            set_pose_rot(pb("Horse_Neck"), 3.5 * breathe, 0, 0, f)
            set_pose_rot(pb("Horse_Head"), -4.5 * breathe, 0, 2.0 * sway, f)
            set_pose_rot(pb("Horse_Tail"), 5.0 * sway, 4.0 * breathe, 0, f)
    stash_action_to_nla(arm_obj, act_idle, "Idle_Stance")

    # =========================================================================
    # 2. Select_Pose (36 frames: Peking Opera "起霸亮相" — stomp, chest puff, battle shout!)
    # =========================================================================
    act_sel = bpy.data.actions.new(name="Select_Pose")
    arm_obj.animation_data.action = act_sel
    reset_all_pose_bones(arm_obj, frame=1)
    # Frame 8: Deep crouch wind-up
    set_pose_loc(pb("Pelvis_COG"), 0, 0, -0.055, 8)
    set_pose_rot(pb("Spine_01"), -10, -12, 0, 8)
    set_pose_rot(pb("Head"), 8, 10, 0, 8)
    set_pose_rot(pb("Jaw"), 0, 0, 0, 8)
    key_flags(8, -10, -14, -12, sway=-6)
    # Frame 16: Snap into heroic Opera "Liangxiang" Freeze + Wide Battle Shout!
    set_pose_loc(pb("Pelvis_COG"), 0, 0, 0.022, 16)
    set_pose_rot(pb("Spine_01"), 5, 14, 0, 16)
    set_pose_rot(pb("Spine_02_Chest"), 8, 18, 0, 16)
    set_pose_rot(pb("Head"), -5, -22, 0, 16)
    set_pose_rot(pb("Jaw"), 20, 0, 0, 16)  # Marionette jaw snaps open shouting!
    set_pose_rot(pb("Brow_L"), 0, 12, 0, 16)
    set_pose_rot(pb("Brow_R"), 0, -12, 0, 16)
    set_pose_rot(pb("UpperArm_R"), -36, 18, -18, 16)
    set_pose_rot(pb("ForeArm_R"), -24, 0, 0, 16)
    set_pose_rot(pb("UpperArm_L"), -18, -22, 12, 16)
    key_flags(16, 14, 18, 22, sway=10)
    if role == "cavalry" and pb("Horse_Body"):
        set_pose_rot(pb("Horse_Body"), 14, 0, 0, 16)
        set_pose_rot(pb("Horse_Thigh_FL"), -28, 0, 0, 16)
        set_pose_rot(pb("Horse_Thigh_FR"), -24, 0, 0, 16)
    # Frame 26: Hold dramatic freeze!
    set_pose_rot(pb("Jaw"), 18, 0, 0, 26)
    set_pose_rot(pb("Head"), -5, 0, -16, 26)
    key_flags(26, 4, -8, -12, sway=4)
    # Frame 36: Crisp settle back
    reset_all_pose_bones(arm_obj, frame=36)
    stash_action_to_nla(arm_obj, act_sel, "Select_Pose")

    # =========================================================================
    # 3. Run_Charge (24 frames seamless loop: forward sprint / galloping clockwork horse!)
    # =========================================================================
    act_run = bpy.data.actions.new(name="Run_Charge")
    arm_obj.animation_data.action = act_run
    for f, ph in [(1, 0.0), (7, 0.5 * math.pi), (13, math.pi), (19, 1.5 * math.pi), (25, 2.0 * math.pi)]:
        reset_all_pose_bones(arm_obj)
        s_val = math.sin(ph)
        bounce = abs(math.cos(ph))
        if role == "cavalry" and pb("Horse_Body"):
            # Galloping mechanical warhorse + spinning brass flank gears!
            set_pose_loc(pb("Horse_Body"), 0, 0, 0.045 * bounce, f)
            set_pose_rot(pb("Horse_Body"), 9.0 * s_val, 0, 0, f)
            set_pose_rot(pb("Horse_Neck"), -10.0 * s_val, 0, 0, f)
            set_pose_rot(pb("Horse_Thigh_FL"), -36 * s_val, 0, 0, f)
            set_pose_rot(pb("Horse_Shin_FL"), max(0, 32 * s_val), 0, 0, f)
            set_pose_rot(pb("Horse_Thigh_FR"), -36 * math.sin(ph + 0.7), 0, 0, f)
            set_pose_rot(pb("Horse_Shin_FR"), max(0, 32 * math.sin(ph + 0.7)), 0, 0, f)
            set_pose_rot(pb("Horse_Thigh_BL"), 34 * s_val, 0, 0, f)
            set_pose_rot(pb("Horse_Thigh_BR"), 34 * math.sin(ph + 0.7), 0, 0, f)
            deg_spin = (f - 1) / 24.0 * 360.0
            if pb("Horse_Gear_L"): set_pose_rot(pb("Horse_Gear_L"), deg_spin, 0, 0, f)
            if pb("Horse_Gear_R"): set_pose_rot(pb("Horse_Gear_R"), deg_spin, 0, 0, f)
            set_pose_rot(pb("Spine_01"), -14 + 5 * s_val, 0, 0, f)
            key_flags(f, 18, 22 + 8 * s_val, 26 - 10 * s_val, sway=4)
        else:
            set_pose_loc(pb("Pelvis_COG"), 0, 0, 0.038 * bounce - 0.02, f)
            set_pose_rot(pb("Spine_01"), -15, 10 * s_val, 0, f)
            set_pose_rot(pb("Spine_02_Chest"), -8, 14 * s_val, 0, f)
            set_pose_rot(pb("Head"), 14, -14 * s_val, 0, f)
            # Striding legs + anti-clipping skirt tassets!
            set_pose_rot(pb("Thigh_L"), -38 * s_val, 0, 0, f)
            set_pose_rot(pb("Shin_L"), max(0, 42 * s_val), 0, 0, f)
            set_pose_rot(pb("Thigh_R"), 38 * s_val, 0, 0, f)
            set_pose_rot(pb("Shin_R"), max(0, -42 * s_val), 0, 0, f)
            set_pose_rot(pb("Tasset_F"), -26 * abs(s_val), 0, 0, f)
            set_pose_rot(pb("Tasset_L"), 0, 0, -18 * max(0, s_val), f)
            set_pose_rot(pb("Tasset_R"), 0, 0,  18 * max(0, -s_val), f)
            # Counter-pumping arms (Chariot locks wheel-shields forward!)
            if role == "chariot":
                set_pose_rot(pb("UpperArm_L"), -55, -28, 0, f)
                set_pose_rot(pb("UpperArm_R"), -55,  28, 0, f)
            else:
                set_pose_rot(pb("UpperArm_L"), 28 * s_val, 0, 0, f)
                set_pose_rot(pb("UpperArm_R"), -28 * s_val, 0, 0, f)
            # S-curve trailing battle flags!
            key_flags(f, 18, 22 + 10 * s_val, 26 - 12 * s_val, sway=6 * s_val)
    stash_action_to_nla(arm_obj, act_run, "Run_Charge")

    # =========================================================================
    # 4. Attack_Skill (46 frames: 7 Class-Specific Signature Martial Arts Strikes!)
    # =========================================================================
    act_atk = bpy.data.actions.new(name="Attack_Skill")
    arm_obj.animation_data.action = act_atk
    reset_all_pose_bones(arm_obj, frame=1)

    if role == "general":
        # Wind-up (f=14): Deep horse stance, twist torso right (Yaw = Pose Y!), raise sword high
        set_pose_loc(pb("Pelvis_COG"), 0, 0.04, -0.055, 14)
        set_pose_rot(pb("Spine_01"), -6, -24, 0, 14)
        set_pose_rot(pb("Spine_02_Chest"), 8, -28, 0, 14)
        set_pose_rot(pb("Head"), 0, 26, 0, 14)
        set_pose_rot(pb("UpperArm_R"), -68, 28, -22, 14)
        set_pose_rot(pb("ForeArm_R"), -28, 0, 0, 14)
        key_flags(14, -12, -16, -20, sway=-14)
        # Strike Cleave (f=23): Explosive lunging horizontal dragon slash + Wide Jaw Roar!
        set_pose_loc(pb("Pelvis_COG"), 0, -0.14, -0.04, 23)
        set_pose_rot(pb("Thigh_L"), -34, 0, 0, 23)
        set_pose_rot(pb("Thigh_R"), 26, 0, 0, 23)
        set_pose_rot(pb("Tasset_F"), -32, 0, 0, 23)
        set_pose_rot(pb("Spine_01"), -12, 24, 0, 23)
        set_pose_rot(pb("Spine_02_Chest"), -10, 32, 0, 23)
        set_pose_rot(pb("Head"), 8, -28, 0, 23)
        set_pose_rot(pb("Jaw"), 22, 0, 0, 23)
        set_pose_rot(pb("Brow_L"), 0, 12, 0, 23)
        set_pose_rot(pb("Brow_R"), 0, -12, 0, 23)
        set_pose_rot(pb("UpperArm_R"), -28, -36, 26, 23)
        set_pose_rot(pb("Weapon_R"), 24, -18, 0, 23)
        key_flags(23, 22, 28, 34, sway=14)

    elif role == "guard":
        set_pose_loc(pb("Pelvis_COG"), 0, 0.03, -0.05, 12)
        set_pose_rot(pb("Spine_02_Chest"), 8, -32, 0, 12)
        set_pose_rot(pb("UpperArm_L"), -68, -38, 0, 12)
        set_pose_rot(pb("UpperArm_R"), -68,  38, 0, 12)
        set_pose_loc(pb("Pelvis_COG"), 0, -0.14, 0.08, 22)
        set_pose_rot(pb("Spine_01"), -14, 24, 0, 22)
        set_pose_rot(pb("Jaw"), 18, 0, 0, 22)
        set_pose_rot(pb("UpperArm_L"), -28, 42, -25, 22)
        set_pose_rot(pb("UpperArm_R"), -28, -42, 25, 22)
        key_flags(22, 26, 32, 36, sway=14)

    elif role == "minister":
        set_pose_loc(pb("Pelvis_COG"), 0, 0.04, 0.06, 14)
        set_pose_rot(pb("Spine_01"), 14, -12, 0, 14)
        set_pose_rot(pb("UpperArm_R"), -108, 12, 0, 14)
        set_pose_rot(pb("UpperArm_L"), -42, -24, 0, 14)
        set_pose_loc(pb("Pelvis_COG"), 0, -0.12, -0.08, 23)
        set_pose_rot(pb("Spine_01"), -22, 16, 0, 23)
        set_pose_rot(pb("Spine_02_Chest"), -16, 18, 0, 23)
        set_pose_rot(pb("Jaw"), 24, 0, 0, 23)
        set_pose_rot(pb("UpperArm_R"), 12, -10, 0, 23)
        set_pose_rot(pb("Weapon_R"), 36, 0, 0, 23)
        key_flags(23, 28, 34, 40)

    elif role == "chariot":
        # Twin 12-Spoke Wheel-Shields Slam Shut in Front -> Bull Ramming Charge!
        set_pose_loc(pb("Pelvis_COG"), 0, 0.06, -0.07, 13)
        set_pose_rot(pb("UpperArm_L"), -62, -38, 22, 13)
        set_pose_rot(pb("UpperArm_R"), -62,  38, -22, 13)
        # Violent Ramming Impact (f=22)!
        set_pose_loc(pb("Pelvis_COG"), 0, -0.22, -0.04, 22)
        set_pose_rot(pb("Spine_01"), -24, 0, 0, 22)
        set_pose_rot(pb("Jaw"), 28, 0, 0, 22)
        set_pose_rot(pb("UpperArm_L"), -78, -25, 15, 22)
        set_pose_rot(pb("UpperArm_R"), -78,  25, -15, 22)
        key_flags(22, 32, 38, 42)

    elif role == "cavalry":
        # Mechanical Warhorse Rears High on Hind Legs (f=15) -> Plunging Lance Thrust (f=24)!
        if pb("Horse_Body"):
            set_pose_loc(pb("Horse_Body"), 0, 0.04, 0.14, 15)
            set_pose_rot(pb("Horse_Body"), 34, 0, 0, 15)
            set_pose_rot(pb("Horse_Thigh_FL"), -46, 0, 0, 15)
            set_pose_rot(pb("Horse_Thigh_FR"), -38, 0, 0, 15)
            set_pose_rot(pb("Horse_Thigh_BL"), -24, 0, 0, 15)
            set_pose_rot(pb("Horse_Thigh_BR"), -24, 0, 0, 15)
            set_pose_rot(pb("Jaw"), 26, 0, 0, 15)
            # Plunge & Lance Thrust (f=24)!
            set_pose_loc(pb("Horse_Body"), 0, -0.16, -0.02, 24)
            set_pose_rot(pb("Horse_Body"), -14, 0, 0, 24)
            set_pose_rot(pb("Spine_01"), -20, 20, 0, 24)
            set_pose_rot(pb("UpperArm_R"), -65, 0, 0, 24)
            set_pose_rot(pb("Weapon_R"), 32, 0, 0, 24)
            key_flags(24, 28, 35, 42)

    elif role == "cannoneer":
        set_pose_loc(pb("Pelvis_COG"), 0, 0.02, -0.08, 14)
        set_pose_rot(pb("Spine_01"), -12, 0, 0, 14)
        set_pose_loc(pb("Pelvis_COG"), 0, 0.16, 0.03, 20)
        set_pose_rot(pb("Spine_01"), 20, 0, 0, 20)
        set_pose_rot(pb("Spine_02_Chest"), 16, 0, 0, 20)
        set_pose_rot(pb("Head"), 14, 0, 0, 20)
        set_pose_rot(pb("Jaw"), 24, 0, 0, 20)
        if pb("Weapon_Cannon"):
            set_pose_loc(pb("Weapon_Cannon"), 0, 0.08, 0.02, 20)
            set_pose_rot(pb("Weapon_Cannon"), 18, 0, 0, 20)
        key_flags(20, -24, -32, -38)

    else:  # soldier
        set_pose_loc(pb("Pelvis_COG"), 0, 0.08, -0.05, 12)
        set_pose_rot(pb("Spine_01"), -10, -22, 0, 12)
        set_pose_rot(pb("UpperArm_R"), 22, 0, 0, 12)
        set_pose_loc(pb("Pelvis_COG"), 0, -0.18, -0.06, 21)
        set_pose_rot(pb("Thigh_L"), -42, 0, 0, 21)
        set_pose_rot(pb("Thigh_R"), 34, 0, 0, 21)
        set_pose_rot(pb("Spine_01"), -18, 26, 0, 21)
        set_pose_rot(pb("Jaw"), 22, 0, 0, 21)
        set_pose_rot(pb("UpperArm_R"), -68, 0, 0, 21)
        set_pose_rot(pb("Weapon_R"), 34, 0, 0, 21)
        key_flags(21, 24, 30, 36)

    # Opera dramatic freeze hold until f=31, then return smoothly at f=46
    for pb_i in arm_obj.pose.bones:
        pb_i.keyframe_insert(data_path="rotation_quaternion", frame=31)
    reset_all_pose_bones(arm_obj, frame=46)
    stash_action_to_nla(arm_obj, act_atk, "Attack_Skill")

    # =========================================================================
    # 5. Hit_React (36 frames: Shocked Marionette Jaw-Drop + Eyeball Roll + Stagger!)
    # =========================================================================
    act_hit = bpy.data.actions.new(name="Hit_React")
    arm_obj.animation_data.action = act_hit
    reset_all_pose_bones(arm_obj, frame=1)
    # Frame 7: Violent chest impact! Marionette jaw drops wide open, brows shoot up, eyes roll!
    set_pose_loc(pb("Pelvis_COG"), 0, 0.14, 0.03, 7)
    set_pose_rot(pb("Spine_01"), 18, -12, 0, 7)
    set_pose_rot(pb("Spine_02_Chest"), 20, -14, 0, 7)
    set_pose_rot(pb("Head"), 18, 12, 6, 7)
    set_pose_rot(pb("Jaw"), 28, 0, 0, 7)  # Comical marionette jaw drop!
    set_pose_rot(pb("Brow_L"), 0, -16, 0, 7)
    set_pose_rot(pb("Brow_R"), 0,  16, 0, 7)
    set_pose_rot(pb("Eye_L"), -10, 0, 12, 7)
    set_pose_rot(pb("Eye_R"),  10, 0, -12, 7)
    set_pose_rot(pb("UpperArm_L"), -25, -48, 0, 7)
    set_pose_rot(pb("UpperArm_R"), -25,  48, 0, 7)
    key_flags(7, -26, -32, -38, sway=-12)
    # Frame 18: Secondary wobble forward
    set_pose_loc(pb("Pelvis_COG"), 0, 0.05, -0.03, 18)
    set_pose_rot(pb("Spine_01"), -8, 0, 6, 18)
    set_pose_rot(pb("Jaw"), 18, 0, 0, 18)
    key_flags(18, 14, 18, 22, sway=8)
    # Frame 36: Recover to stance
    reset_all_pose_bones(arm_obj, frame=36)
    stash_action_to_nla(arm_obj, act_hit, "Hit_React")

    # Clear active action so NLA strips drive glTF export cleanly!
    arm_obj.animation_data.action = None
