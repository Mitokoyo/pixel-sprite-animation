<div align="center">

# pixel-sprite-animation

**End-to-end 16-bit pixel-art sprite-sheet & frame-animation production workflow for AI coding agents.**

*Distilled from a real dark-fantasy pixel-art action roguelite pipeline (**820+ shipped pixel assets**). Every redline here comes from an actual failed sheet and rework round.*

**English** | [简体中文](./README_CN.md)

`Agent Skill` · `Python 3.10+ (stdlib only)` · `QA Redline: semi=0 / spill=0` · `MIT License`

<br/>

![Hero Showcase](docs/assets/hero_showcase.png)

</div>

---

## Live Animation Demos (Real Game Assets)

All animations below were generated as raw `2048×2048` AI sprite sheets, audited pixel-by-pixel by `audit_sheet.py`, chroma-keyed with zero semi-transparent or halo pixels (`semi=0 / spill=0`), foot-aligned, and verified on `2×` real dungeon floor tiles:

<div align="center">

| 160-Frame Hero Combo (`64×64` → `2×`) | 100-Frame Boss + `2×2` Rotating Aura (`128×128`) | Pure-Frame Combat VFX (`2×2`) |
| :---: | :---: | :---: |
| ![Seville Whip Combo](docs/assets/demo_seville_whip.gif) | ![Boss and Aura](docs/assets/demo_boss_aura.gif) | ![Bloodmoon VFX](docs/assets/demo_bloodmoon_vfx.gif) |
| *Seville whip combo · foot-locked* | *Spore King slam + 9→12→3→6 o'clock ring* | *Bloodmoon pact · bat vortex · crimson burst* |

</div>

---

## End-to-End 6-Stage Pipeline

![Pipeline Overview](docs/assets/pipeline_before_after.png)

```mermaid
flowchart LR
    S1["1. Chroma Routing<br/>pick-bg RGB distance"] --> S2["2. Loco Anchor<br/>crop-ref 512×512"]
    S2 --> S3["3. Prompting<br/>4×4 Actions & 2×2 VFX"]
    S3 --> S4["4. Pixel + Visual Audit<br/>raw check & salvage"]
    S4 --> S5["5. Keying & Align<br/>semi=0 / spill=0 + 2× QA"]
    S5 --> S6["6. Runtime Pack<br/>hideWpn & Safari rules"]
```

### Stage 1: Anti-Collision Chroma-Key Routing

Never default to green screen by habit. Before writing prompts, measure the subject's minimum RGB distance to `#00FF00` (green), `#FF00FF` (magenta), and `#0000FF` (blue):

![Chroma-Key Routing](docs/assets/chroma_routing.png)

| Subject Palette | Required Solid Background | Protection Rule |
|---|---|---|
| Crimson / black / bone / iron / silver (zero bright green) | **Pure Green `#00FF00`** | Default track; forbid bright/yellow-green in subject |
| Green foliage / poison / emerald eyes (zero magenta) | **Pure Magenta `#FF00FF`** | Protect dark wine-red (`B < 90`) during despill |
| Both green foliage AND purple/lavender flowers or spores | **Pure Blue `#0000FF`** | Lock purple flowers to warm lavender (`#9b4de0–#d884ff`); forbid pure blue |

### Stage 2–5: Anti-Copycat Reference, Salvage Triage & `2×` Tiled-Ground QA

- **Single-frame anti-copycat protocol**: Generate the `loco` sheet first, then crop **1 clean `512×512` single cell** (`crop-ref`) as the sole reference for all remaining action sheets. Never feed a full `4×4` grid sheet back as reference — AI models will clone the grid layout and copy clipped edges across every sheet.
- **Stop-loss salvage over blind redraws**: If 1–3 frames in a 16-frame sheet miss a weapon, clip an edge, or invert order, lock the sheet and fix it surgically via a frame-skip/reorder table (e.g., `F11→F12→F14→F13→F15→F16`) or single-cell prep transforms instead of burning retries.
- **Strict binary alpha & zero despill halo**: Border flood-fill keying for characters/bosses, global chroma keying for closed aura rings (punching out interior holes), nearest-neighbor downsampling, and mandatory `2×` real-ground QA contact sheets.

<details>
<summary><b>Click to inspect full 160-frame Hero 2× Tiled-Ground QA Contact Sheet (Seville)</b></summary>
<br/>
<div align="center">
  <img src="docs/assets/qa_seville_sheet.png" alt="Seville 2x QA Sheet" width="760"/>
