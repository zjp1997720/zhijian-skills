"""硬检查：结构白名单在 Python 里查，几何和动画在 Chromium 里实测。"""
from __future__ import annotations

import io
import os
import re
import xml.etree.ElementTree as ET
from pathlib import Path

from PIL import Image, ImageChops

from core import W, strip_animation
from figure import contrast

ALLOWED_TAGS = {"svg", "g", "rect", "line", "circle", "path", "text", "tspan", "animate", "animateTransform"}
ALLOWED_ANIM_ATTRS = {"opacity", "transform"}
MIN_FONT, MIN_HOLD, MAX_KB = 12, 2.0, 30
FREE_MAX_KB = 40  # 自由编排：判断字标题路径约 15KB，模板图解用不到这么多
PAGE = '<!doctype html><html><body style="margin:0;background:#fff;font-family:\'PingFang SC\',sans-serif">{}</body></html>'
MEASURE_JS = """() => {
  const out = [];
  for (const t of document.querySelectorAll('text')) {
    const b = t.getBoundingClientRect();
    let op = 1; for (let e = t; e && e.tagName !== 'svg'; e = e.parentElement) op *= parseFloat(getComputedStyle(e).opacity);
    out.push({s: t.textContent, l: b.left, r: b.right, t: b.top, b: b.bottom, op, box: t.getAttribute('data-box')});
  }
  return out;
}"""
# 文字压线：在文字框内撒点，问每条线和曲线的描边有没有碰到。字形路径（有填充）按文字框参与重叠检查。
COLLIDE_JS = """() => {
  const svg = document.querySelector('svg'), pt = svg.createSVGPoint(), hits = [], boxes = [];
  const lines = [...svg.querySelectorAll('line, path[fill="none"]')];
  const visible = (e) => { for (; e && e.tagName !== 'svg'; e = e.parentElement) if (parseFloat(getComputedStyle(e).opacity) < 0.01) return false; return true; };
  for (const t of svg.querySelectorAll('text')) {
    if (!visible(t)) continue;
    const b = t.getBoundingClientRect();
    for (const l of lines) {
      if (!visible(l)) continue;
      const m = l.getScreenCTM().inverse();
      let hit = false;
      for (let i = 0; i <= 12 && !hit; i++) for (let j = 1; j < 4 && !hit; j++) {
        pt.x = b.left + (b.right - b.left) * i / 12; pt.y = b.top + (b.bottom - b.top) * j / 4;
        hit = l.isPointInStroke(pt.matrixTransform(m));
      }
      if (hit) { hits.push(t.textContent); break; }
    }
  }
  for (const p of svg.querySelectorAll('path:not([fill="none"]):not([data-shape])')) {
    if (!visible(p)) continue;
    const b = p.getBoundingClientRect();
    boxes.push({s: '[标题或数字]', l: b.left, r: b.right, t: b.top, b: b.bottom, op: 1, box: null});
    for (const r of svg.querySelectorAll('rect[stroke]')) {
      if (!visible(r)) continue;
      const q = r.getBoundingClientRect();
      const inside = b.left >= q.left && b.right <= q.right && b.top >= q.top && b.bottom <= q.bottom;
      if (!inside && Math.min(b.right, q.right) - Math.max(b.left, q.left) > 0 && Math.min(b.bottom, q.bottom) - Math.max(b.top, q.top) > 0)
        hits.push('[标题或数字压住节点框]');
    }
  }
  return {hits, boxes};
}"""
SEEK_JS = "(t) => { const s = document.querySelector('svg'); s.pauseAnimations(); s.setCurrentTime(t); }"


def _build_no(path: Path) -> int:
    m = re.search(r"chromium-(\d+)", str(path))
    return int(m.group(1)) if m else 0


def browser_path() -> str | None:
    """ZHIJIAN_CHROMIUM → Playwright 缓存里最新的 Chromium；都没有返回 None，交给 Playwright 自带的 chromium。"""
    env = os.environ.get("ZHIJIAN_CHROMIUM")
    if env:
        return env
    home = Path.home()
    patterns = [
        (home / "Library/Caches/ms-playwright", "chromium-*/chrome-mac-arm64/Google Chrome for Testing.app/Contents/MacOS/Google Chrome for Testing"),
        (home / "Library/Caches/ms-playwright", "chromium-*/chrome-mac-x64/Google Chrome for Testing.app/Contents/MacOS/Google Chrome for Testing"),
        (home / "Library/Caches/ms-playwright", "chromium-*/chrome-mac/Chromium.app/Contents/MacOS/Chromium"),
        (home / ".cache/ms-playwright", "chromium-*/chrome-linux64/chrome"),
        (home / ".cache/ms-playwright", "chromium-*/chrome-linux/chrome"),
    ]
    for cache, pattern in patterns:
        hits = sorted(cache.glob(pattern), key=_build_no, reverse=True) if cache.is_dir() else []
        if hits:
            return str(hits[0])
    return None


