import os
import shutil
from PIL import Image

BASE = "/Users/zhaojunming/AntigravityWorkspace/Normal/xiangqi_3d"
V3_DIR = os.path.join(BASE, "textures_v3")
HD_DIR = os.path.join(BASE, "textures_hd")
V4_DIR = os.path.join(BASE, "textures_v4")
os.makedirs(V4_DIR, exist_ok=True)

# 1. Downscale V3 1024x1024 4-channel opera masks to crisp 512x512 (4x less VRAM!) & 256x256 eyeball
for fn in os.listdir(V3_DIR):
    src = os.path.join(V3_DIR, fn)
    dst = os.path.join(V4_DIR, fn)
    if fn.endswith(".json"):
        shutil.copyfile(src, dst)
    elif fn.endswith(".png"):
        im = Image.open(src)
        target_sz = (256, 256) if "eyeball" in fn else (512, 512)
        im.resize(target_sz, Image.Resampling.LANCZOS).save(dst, "PNG", optimize=True)

# 2. Downscale HD armor/wood normals, flags, and board textures into V4_DIR
for fn in os.listdir(HD_DIR):
    if not fn.endswith(".png"):
        continue
    src = os.path.join(HD_DIR, fn)
    dst = os.path.join(V4_DIR, fn)
    im = Image.open(src)
    if fn.startswith("flag_"):
        im.resize((256, 384), Image.Resampling.LANCZOS).save(dst, "PNG", optimize=True)
    elif fn.startswith("board_half_"):
        im.resize((1024, 576), Image.Resampling.LANCZOS).save(dst, "PNG", optimize=True)
    elif "normal" in fn or "bump" in fn or "albedo" in fn:
        im.resize((256, 256), Image.Resampling.LANCZOS).save(dst, "PNG", optimize=True)
    else:
        im.resize((256, 256), Image.Resampling.LANCZOS).save(dst, "PNG", optimize=True)

print("V4 optimized textures generated:", len(os.listdir(V4_DIR)))
