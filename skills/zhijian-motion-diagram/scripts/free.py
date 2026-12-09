#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.11,<3.14"
# dependencies = ["fonttools", "pillow", "playwright", "pyyaml"]
# ///
"""自由编排：手写的 SVG 草稿 → 判断字转路径、压缩 → 同一套硬检查与品牌终检。用法：
  free.py <草稿.svg> [...] -o <输出目录> [--claims ...] [--boundary internal] [--no-brand]
草稿约定见 references/free-compose.md：viewBox 宽 360，标题写成 <text data-display="1">。
输出与 build.py 相同：figures/<id>.svg|png、qa/contact.png、qa/preview.html、qa/report.json。
"""
from __future__ import annotations

import argparse
import html
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from PIL import Image
from playwright.sync_api import sync_playwright

from build import brand_check
from core import FONT_STACK, SpecError, W, glyphs, load_theme, strip_animation
from gates import FREE_MAX_KB, MIN_FONT, PAGE, browser_path, check_rendered, check_structure

COORD = r"x|y|cx|cy|r|rx|ry|width|height|x1|x2|y1|y2"


def _round(m: re.Match) -> str:
    return f"{float(m.group(0)):.1f}".rstrip("0").rstrip(".")


def compile_svg(src: str, font: str) -> tuple[str, str, dict]:
    """返回 (发布用 SVG, QA 用 SVG, 元信息)。"""
    root = re.match(r"\s*<svg\b[^>]*>", src)
    if not root:
        raise SpecError("文件不是以 <svg> 开头")
    vb = re.search(r'viewBox="0 0 ([\d.]+) ([\d.]+)"', root.group(0))
    if not vb or float(vb.group(1)) != W:
        raise SpecError(f"viewBox 宽必须是 {W}（手机实际像素），收到 {vb.group(1) if vb else '无'}")
    titles = []

    def display(m: re.Match) -> str:
        attrs, s = m.group(1), m.group(2).strip()
        get = lambda k, d=None: (re.search(rf'\b{k}="([^"]+)"', attrs) or [None, d])[1]
        anchor = "middle" if get("text-anchor") == "middle" else "start"
        d, width = glyphs(s, font, float(get("font-size", 24)), float(get("x")), float(get("y")), anchor)
        if width > W - 40:
            raise SpecError(f"标题「{s}」宽 {width:.0f}px，超过 {W - 40}px；控制在 13 个汉字内")
        titles.append(s)
        op = f' opacity="{get("opacity")}"' if get("opacity") else ""
        return f'<path data-glyph="1" d="{d}" fill="{get("fill", "#141413")}"{op}/>'

    svg = re.sub(r'<text\b([^>]*\bdata-display="1"[^>]*)>([^<]*)</text>', display, src)
    if not titles:
        raise SpecError("缺判断式标题：写成 <text data-display=\"1\" ...>标题</text>")
    svg = re.sub(r"<!--.*?-->", "", svg, flags=re.S)
    svg = re.sub(r">\s+<", "><", svg).strip()
    svg = re.sub(r'\bd="([^"]*)"', lambda m: 'd="' + re.sub(r"-?\d+\.\d{2,}", _round, m.group(1)) + '"', svg)
    svg = re.sub(rf'\b({COORD})="(-?\d+\.\d{{2,}})"', lambda m: f'{m.group(1)}="{_round(re.match(r".+", m.group(2)))}"', svg)
    head = re.match(r"<svg\b[^>]*>", svg).group(0)
    new_head = re.sub(r'\s(width|height|font-family|style)="[^"]*"', "", head)
    new_head = new_head.replace("<svg", f"<svg style='display:block;width:100%;max-width:100%;height:auto;font-family:{FONT_STACK};'", 1)
    svg = svg.replace(head, new_head, 1)
    # QA 版：非字形的填充路径标成图形，不参与“标题压框”检查
    qa = re.sub(r'<path\b(?![^>]*data-glyph)(?![^>]*fill="none")', '<path data-shape="1"', svg)
    out = re.sub(r'\sdata-[a-z-]+="[^"]*"', "", svg)
    texts = [t for t in re.findall(r">([^<>]+)</t(?:ext|span)>", out) if t.strip()]
    dur = max((float(x) for x in re.findall(r'\bdur="([\d.]+)s"', out)), default=0)
    if not dur:
        raise SpecError("没有动画；不需要动就用模板出静图")
    durs = set(re.findall(r'\bdur="([\d.]+)s"', out))
    if len(durs) > 1:
        raise SpecError(f"所有动画要用同一个总周期 dur，收到 {sorted(durs)}")
    for kt, ks in re.findall(r'keyTimes="([^"]+)"[^>]*?keySplines="([^"]+)"', out):
        if len(ks.split(";")) != len(kt.split(";")) - 1:
            raise SpecError(f"keySplines 段数应为 keyTimes 点数减 1：{kt} / {ks}")
    return out, qa, {"title": "；".join(titles), "conclusion": " ".join(texts), "dur": dur}


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("drafts", nargs="+")
    ap.add_argument("-o", "--out", required=True)
    ap.add_argument("--claims", nargs="*", default=[])
    ap.add_argument("--boundary", choices=["public", "internal", "private"], default="public")
    ap.add_argument("--no-brand", action="store_true")
    args = ap.parse_args()
    out = Path(args.out)
    (out / "figures").mkdir(parents=True, exist_ok=True)
    (out / "qa").mkdir(parents=True, exist_ok=True)
    font = load_theme("zhijian-paper")["displayFont"]

    built, errors = [], []
    for d in map(Path, args.drafts):
        try:
            svg, qa, meta = compile_svg(d.read_text(encoding="utf-8"), font)
            built.append((d.stem, svg, qa, meta))
        except SpecError as e:
            errors.append({"id": d.stem, "error": str(e)})
    if errors:
        print(json.dumps({"status": "spec-error", "errors": errors}, ensure_ascii=False, indent=2))
        return 1

    report, rows = [], []
    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path=browser_path())
        page = browser.new_page(viewport={"width": W, "height": 900})
        hi = browser.new_page(viewport={"width": W, "height": 900}, device_scale_factor=3)
        for fid, svg, qa, meta in built:
            issues = check_structure(svg, FREE_MAX_KB)
            more, metrics, picks = check_rendered(page, {"svg": svg, "qa": qa, "dur": meta["dur"], "mode": "build"}, free=True)
            issues += more
            (out / "figures" / f"{fid}.svg").write_text(svg, encoding="utf-8")
            hi.set_content(PAGE.format(strip_animation(svg)))
            hi.wait_for_timeout(100)
            hi.locator("svg").screenshot(path=str(out / "figures" / f"{fid}.png"))
            report.append({"id": fid, "type": "free", "mode": "build", "theme": "zhijian-paper", **meta, **metrics, "issues": issues})
            rows.append(picks)
        browser.close()

    h = max(r[0].height for r in rows)
    sheet = Image.new("RGB", (4 * W + 18, (h + 6) * len(rows)), (150, 150, 150))
    for r, picks in enumerate(rows):
        for c, img in enumerate(picks):
            sheet.paste(img, (c * (W + 6), r * (h + 6)))
    sheet.save(out / "qa/contact.png")
    cards = "".join(f'<figure><figcaption>{html.escape(fid)}</figcaption>{svg}</figure>' for fid, svg, _, _ in built)
    (out / "qa/preview.html").write_text(
        '<!doctype html><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
        '<title>动态图解预览</title><style>body{margin:0;background:#ddd;display:grid;gap:20px;justify-content:center;padding:20px 0}'
        'figure{margin:0;width:358px;max-width:100vw}figcaption{font:12px sans-serif;color:#555;padding:4px}</style>' + cards, encoding="utf-8")
    status = "fail" if any(r["issues"] for r in report) else "pass"
    total_kb = round(sum(r["kb"] for r in report), 1)
    (out / "qa/report.json").write_text(json.dumps({"status": status, "total_kb": total_kb, "figures": report}, ensure_ascii=False, indent=2), encoding="utf-8")
    brand = {"finalize": "skipped"}
    if status == "pass" and not args.no_brand:
        brand = brand_check(out, Path(args.drafts[0]), report, args.claims, args.boundary)
        if brand["finalize"] not in ("pass", "skipped") or brand.get("failed"):
            status = "fail"
    print(json.dumps({"status": status, "brand": brand, "total_kb": total_kb, "out": str(out),
                      "figures": [{k: r[k] for k in ("id", "dur", "hold", "kb", "issues")} for r in report]}, ensure_ascii=False, indent=1))
    return 0 if status == "pass" else 1


if __name__ == "__main__":
    raise SystemExit(main())