</div>
</details>

---

## Skill Invocation in Action (Real Agent Session & CLI Output)

### How an Agent Triggers & Orchestrates the Skill

> **User prompt:**  
> *"We need a 160-frame whip hero (Seville) and two 100-frame Moss Cavern bosses (Spore King & Vine Witch). Check background color collisions, audit the raw 2K sheets, crop the anchor reference, and verify zero chroma spill on the processed PNGs."*

The agent automatically loads `pixel-sprite-animation` and executes the exact audit sequence:

```bash
# 1. Measure minimum RGB distance on concept art before prompting
python3 skills/pixel-sprite-animation/scripts/audit_sheet.py pick-bg \
  --image concept_vine_witch.png

# 2. Audit raw 2048x2048 AI sheets for corner RGB, seam bleed, edge clipping, and foot baseline drift
python3 skills/pixel-sprite-animation/scripts/audit_sheet.py raw \
  --sheet vamp_pro_loco_side_v1.jpg --grid 4 --bg green

# 3. Crop F01 (512x512) as the sole anti-copycat reference for remaining action sheets
python3 skills/pixel-sprite-animation/scripts/audit_sheet.py crop-ref \
  --sheet vamp_pro_loco_side_v1.jpg --grid 4 --index 0 --output ref_seville_single.png

# 4. Verify exported PNGs strictly satisfy semi=0 and spill=0
python3 skills/pixel-sprite-animation/scripts/audit_sheet.py png \
  --path qa_seville_body.png
```

### Real CLI Audit Output (from Production Run)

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

## Hard-Won Pitfalls & Fixes

| Failure Mode | Root Cause | Rule Enforced by This Skill |
|---|---|---|
| **Grid copycatting** | Feeding a full `4×4` sheet as visual reference | Always `crop-ref` a single `512×512` cell from `loco` as the only reference |
| **Green/magenta edge halo** | AI soft glow / anti-aliasing bleeding into chroma background | Enforce `1px` `#000000` hard outline, zero outer bloom, narrow despill, `semi=0 / spill=0` |
| **Hollow aura rings stay opaque** | Border flood-fill cannot reach enclosed ring interiors | Switch closed rings & magic circles to global chroma hole-punch keying |
| **Floating / jittering feet** | Raw AI cells drift 16–30px vertically across rows | Measure `y1` foot baseline and lock to unified anchor (`y=61` / `y=123`) |
| **Weapon ghosting in game** | Engine still draws procedural weapon on top of baked action frames | Pair baked hero action frames with `hideWpn` runtime flag |

---

## Built with This Skill

This workflow powers the dark-fantasy pixel-art action roguelite **《重生之我在异世界打地牢》 (RESTART)** by Fangcun Studio — shipping **820+ pixel assets** across 6 dungeons, 6 playable heroes, dual-tier bosses, and frame-animated combat VFX.

<div align="center">
  <img src="docs/assets/ingame_boss_fight.png" alt="RESTART In-Game Boss Fight" width="840"/>
  <br/>
  <sub><i>Live 1280×720 in-game capture: Hell Spore King dual boss battle with 2×2 rotating aura rings and 16-bit pixel lighting.</i></sub>
</div>

---

## Install

```bash
npx skills add Mitokoyo/pixel-sprite-animation --skill pixel-sprite-animation
```

Or copy `skills/pixel-sprite-animation/` directly into your agent's skills directory (e.g., `~/.agents/skills/`, `~/.codex/skills/`, or `.claude/skills/`).

## Repository Layout

```text
pixel-sprite-animation/
├── README.md                                  # English homepage
├── README_CN.md                               # 简体中文主页
├── docs/assets/                               # Showcase images, GIFs & QA sheets
└── skills/pixel-sprite-animation/
    ├── SKILL.md                               # Main agent workflow entry
    ├── references/sheet-specs-and-pitfalls.md # Spec tables, anchors & pitfall handbook
    └── scripts/audit_sheet.py                 # pick-bg / raw / crop-ref / png
```

## Requirements

- **Python 3.10+** (standard library only — zero `pip` dependencies)
- **FFmpeg / ffprobe** (image-decoding fallback)
- **ImageMagick (`magick`)** optional — preferred fast decoder when installed

## License

[MIT](./LICENSE)
