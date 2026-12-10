# zhijian-motion-diagram changelog

## 1.1.0 (2026-12-10)

- Feature: Heavy data-driven templates `pulse` (calendar heatmap sweep, rolling total, per-period ranking race with leader color and an automatic biggest-jump callout) and `flow` (particles from sources through a hub to sinks, density by per-period data, leader highlight, hub pulse, per-period strip).
- Feature: `examples/rich.json` with two real-data showcase figures; both pass every gate in all three themes.
- Gates: heavy templates get their own 160KB budget; other structures keep 30KB and free composition 40KB.
- Tests: rendered checks for both templates in every theme, data-error messages, budget isolation, and race without calendar.
- Docs: field reference for `pulse` and `flow`, structure-choice rows, and README proof figures.

## 1.0.0 (2026-12-09)

- Initial governed release of `zhijian-motion-diagram`.
- Feature: Six spec-driven structures (`sequence`, `timeline`, `stack`, `route`, `cycle`, `bars`) build inline animated SVG diagrams plus static PNGs from a JSON spec.
- Feature: Free composition compiles hand-written SVG drafts through the same gates; four original examples (`parallel`, `compress`, `loop`, `evidence`).
- Feature: Hard gates for the tag and animation whitelist, 12px phone text, text overflow, overlap and line collisions, a 2-second final hold, stripped-equals-final, and per-figure size.
- Portability: Font, Chromium, and optional brand-controller lookup use `ZHIJIAN_FONT_DIR`, `ZHIJIAN_CHROMIUM`, and `ZHIJIAN_BRAND_CONTROL` with cross-platform fallbacks; without a brand controller the brand gate is skipped.
- Tests: Browser-free contract suite (`tests/test_contract.py`) for CI and the full rendered gate suite (`tests/test_gates.py`).
- Docs: Bilingual proof-led documentation and canonical installation instructions.
