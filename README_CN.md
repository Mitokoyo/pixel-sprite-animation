<div align="center">

# pixel-sprite-animation

**面向 AI 编程 Agent 的 16-bit 像素精灵表与序列帧动画全流程生产 Skill。**

*提炼自真实暗黑像素肉鸽游戏生产管线（已实装 **820+ 张像素资产**）：每一条红线都来自实际翻车与返工。*

[English](./README.md) | **简体中文**

`Agent Skill` · `Python 3.10+ 零依赖` · `质检红线: semi=0 / spill=0` · `MIT 协议`

<br/>

![Hero Showcase](docs/assets/hero_showcase.png)

</div>

---

## 实机像素动画效果演示（来自真实游戏资产）

以下动图均从 `2048×2048` 原始 AI 精灵表起步，经过 `audit_sheet.py` 逐格像素审计、零半透明/零溢色抠图（`semi=0 / spill=0`）、脚底基准线锁定，并贴在 `2×` 真实地牢地砖上完成视觉验收：

<div align="center">

| 160 帧主角连招（`64×64` → `2×`） | 100 帧首领 + `2×2` 旋转光环（`128×128`） | 纯帧战斗特效（`2×2`） |
| :---: | :---: | :---: |
| ![塞维尔挥鞭连招](docs/assets/demo_seville_whip.gif) | ![孢子菇王与旋转光环](docs/assets/demo_boss_aura.gif) | ![血月纯帧特效](docs/assets/demo_bloodmoon_vfx.gif) |
| *塞维尔挥鞭连击 · 脚底零抖动* | *孢子菇王砸地 + 9→12→3→6 点钟细环* | *血月契约 · 蝙蝠旋涡 · 血环爆裂* |

</div>

---

## 六步工业化生产管线

![Pipeline Overview](docs/assets/pipeline_before_after.png)

```mermaid
flowchart LR
    S1["1. 防撞色幕布路由<br/>pick-bg 测算最小色距"] --> S2["2. 锚点先行<br/>crop-ref 裁 512×512 单帧"]
    S2 --> S3["3. 规格化生图<br/>4×4 动作表 & 2×2 特效"]
    S3 --> S4["4. 量化+肉眼审计<br/>raw 质检与跳帧止损"]
    S4 --> S5["5. 零依赖抠图对齐<br/>semi=0 / spill=0 + 2× QA"]
    S5 --> S6["6. 引擎实装打包<br/>hideWpn 防重影 & Safari 红线"]
```

### 第一步：防撞色三幕布路由（写 Prompt 之前先算色距）

绝对不要凭习惯无脑上绿幕。先用 `audit_sheet.py pick-bg` 测算角色设定图到 `#00FF00`（纯绿）、`#FF00FF`（纯品红）、`#0000FF`（纯蓝）的最小 RGB 距离，再决定幕布：

![Chroma-Key Routing](docs/assets/chroma_routing.png)

| 主体色板特征 | 强制纯色幕布 | 抠图与去溢色保护规则 |
|---|---|---|
| 红 / 黑 / 骨白 / 铁灰 / 暗紫（不含亮绿） | **纯绿 `#00FF00`** | 默认路线；禁止主体出现亮绿/黄绿像素 |
| 绿叶 / 毒液 / 翠绿眼眸（不含品红/亮粉） | **纯品红 `#FF00FF`** | 去溢色阶段保护暗酒红像素（`B < 90`） |
| 同时包含绿色藤蔓/眼眸 与 紫色/薰衣草花孢 | **纯蓝 `#0000FF`** | 紫花锁定暖薰衣草色（`#9b4de0–#d884ff`），严禁主体出现纯蓝/天蓝 |

### 第二至五步：防抄作业单帧参考、止损与 `2×` 真实地砖 QA

- **单帧防抄作业协议**：永远先画 `loco`（待机/行走/受击）作为锚点，审核通过后用 `crop-ref` 裁出 **1 张干净的 `512×512` 单格帧** 作为后续所有动作表的唯一参考图。**严禁把整张 `4×4` 网格图喂给 AI 做参考**——否则 AI 会直接复制旧网格壳子，连裁边瑕疵一起抄进每一张新表。
- **按成本分诊止损**：16 帧里如果只有 1～3 帧丢武器、轻微裁边或动作顺序颠倒，不要整张推倒重抽——直接锁图，在预处理/代码里用 **跳帧/重排序列**（如 `F11→F12→F14→F13→F15→F16`）或单格水平翻转精准修复。
- **零依赖抠图与强制质检**：角色/首领走边界漫水填充（保护内部颜色），闭合光环/法阵走全局抠背景（打通环内镂空），最近邻缩放保持硬像素边缘，输出强制满足 `semi=0 / spill=0`，并生成 `2×` 真实地砖 QA 拼图肉眼终审。

<details>
<summary><b>点击展开：塞维尔 160 帧本体 2× 真实地砖 QA 拼图全貌</b></summary>
<br/>
<div align="center">
  <img src="docs/assets/qa_seville_sheet.png" alt="塞维尔 2x 地砖 QA 拼图" width="760"/>
</div>
</details>

---

## 技能调用实录（Agent 触发与真实 CLI 输出）

### Agent 如何自动编排这套 Skill

