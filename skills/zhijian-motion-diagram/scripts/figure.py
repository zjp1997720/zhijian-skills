"""规格 → SVG：固定骨架（眉题、结论标题、图解、结论句）+ 一种结构。"""
from __future__ import annotations

from core import INNER, M, SpecError, W, Fig, balance, glyphs, load_theme
from primitives import BUILDERS
from rich import RICH, RICH_MAX_KB

TITLE_SIZE = 24


def contrast(a: str, b: str) -> float:
    def lum(h):
        rgb = [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]
        lin = [c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4 for c in rgb]
        return 0.2126 * lin[0] + 0.7152 * lin[1] + 0.0722 * lin[2]
    la, lb = sorted((lum(a), lum(b)), reverse=True)
    return (la + 0.05) / (lb + 0.05)


def build_figure(spec: dict, theme_name: str) -> dict:
    theme = load_theme(spec.get("theme", theme_name))
    typ = spec.get("type")
    if typ in RICH:
        from free import compile_svg  # 延迟导入：free 依赖 build
        svg, qa, meta = compile_svg(RICH[typ](spec, theme), theme["displayFont"])
        return {"svg": svg, "qa": qa, "dur": meta["dur"], "mode": "build", "theme": theme["name"], "brand": theme["brand"],
                "title": spec["title"], "conclusion": spec["conclusion"].replace("[[", "").replace("]]", ""), "type": typ,
                "max_kb": RICH_MAX_KB, "free": True}
    if typ not in BUILDERS:
        raise SpecError(f"type 只能是 {sorted(BUILDERS) + sorted(RICH)}，收到 {typ!r}")
    title, conclusion = spec.get("title"), spec.get("conclusion")
    if not title or not conclusion:
        raise SpecError("每张图都要有 title（结论式标题）和 conclusion（结论句）")
    f = Fig(spec, theme)
    y = 28
    if spec.get("kicker"):
        f.add(f.text(spec["kicker"], W / 2, y, 12, theme["faint"], anchor="middle"))
    _, tw = glyphs(title, theme["displayFont"], TITLE_SIZE, W / 2, 62)
    if tw > INNER:
        raise SpecError(f"标题「{title}」宽 {tw:.0f}px，超过 {INNER}px；控制在 13 个汉字内")
    f.add(f.display(title, W / 2, 60, TITLE_SIZE, theme["text"]))
    f.add(f.line(M, 76, W - M, 76))
    bottom = BUILDERS[typ](f, spec, 76)
    y = bottom + 14
    f.add(f.line(M, y, W - M, y))
    lines = balance(conclusion, 15, INNER)
    if len(lines) > 2:
        raise SpecError(f"结论句超过两行：{conclusion}")
    y += 26
    for ln in lines:
        f.add(f.text(ln, W / 2, y, 15, theme["text"], 600, "middle"))
        y += 23
    svg, qa, dur = f.render(y - 23 + 20)
    return {"svg": svg, "qa": qa, "dur": dur, "mode": f.mode, "theme": theme["name"], "brand": theme["brand"],
            "title": title, "conclusion": conclusion, "type": typ}
