#!/usr/bin/env python3
"""把 Markdown 里的 <!-- motion:ID --> 换成图。
  embed.py article.md --figures <输出目录>/figures --to wechat -o article_motion.md   内联动态 SVG，交 wechat-styler
  embed.py article.md --figures <输出目录>/figures --to static -o article_static.md   换成 PNG，给不支持动画的平台
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

MARK = re.compile(r"<!--\s*motion:([\w-]+)\s*-->")


def embed(md: str, figures: Path, to: str, report: Path | None = None) -> str:
    missing = []
    meta = {}
    if report and report.exists():
        import json
        meta = {f["id"]: f for f in json.loads(report.read_text(encoding="utf-8"))["figures"]}

    def sub(m):
        fid = m.group(1)
        svg, png = figures / f"{fid}.svg", figures / f"{fid}.png"
        if not svg.exists():
            missing.append(fid)
            return m.group(0)
        if to == "wechat":
            return f'<section style="margin:20px 0;line-height:0;">{svg.read_text(encoding="utf-8")}</section>'
        return f"![{meta.get(fid, {}).get('conclusion', fid)}]({png.resolve()})"

    out = MARK.sub(sub, md)
    if missing:
        raise SystemExit(f"找不到这些图：{missing}（目录 {figures}）")
    return out


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("markdown")
    ap.add_argument("--figures", required=True)
    ap.add_argument("--to", choices=["wechat", "static"], required=True)
    ap.add_argument("-o", "--out", required=True)
    args = ap.parse_args()
    figures = Path(args.figures)
    md = Path(args.markdown).read_text(encoding="utf-8")
    out = embed(md, figures, args.to, figures.parent / "qa/report.json")
    Path(args.out).write_text(out, encoding="utf-8")
    print(f"{len(MARK.findall(md))} 处 → {args.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
