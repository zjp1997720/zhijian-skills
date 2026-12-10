# Zhijian Motion Diagram

<p align="center">
  <img src="./assets/readme/hero.svg" width="100%" alt="Zhijian Motion Diagram: mid-animation frames of a figure converge on a complete static final frame, checked by hard gates">
</p>

<p align="center"><strong>Turn the claims in a finished article into inline animated SVG diagrams for WeChat, each with a static PNG twin and a hard-gated build.</strong></p>

<p align="center"><a href="./README.zh-CN.md">简体中文</a> · <a href="https://github.com/zjp1997720/zhijian-skills/tree/main/skills/zhijian-motion-diagram">Canonical source</a></p>

Use it when an article is already written and a few of its judgments — a before/after, a loop, a fan-out, a widening gap — read better as a diagram that moves only where the motion is the argument.

## Install

```bash
npx skills add zjp1997720/zhijian-skills --skill zhijian-motion-diagram
```

Install globally for one Harness:

```bash
npx skills add zjp1997720/zhijian-skills --skill zhijian-motion-diagram --agent claude-code --global --copy --yes
```

## Proof

**Heavy templates (new in 1.1.0).** Several things move at once, all driven by real data. The model fills in numbers; the script choreographs timing, particle density, leader changes, and the highlight. Specs: `skills/zhijian-motion-diagram/examples/rich.json`.

<table>
  <tr>
    <td width="50%"><img src="./assets/readme/example-pulse.png" width="100%" alt="Pulse example in Chinese: a half-year commit calendar lights up week by week while the total counts up and four work categories race by monthly totals; client delivery overtakes content in November"></td>
    <td width="50%"><img src="./assets/readme/example-flow.png" width="100%" alt="Flow example in Chinese: particles stream from five AI tools into one memory store and out into memory types month by month; the leading tool changes four times while memories keep growing"></td>
  </tr>
  <tr>
    <td><code>pulse</code> · calendar + ranking race · <a href="./assets/readme/example-pulse.svg">animated SVG</a></td>
    <td><code>flow</code> · particle flow through a hub · <a href="./assets/readme/example-flow.svg">animated SVG</a></td>
  </tr>
</table>

Four original free-composition examples (Chinese text, 360px phone width) ship in `skills/zhijian-motion-diagram/examples/free/`. Below are their static PNGs (identical to the final animation frame); open the SVG links to watch the animation, which GitHub plays inline.

<table>
  <tr>
    <td width="50%"><img src="./assets/readme/example-parallel.png" width="100%" alt="Parallel example in Chinese: five tasks queued one after another versus started together on parallel copies, so total time shrinks to the slowest task"></td>
    <td width="50%"><img src="./assets/readme/example-compress.png" width="100%" alt="Compress example in Chinese: earlier conversation in a nearly full context window becomes one summary block, the originals are archived, and space is freed"></td>
  </tr>
  <tr>
    <td>Queueing versus parallel copies · <a href="./assets/readme/example-parallel.svg">animated SVG</a></td>
    <td>Compress context into a summary · <a href="./assets/readme/example-compress.svg">animated SVG</a></td>
  </tr>
  <tr>
    <td><img src="./assets/readme/example-loop.png" width="100%" alt="Loop example in Chinese: read requirements, write code, run tests, revise; the first round fails and loops again, the second round passes and ships"></td>
    <td><img src="./assets/readme/example-evidence.png" width="100%" alt="Evidence example in Chinese: one question checked against web, documents, and memory; matching sources go into the answer, the lone mismatch is held as doubtful"></td>
  </tr>
  <tr>
    <td>Failed checks return to the agent loop · <a href="./assets/readme/example-loop.svg">animated SVG</a></td>
    <td>Three-way evidence, keep what agrees · <a href="./assets/readme/example-evidence.svg">animated SVG</a></td>
  </tr>
</table>

## Requirements

