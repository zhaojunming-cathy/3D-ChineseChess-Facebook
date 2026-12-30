# 梨园机关棋 · 3D 国风木偶沙盘战棋 (3D Chinese Chess)

基于 **Blender 程序化精雕骨骼建模 + Three.js WebGL 实时渲染 + Web Worker 算棋引擎 + DeepSeek 实时京剧对白** 打造的商业化国风机关木偶 3D 中国象棋游戏，原生适配 **PC 宽屏、手机竖屏与手机横屏**。

![V3 精雕主将微距](renders/v3_qa_generals_macro.png)

## ✨ 核心特性

- **非遗京剧脸谱 & 提线机关木偶 3D 资产**：
  - 14 款红/黑阵营独立角色（帥/將、仕/士、相/象、鐵車、機關馬、虎蹲重炮、竹笠兵/卒）与 9×10 飞檐齿轮楚河汉界沙盘。
  - 镂空 3D 眼窝 + 独立琥珀清漆眼珠 + 零缝隙分体活嘴机关下颌 + 4 通道 PBR 24K 描金脸谱。
  - 每角色绑定 `31~48` 根骨骼并内嵌 5 段京剧身段动作（`Idle_Stance`、`Select_Pose`、`Run_Charge`、`Attack_Skill`、`Hit_React`），经 V4 单网格合并优化（`meshes: 1`），满盘 67–120 FPS 丝滑运行。
- **四季国风山水戏台全景**：
  - 自定义 GLSL 晴昼/晚照大气穹顶、双层水墨远山环与紫檀嵌金八角亭台，支持 **春（桃源落瓣）、夏（烟雨荷风）、秋（金风红叶）、冬（瑞雪冰河）** 实时切换。
- **四大商业化游戏模式**：
  - **演义闯关**：四季 4 位不同棋风与难度的守关大将，联动 DeepSeek 实时生成贴合盘面的京剧唱词与军师锦囊点评（同步驱动 3D 木偶活嘴开合）。
  - **古谱残局**：内置《双车错杀》《中炮铁门栓》《马后炮绝响》《弃车跃马破冰关》等 6 卷经典杀局。
  - **双人对弈**：同屏楚汉面对面博弈。
  - **百戏图鉴**：3D 角色传记、脸谱活嘴微距检视与五段骨骼绝招实测。
- **戏剧化战斗演出与京剧锣鼓合成音效**：
  - 隔山打炮抛物线火球（炮架木偶自动抱头闪避冒泡）、子弹时间特写镜头、木偶受击物理散架弹跳，搭配零外部依赖的 WebAudio 京剧锣鼓经与梆子拟音。

## 🚀 快速启动

```bash
cd web_game
cp .env.example .env.local   # 可选：填入 DEEPSEEK_API_KEY 开启实时 AI 戏词（未配置时自动降级为内置戏台台词库）
npm install
npm run dev                  # 默认启动于 http://127.0.0.1:5188/
```

### 规则引擎单测与生产构建

```bash
cd web_game
node qa_engine_test.mjs      # 运行象棋规则、特殊禁手与 6 大残局 AI 单元测试
npm run build                # 构建静态生产包至 web_game/dist/
```

## 📂 目录结构

- `web_game/` — Vite + Three.js 跨端 Web 3D 游戏主工程
  - `public/models/` — V4 单蒙皮网格轻量化 `.glb` 模型资产（沙盘 + 14 款骨骼木偶）
  - `src/game/` — 完整中国象棋规则核、Web Worker Alpha-Beta 算棋引擎与 DeepSeek 对白客户端
  - `src/scene/` — 四季山水全景环境（`chinese_environment.js`）与高性能 3D 导演系统（`stage_director.js`）
  - `src/audio/` — WebAudio 京剧锣鼓与木偶关节拟音合成器
- `v3_head_sculptor.py` / `v3_rig_and_animation_builder.py` / `export_v4_optimized_glb.py` — Blender 程序化面部雕刻、骨骼蒙皮动画烘焙与 V4 单网格优化导出管线
- `paint_v3_all_opera_masks.py` / `prepare_v4_fast_textures.py` — 4 通道 PBR 京剧描金脸谱生成与纹理压缩脚本
- `blend/xiangqi_wooden_puppet_stage.blend` — Blender 3D 主工程源文件
