---
name: pixel-sprite-animation
description: >-
  End-to-end 16-bit pixel-art sprite-sheet and frame-animation production
  workflow (AI 2K sprite-sheet generation -> pixel & visual audit ->
  chroma-keying & foot alignment -> 2x tiled-ground QA -> game integration).
  Covers anti-collision chroma-key color routing (#00FF00 / #FF00FF / #0000FF),
  single-frame reference anti-copycat protocol, 4x4 character/boss/mob & 2x2
  VFX/aura prompt specs, bad-frame skip/reorder tables, zero-dependency keying
  with semi=0/spill=0 enforcement, and runtime rendering redlines. Use whenever
  planning, prompting, auditing, chroma-keying, aligning, or integrating 2D
  pixel frame animations, sprite sheets, or VFX sheets.
---

# Pixel Sprite Animation Production Workflow

Battle-tested 6-stage pipeline for producing commercial 16-bit dark-fantasy
pixel frame animations (160-frame heroes, 100-frame bosses, 32-frame mobs,
animated props, and 2×2 VFX / aura rings) using 2K sprite-sheet generation
(e.g., Google Flow Nano Banana 3, `2048×2048`) and zero-dependency Python +
ImageMagick/FFmpeg preprocessing.

Load [sheet-specs-and-pitfalls.md](./references/sheet-specs-and-pitfalls.md)
for category specs, prompt rules, anchor alignment strategies, and pitfall fixes.
Run [audit_sheet.py](./scripts/audit_sheet.py) for quantitative color-distance
checks, raw sheet auditing, single-frame reference cropping, and processed PNG
`semi=0 / spill=0` verification.

---

## Stage 1: Anti-Collision Chroma-Key Routing (BEFORE Prompting)

Never pick a green screen by habit. Measure the character/concept art's minimum
RGB distance to `#00FF00` (green), `#FF00FF` (magenta), and `#0000FF` (blue)
first:

```bash
python3 ~/.agents/skills/pixel-sprite-animation/scripts/audit_sheet.py pick-bg \
  --image <concept_art.png>
```

| Subject Palette | Required Solid Background | Keying Protection Note |
|---|---|---|
| Red / brown / bone / iron / dark purple / cyan-blue (zero bright green) | **Pure Green `#00FF00`** | Default choice; forbid bright/yellow-green pixels in subject |
| Green foliage / poison / emerald eyes / teal (zero magenta/pink) | **Pure Magenta `#FF00FF`** | Protect dark wine-red (`B < 90`) during despill |
| BOTH green foliage/eyes AND purple/lavender flowers/spores | **Pure Blue `#0000FF`** | Lock purple flowers to warm lavender (`#9b4de0–#d884ff`); forbid pure/sky blue in subject |

---

## Stage 2: Anchor First + Single-Frame Reference Protocol

1. **Generate the `loco` (idle + walk + hurt/stun) sheet FIRST** as the visual
   anchor, feeding only the single concept art image.
2. **NEVER feed a `4×4` grid sheet as a reference image** for subsequent sheets!
   Feeding a `4×4` grid triggers severe grid copycatting (repeating old rows,
   copying clipped edges across every sheet).
3. Once the `loco` anchor passes review, crop **1 clean `512×512` single cell**
   (usually F1 or F2) on its solid background and use THAT single image as the
   sole reference for all remaining action sheets:
   ```bash
   python3 ~/.agents/skills/pixel-sprite-animation/scripts/audit_sheet.py crop-ref \
     --sheet <loco_anchor.jpg> --grid 4 --index 0 --output <ref_single.png>
   ```

---

## Stage 3: Prompting Rules (4×4 Actions & 2×2 VFX/Auras)

Read [sheet-specs-and-pitfalls.md](./references/sheet-specs-and-pitfalls.md)
for exact frame allocations and prompt structure. Always enforce:
- **Hard pixel discipline**: 16-bit hard-edge crisp pixels, `1px` pure-black hard
  outline (`#000000`), ZERO anti-aliasing, ZERO soft glow/outer bloom (glow
  bleeds chroma color into edges), ZERO grid lines/borders/numbers/ground
  shadows.
- **Safety margins**: Require `≥15%` solid-color margin on all 4 sides of every
  cell so raised weapons, leaps, and slash arcs never clip cell edges.
- **No engine-owned projectiles or clones**: Forbid long laser beams crossing
  cell borders, ground circles, minions, or decoy clones inside character sheets
  (spawn those in code).
- **Aura rings (`2×2`)**: Keep slender transparent ring coverage at **`12%–18%`**
  (never thick rubber donuts), `1px` hard dark outline, strict **`9 → 12 → 3 → 6
  o'clock`** 90° clockwise rotation, and zero character body inside.

---

## Stage 4: Quantitative Pixel Audit + Visual Cell-by-Cell Review

Always combine pixel measurement with visual inspection (for bulk multi-sheet
audits in long sessions, delegate visual inspection to a read-only subagent
returning concise text findings):

1. **Run quantitative audit on every raw `2048×2048` sheet**:
   ```bash
   python3 ~/.agents/skills/pixel-sprite-animation/scripts/audit_sheet.py raw \
     --sheet <raw_sheet.jpg> --grid 4 --bg green
   ```
   Check:
   - `2048×2048` exact resolution & pure corner background RGB.
   - `CLIP[T/B/L/R]` = 0 on critical frames (raised sword / leap / slash tip).
   - Zero cross-cell bleed (`BLEED=0`).
   - Consistent foot baseline `y1` across rows (flag floating/shrunken frames).
2. **Triage by cost — prefer surgical code/prep fixes over wasteful redraws**:
   - **Direct Pass / Lock**: All core frames clean.
   - **Usable with Fix (Lock)**: 1–3 bad frames (missing weapon, edge clip,
     flipped facing, wrong order) → record an explicit **frame-skip / reorder
     sequence** (e.g., skip F7/F13, reorder 360° spin `F11→F12→F14→F13→F15→F16`)
     or single-cell prep fix (e.g., horizontal flip specific cells, shift row
     foot baseline, paint 2px glowing eyes).
   - **Redraw (Max 2 retries → `_v3`)**: Fatal identity drift (wrong boss
     tier, exposed face on pure-back sheet, missing weapon across an entire
     loop, or grid copycatting).

---

## Stage 5: Zero-Dependency Preprocessing & 2× Tiled-Ground QA

Build or update a reproducible preprocessing script (Python stdlib + `magick` or
`ffmpeg` — zero external pip dependencies):

1. **Keying & Despill**:
   - Use **border flood-fill keying** by default for characters/bosses (protects
     interior colors); switch to **global chroma keying** for closed rings,
     magic circles, and aura effects so enclosed background holes inside the
     ring become 100% transparent.
   - Apply narrow-margin despill around edge pixels so zero green/magenta/blue
     halo remains.
   - Hard-threshold alpha to binary (`0` or `255`): enforce **`semi_alpha == 0`**
     and **`chroma_spill == 0`** on every output PNG.
2. **Nearest-Neighbor Downsample & Anchor Alignment**:
   - Downsample via nearest-neighbor/point sampling to target cell size
     (`64×64` for heroes/mobs → `256×256` 4×4; `128×128` for bosses → `512×512`
     4×4; `128×128` or `192×192` for 2×2 VFX).
   - Choose the right alignment anchor per asset type (see reference doc):
     foot-bottom lock (`y=61` / `y=123`), backpack left-edge `x0+y1` (for
     asymmetric silhouettes), quadrant center (for floating rings/portals), or
     per-cell independent bottom-center.
3. **Verify outputs & build 2× real-ground QA contact sheet**:
   ```bash
   python3 ~/.agents/skills/pixel-sprite-animation/scripts/audit_sheet.py png \
     --path <output_dir_or_png>
   ```
   Composite all processed frames at `2×` nearest-neighbor scale onto an actual
   in-game floor tile background (NOT white/black/checkerboard) and visually
   inspect for hidden fringe halos, unkeyed enclosed holes, stray floating
   pixels, or jumping baselines.

---

## Stage 6: Idempotent Packaging & Runtime Integration Redlines

- **Idempotent asset packing**: Run the project's asset packer twice in a row
  and verify identical SHA-256 hashes across runs; keep dungeon-specific
  mobs/bosses/props in lazy-loaded packs so boot memory stays flat (`bootPng`
  unchanged unless truly global).
- **1:1 state & phase mapping**: Wire explicit frame sequences per state (`idle`,
  `run`/`walk`, `wind`, `act`, `rec`, `hurt`, `daze`, `intro`, `death`) using
  the audited skip/reorder table.
- **No duplicate static weapon overlays**: When a hero's weapon is drawn inside
  the animation frames, set `hideWpn: true` across ALL combat/idle/glide/dash
  paths so legacy paper-cutout weapons never render on top.
- **High-FPS rendering redlines (60–100fps Safari/Canvas)**:
  - ZERO new `ctx.filter`, ZERO new `ctx.shadowBlur`, ZERO per-frame offscreen
    canvas allocation or `createRadialGradient` inside draw loops.
  - Pre-slice sprites once on dungeon/boot load and clear cached references on
    dungeon unload to prevent memory leaks.
