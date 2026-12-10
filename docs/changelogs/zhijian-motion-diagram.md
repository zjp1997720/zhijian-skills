# zhijian-motion-diagram changelog

## 1.0.0 (2026-12-09)

- Initial governed release of `zhijian-motion-diagram`.
- Feature: Six spec-driven structures (`sequence`, `timeline`, `stack`, `route`, `cycle`, `bars`) build inline animated SVG diagrams plus static PNGs from a JSON spec.
- Feature: Free composition compiles hand-written SVG drafts through the same gates; four original examples (`parallel`, `compress`, `loop`, `evidence`).
- Feature: Hard gates for the tag and animation whitelist, 12px phone text, text overflow, overlap and line collisions, a 2-second final hold, stripped-equals-final, and per-figure size.
- Portability: Font, Chromium, and optional brand-controller lookup use `ZHIJIAN_FONT_DIR`, `ZHIJIAN_CHROMIUM`, and `ZHIJIAN_BRAND_CONTROL` with cross-platform fallbacks; without a brand controller the brand gate is skipped.
- Tests: Browser-free contract suite (`tests/test_contract.py`) for CI and the full rendered gate suite (`tests/test_gates.py`).
- Docs: Bilingual proof-led documentation and canonical installation instructions.
