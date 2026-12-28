# Pixel Sprite Sheet Specs, Alignment & Pitfall Reference

Production specifications and real-world fixes distilled from shipping hundreds
of 16-bit pixel sprite sheets.

---

## 1. Category Target Specifications

| Asset Category | Raw Sheet | Grid | Final Sheet | Cell Size | Anchor / Baseline | Notes |
|---|---|---|---|---|---|---|
| **Hero 160-Frame Pro** | `2048×2048` | `4×4` (×10 sheets) | `256×256` | `64×64` | Foot bottom `y=61` | Weapon drawn in-frame (`hideWpn: true`); separate `loco_side/front/back`, `combo`, `heavy`, `air_spin`, `skill`, `state`, `combat_front/back` |
| **Boss 100-Frame Pro** | `2048×2048` | `4×4` (×6 sheets) | `512×512` | `128×128` | Foot bottom `y=123` | `intro`, `loco` (idle 6 + walk 6 + hurt 2 + stun 2), 3 signature skill sheets, `death` (ends on static corpse) |
| **Boss Aura Ring** | `2048×2048` | `2×2` (×1 sheet) | `256×256` | `128×128` | Cell center (locked) | 2:1 isometric ellipse, `12%–18%` slender pixel coverage, `9→12→3→6 o'clock` 90° clockwise rotation, global chroma key |
| **Mob 32-Frame (`hd2`)** | `2048×2048` | `4×4` (×2: `base`+`atk`) | `256×256` | `64×64` | Foot bottom `y=61` | `base`: idle/move/hurt; `atk`: wind/act/rec; document `flipX` if native facing is left vs right |
| **Animated Prop / Trap** | `2048×2048` | `2×2` or `4×4` | `128×128` / `256×256` | `64×64` | Bottom-center lock | Stagger phase by world `(tx, ty)` hash so identical props breathe out of sync |
| **Combat VFX / Slash** | `2048×2048` | `2×2` | `256×256`–`384×384` | `128×128`–`192×192` | Impact center | Global chroma key for closed rings/bursts; strip isolated edge stray pixels |

---

## 2. Chroma-Key Color Routing & Formulas

Always measure minimum RGB Euclidean distance on the concept art first via
`audit_sheet.py pick-bg`:

- **Green Screen (`#00FF00`)**:
  - Background test: `g >= 130 and (g - max(r, b)) >= 52`
  - Despill: clamp `g` toward `max(r, b) + 3` on border fringe pixels where `g - max(r, b) > threshold`.
- **Magenta Screen (`#FF00FF`)**:
  - Background test: `r >= 165 and b >= 155 and (min(r, b) - g) >= 55`
  - Critical protection: **preserve dark wine-red / crimson cloaks and red eyes** (`b < 90` must never be keyed or despilled!).
- **Blue Screen (`#0000FF`)**:
  - Background test: `b >= 145 and (b - max(r, g)) >= 55`
  - Critical protection: keep purple/violet flowers warm-shifted (`#9b4de0–#d884ff`, with healthy `R`) so they stay far from pure blue (`R≈0, G≈0, B≈255`).

### Flood-Fill vs Global Keying
- **Border Flood-Fill (BFS from cell edges)**: Default for solid characters,
  bosses, and props. Prevents punching holes inside clothes/eyes.
- **Global Keying (all pixels in cell)**: Mandatory for **aura rings, magic
  circles, whips/chains forming closed loops, and porous thorny bursts** where
  solid background color is trapped inside enclosed holes (e.g., 16 enclosed
  green pockets inside a thorn ring).

---

## 3. Alignment Anchor Strategies (Stop Frame Jitter!)

Different silhouettes require different anchors during cell normalization:

1. **Standard Foot-Bottom Lock (`y1 = target_y`, horizontal center by bbox)**:
   - Works for symmetric standing/walking heroes, mobs, and bipedal bosses.
2. **Fixed Edge Lock (`x0 + y1` anchor — NEVER bbox center!)**:
   - Mandatory for asymmetric silhouettes whose width changes during an animation
     (e.g., a wandering merchant carrying a huge backpack while extending a
     hand, or a blacksmith swinging a hammer out to one side). Centering by bbox
     makes the character slide sideways every time an arm extends!
3. **Quadrant / Geometric Center Lock**:
   - Mandatory for rotating aura rings, floating portals, and spinning orbs so
     they rotate smoothly without orbiting/wobbling.
4. **Head/Hat Center Lock (Cross-Sheet Seam)**:
   - When splicing frames from two versions (`v2` idle + `v3` run), align
     horizontally by hat/torso center rather than full weapon/scarf bbox so
     idle↔run transitions have zero horizontal jump.

---

## 4. Battle-Tested Pitfall Catalog & Surgical Fixes

| Symptom Found in Audit | Root Cause | Fast Surgical Fix (Instead of Blind Redraw) |
|---|---|---|
| Row 4 of multiple sheets looks identical & clips left edge | Fed a `4×4` grid sheet as reference image | Crop 1 clean `512×512` single frame from `loco` anchor and regenerate |
| 1–2 frames missing weapon or clipping cell edge | AI occasional glitch on extreme swings | Skip bad indices in animation sequence config (e.g., 13–14 frames out of 16) |
| 360° spin jumps 180° (`front → back → left`) | Out-of-order rotation cells | Reorder frame indices in code (`[10, 11, 13, 12, 14, 15]`) for true 90°/step |
| Attack cells face opposite direction on 3 frames | AI flipped facing mid-sheet | Horizontally mirror (`FLIP_LEFT_RIGHT`) ONLY those specific 0-based cells in prep script |
| Flat vertical cut line on one side of a 2×2 slash | Arc crossed the exact `x=1024` split line | Shift seam by a few px (e.g., `x=1020`) + apply stepped pixel taper on cut edge |
| Eyes flicker dark on Column 1 frames | Lighting drift on left column | Paint a crisp `2px` glowing eye dot (`#e6283c` / `#42f5ff`) on affected indices in prep script |
| One high-swing frame shrunk ~15% to fit cell top | Model scaled figure down to avoid top clip | Apply `1.15×` bottom-anchored draw scale on those 2–3 indices at runtime |
| Faint colored halo visible only in-game | Soft anti-aliased edge / bloom missed on white preview | Re-key with tighter fringe pass (`semi=0`, `spill=0`) and verify on **2× dark in-game floor tile** |
| Legacy paper weapon overlaps new 160-frame hero | Fallback weapon draw branch lacked `!hideWpn` guard | Gate EVERY weapon/handle draw call with `if (!hideWpn)` and add a spy test asserting `drawHandle === 0` |