def check_structure(svg: str, max_kb: float = MAX_KB) -> list[str]:
    issues = []
    root = ET.fromstring(svg)
    tags = {e.tag.split("}")[-1] for e in root.iter()}
    issues += [f"tag-not-allowed:{t}" for t in sorted(tags - ALLOWED_TAGS)]
    for a in re.findall(r'attributeName="([^"]+)"', svg):
        if a not in ALLOWED_ANIM_ATTRS:
            issues.append(f"anim-attr-not-allowed:{a}")
    for e in root.iter():
        if e.get("id"):
            issues.append("id-attribute")
            break
    for size in re.findall(r'font-size="([\d.]+)"', svg):
        if float(size) < MIN_FONT:
            issues.append(f"font-too-small:{size}")
    kb = len(svg.encode()) / 1024
    if kb > max_kb:
        issues.append(f"too-large:{kb:.1f}KB>{max_kb}KB")
    return issues


def check_theme(theme: dict) -> list[str]:
    pairs = [("text", "bg"), ("muted", "bg"), ("faint", "bg"), ("text", "node"), ("keyText", "keyFill"), ("text", "sunken")]
    return [f"contrast:{a}/{b}={contrast(theme[a], theme[b]):.2f}" for a, b in pairs if contrast(theme[a], theme[b]) < 4.5]


def _shot(page) -> Image.Image:
    return Image.open(io.BytesIO(page.locator("svg").screenshot())).convert("RGB")


def _diff_ratio(a: Image.Image, b: Image.Image) -> float:
    hist = ImageChops.difference(a, b).convert("L").histogram()
    return sum(hist[24:]) / (a.width * a.height)


def _same(a: dict, b: dict) -> bool:
    """同一处叠放的两层状态文字（如虚线态和实线态的“完成”）。"""
    return a["s"] == b["s"] and all(abs(a[k] - b[k]) < 1.5 for k in ("l", "r", "t", "b"))


def check_rendered(page, fig: dict, free: bool = False) -> tuple[list[str], dict, list[Image.Image]]:
    """返回 (问题, 指标, 联系图帧)。free：自由编排图，同位同字的状态叠层不算重叠。"""
    issues, dur = [], fig["dur"]
    page.set_content(PAGE.format(strip_animation(fig["qa"])))
    page.wait_for_timeout(120)
    texts = [t for t in page.evaluate(MEASURE_JS) if t["op"] > 0.01]
    static = _shot(page)
    collide = page.evaluate(COLLIDE_JS)
    issues += [f"text-on-line:{s}" for s in collide["hits"]]
    texts += collide["boxes"]
    for t in texts:
        if t["l"] < 6 or t["r"] > W - 6:
            issues.append(f"text-off-canvas:{t['s']}")
        if t["box"]:
            x, y, w, h = map(float, t["box"].split(","))
            if t["l"] < x + 1 or t["r"] > x + w - 1 or t["t"] < y or t["b"] > y + h:
                issues.append(f"text-out-of-box:{t['s']}")
    for i, a in enumerate(texts):
        for b in texts[i + 1:]:
            if free and _same(a, b):
                continue
            if min(a["r"], b["r"]) - max(a["l"], b["l"]) > 1 and min(a["b"], b["b"]) - max(a["t"], b["t"]) > 2:
                issues.append(f"text-overlap:{a['s']}|{b['s']}")
    page.set_content(PAGE.format(fig["svg"]))
    page.wait_for_timeout(80)
    step = 0.2
    times = [round(i * step, 2) for i in range(int(dur / step))]
    ratios, frames = [], []
    for t in times:
        page.evaluate(SEEK_JS, t)
        page.wait_for_timeout(15)
        img = _shot(page)
        ratios.append(_diff_ratio(img, static))
        frames.append(img)
    if max(ratios) < 0.001:
        issues.append("not-animated")
    settled = [r < 0.002 for r in ratios]
    best = run = 0
    for s in settled + settled:
        run = run + 1 if s else 0
        best = max(best, min(run, len(settled)))
    hold = round(best * step, 2)
    if fig["mode"] == "build":
        if hold < MIN_HOLD:
            issues.append(f"hold-too-short:{hold}s<{MIN_HOLD}s")
    elif max(ratios) > 0.08:
        issues.append(f"tour-content-moves:{max(ratios):.3f}")
    picks = [frames[int(len(frames) * p)] for p in (0.14, 0.3, 0.5)] + [static]
    return issues, {"dur": dur, "hold": hold, "max_change": round(max(ratios), 3), "kb": round(len(fig["svg"].encode()) / 1024, 1)}, picks