> **用户指令示例：**  
> *「准备接入 160 帧长鞭主角（塞维尔）和苔藓洞窟双首领（孢子菇王、藤蔓女巫）。先测算幕布防撞色，再审计原始 2K 精灵表、裁出单帧参考图，并校验最终 PNG 是否满足零半透明和零溢色。」*

Agent 加载 `pixel-sprite-animation` 后，会自动按顺序调用内置脚本完成量化闭环：

```bash
# 1. 生图前测算概念图的最小 RGB 色距，推荐安全幕布
python3 skills/pixel-sprite-animation/scripts/audit_sheet.py pick-bg \
  --image concept_vine_witch.png

# 2. 对 2048x2048 原图执行逐格审计（四角纯色、跨格渗色、裁边、脚底漂移）
python3 skills/pixel-sprite-animation/scripts/audit_sheet.py raw \
  --sheet vamp_pro_loco_side_v1.jpg --grid 4 --bg green

# 3. 裁出 F01 (512x512) 单帧，作为后续动作表的唯一防抄作业参考图
python3 skills/pixel-sprite-animation/scripts/audit_sheet.py crop-ref \
  --sheet vamp_pro_loco_side_v1.jpg --grid 4 --index 0 --output ref_seville_single.png

# 4. 终审成品 PNG，严格校验 semi=0 与 spill=0
python3 skills/pixel-sprite-animation/scripts/audit_sheet.py png \
  --path qa_seville_body.png
```

### 真实生产环境终端输出

```text
SHEET: vamp_pro_loco_side_v1.jpg (2048x2048, 4x4 cell=512x512, bg=green)
CORNERS RGB: [(0, 254, 0), (0, 254, 0), (0, 252, 3), (3, 254, 1)]
SEAM BLEED: H=[] V=[]
  F01 (idx  0): L= 64 R=152 T= 24 B= 16 | h=472 y1=495 cov=29.6%
  F02 (idx  1): L= 72 R=152 T= 32 B= 16 | h=464 y1=495 cov=31.4%
  ...
  F15 (idx 14): L= 48 R= 96 T= 72 B= 16 | h=424 y1=495 cov=33.4%
  F16 (idx 15): L= 32 R= 64 T=152 B= 16 | h=344 y1=495 cov=32.4%
FOOT BASELINE y1: min=479 max=495 span=16px

CROPPED F01 (idx 0) -> ref_seville_single.png (512x512, 197848B)
[PASS] qa_seville_body.png          | 824x1368 | opaque=1127232 | semi=0 | spill=0
```

---

## 高频翻车与止损红线表

| 翻车现象 | 真实根因 | 本 Skill 强制规范 |
|---|---|---|
| **整张表抄旧网格** | 把 `4×4` 整表喂给 AI 当参考图 | 必须用 `crop-ref` 裁出单格 `512×512` 作为唯一参考图 |
| **角色边缘泛绿/泛紫边** | AI 加了外发光/抗锯齿导致幕布色渗入边缘 | 强制 `1px` `#000000` 硬描边、禁外发光、窄边缘去溢色 + `semi=0 / spill=0` 验收 |
| **光环内部镂空抠不掉** | 边界漫水填充进不去闭合圆环内部 | 光环/法阵切换全局色键打孔模式，环宽占比锁在 `12%–18%` |
| **跑动/攻击时脚底上下飘** | AI 原图各行脚底 `y1` 漂移 16–30px | 量化检测 `y1` 跨度，预处理统一锁定脚底基准线（`y=61` / `y=123`） |
| **实机出现双武器重影** | 引擎仍把程序绘制武器叠在烘焙动作帧上 | 角色烘焙动作帧接入时同步开启 `hideWpn` 防重影标记 |

---

## 实战落地项目

本 Skill 完整服务于方寸山工作室开发的暗黑像素动作肉鸽 **《重生之我在异世界打地牢》（RESTART）**，已支撑 **820+ 张像素资产**实装落地，覆盖 6 大主题地牢、6 名可操控主角、普通/地狱双形态首领与纯帧武器特效。

<div align="center">
  <img src="docs/assets/ingame_boss_fight.png" alt="重生之我在异世界打地牢 实机首领战" width="840"/>
  <br/>
  <sub><i>1280×720 实机战斗画面：苔藓洞窟地狱孢子菇王双首领战，含 2×2 旋转光环与 16-bit 像素光影。</i></sub>
</div>

---

## 安装方式

```bash
npx skills add Mitokoyo/pixel-sprite-animation --skill pixel-sprite-animation
```

也可以直接将 `skills/pixel-sprite-animation/` 复制到你的 Agent 技能目录（如 `~/.agents/skills/`、`~/.codex/skills/` 或 `.claude/skills/`）。

## 仓库结构

```text
pixel-sprite-animation/
├── README.md                                  # 英文主页
├── README_CN.md                               # 简体中文主页
├── docs/assets/                               # 主页展示图、像素 GIF 与 QA 样张
└── skills/pixel-sprite-animation/
    ├── SKILL.md                               # Skill 主入口
    ├── references/sheet-specs-and-pitfalls.md # 规格表、对齐策略与避坑手册
    └── scripts/audit_sheet.py                 # pick-bg / raw / crop-ref / png
```

## 环境要求

- **Python 3.10+**（仅使用标准库，零 `pip` 依赖）
- **FFmpeg / ffprobe**（图像解码兜底）
- **ImageMagick (`magick`)** 可选——安装后优先用于高速解码

## 开源协议

[MIT](./LICENSE)
