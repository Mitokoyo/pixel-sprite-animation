# pixel-sprite-animation

An Agent Skill for end-to-end 16-bit pixel-art sprite-sheet and frame-animation production — distilled from a real pixel-art game pipeline. Every red line here comes from an actual failed sheet and rework round.

从真实像素游戏生产管线沉淀的像素帧动画制作 Skill：每条红线都来自实际翻车与返工。

## What's inside

Six-step pipeline:

1. **Chroma-key routing** — compute minimum color distance first, then pick green / magenta / blue background to avoid collisions
2. **Anti-copycat protocol** — loco anchor first, then single-cell 512×512 crop as the only reference (never feed a full 4×4 sheet, it gets cloned as a shell)
3. **Sheet specs** — 160-frame hero / 100-frame boss / 32-frame mob / 2×2 fine 90°-rotating aura rings, with prompt red lines
4. **Audit & salvage** — pixel inspection plus a frame-skip / reorder / partial-mirror stop-loss table
5. **Keying & alignment** — zero-dependency boundary flood-fill / global hole-punch, foot / edge / geometric-center alignment, 2× tiled-ground QA composite
6. **Packaging** — idempotent packing, `hideWpn` anti-ghosting, Safari high-frame-rate red lines

**`scripts/audit_sheet.py`** — `pick-bg` recommends a background by minimum color distance and collision count; `raw` checks each cell of a 2K sheet (corner background, cross-cell bleed, edge cropping, foot drift, area ratio); `crop-ref` crops one cell to a 512×512 single-frame reference; `png` verifies output strictly reaches `semi=0 / spill=0`.

Layout:

```
skills/pixel-sprite-animation/
├── SKILL.md                                  # main entry
├── references/sheet-specs-and-pitfalls.md    # spec tables, alignment strategy, pitfall list
└── scripts/audit_sheet.py                    # pick-bg / raw / crop-ref / png
```

## Install

```bash
npx skills add Mitokoyo/pixel-sprite-animation --skill pixel-sprite-animation
```

Or copy `skills/pixel-sprite-animation/` into your agent's skills directory (e.g. `~/.agents/skills/`, `~/.codex/skills/`, `.claude/skills/`).

## Requirements

- Python 3.10+ (standard library only)
- FFmpeg / ffprobe (image-decoding fallback)
- ImageMagick (`magick`) optional — preferred image decoder when present