- [`uv`](https://docs.astral.sh/uv/). Scripts declare their own dependencies (`fonttools`, `pillow`, `playwright`, `pyyaml`); the first `uv run` downloads them from PyPI, later runs are offline.
- The LXGW WenKai font (霞鹜文楷, SIL OFL-1.1). It is **not bundled**; install it yourself from [lxgw/LxgwWenKai releases](https://github.com/lxgw/LxgwWenKai/releases) or with `brew install --cask font-lxgw-wenkai` on macOS. The scripts search `ZHIJIAN_FONT_DIR`, `~/Library/Fonts`, `/Library/Fonts`, `~/.local/share/fonts`, `~/.fonts`, and `/usr/share/fonts`.
- Chromium for rendering checks: `ZHIJIAN_CHROMIUM` if set, otherwise the newest Chromium in the Playwright cache, otherwise Playwright's bundled browser (`uvx playwright install chromium`).
- Optional brand gate: set `ZHIJIAN_BRAND_CONTROL` to a brand controller script. Without one the build reports `"finalize": "skipped"` and still passes.

## What It Does

- **Picks the few claims worth drawing.** It asks what a reader would lose if the point were written as a list; only size, loops, fan-outs, layers, and time gaps earn a figure. At most five per article.
- **Six spec-driven structures.** `sequence`, `timeline`, `stack`, `route`, `cycle`, and `bars` build from a short JSON spec with a claim title and a conclusion sentence.
- **Two heavy templates.** `pulse` (calendar heatmap + ranking race) and `flow` (particles through a hub) turn a series of per-period numbers into a dense multi-track animation. Weaker models only write the data.
- **Free composition for real changes.** When the claim is a change (before → shift → consequence), a hand-written SVG draft goes through the same compiler and gates.
- **Complete base state.** Delete every animation and the figure is still the full final frame, so platforms that drop animation lose only the motion.
- **Static twins.** Every figure also exports a PNG for platforms without inline SVG, and `embed.py` swaps `<!-- motion:<id> -->` markers for either form.

## How It Works

1. Write a spec (`references/spec.md`) or a free draft (`references/free-compose.md`).
2. `scripts/build.py` or `scripts/free.py` builds `figures/<id>.svg` and `.png`, plus `qa/contact.png`, `qa/preview.html`, and `qa/report.json`.
3. Hard gates run in Python and headless Chromium: tag and animation whitelist, text at least 12px on a phone, no text off-canvas or overlapping or sitting on lines, a final hold of at least 2 seconds, stripped equals final, and at most 30KB per figure (40KB for free composition, 160KB for heavy templates). Any failure exits non-zero.
4. Display titles are converted to LXGW WenKai glyph paths, so WeChat does not need web fonts.

```bash
uv run --script <skill-dir>/scripts/build.py spec.json -o out
uv run --script <skill-dir>/scripts/free.py draft.svg -o out
<skill-dir>/scripts/embed.py article.md --figures out/figures --to wechat -o article_motion.md
```

## Example Requests

```text
Use $zhijian-motion-diagram on this finished article: pick the claims that need a diagram and build them.
Turn the "before vs. after" paragraph into one animated figure and give me the static PNG too.
Write a free-composition draft showing the queue collapsing into parallel copies, then make it pass every gate.
```

## Safety or Limitations

- It does not lay out, inject, or publish articles. Pair it with `wechat-styler` for WeChat layout and injection.
- WeChat editor and draft storage were verified to keep inline SVG and the whitelisted SMIL animation; the production reader on every phone was not. Some iOS readers have dropped Latin text in mixed-language SVG, so check figures with English words after the first publish.
- The tag whitelist is intentionally narrow; widen it only after a saved draft reloads with the new feature intact.
- Brand themes (`zhijian-paper`, `zhijian-ink`) are worked examples of a brand system; copy a theme JSON to make your own.

## License

MIT — see [LICENSE](../../../skills/zhijian-motion-diagram/LICENSE). LXGW WenKai is licensed separately under the SIL Open Font License 1.1 and is not distributed with this Skill.
