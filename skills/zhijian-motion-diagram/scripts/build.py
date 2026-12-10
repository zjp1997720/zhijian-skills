#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.11,<3.14"
# dependencies = ["fonttools", "pillow", "playwright", "pyyaml"]
# ///
"""规格 JSON → 动态 SVG、静态 PNG 和 QA。用法：
  build.py <spec.json> -o <输出目录> [--theme zhijian-paper]
输出：figures/<id>.svg、figures/<id>.png、qa/preview.html、qa/contact.png、qa/report.json。
任一检查失败退出码为 1。
"""
from __future__ import annotations

import argparse
import hashlib
import html
import json
import os
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from PIL import Image
from playwright.sync_api import sync_playwright

from core import SpecError, W, load_theme, strip_animation
from figure import build_figure
from gates import MAX_KB, PAGE, browser_path, check_rendered, check_structure, check_theme


CONTROL_REL = Path("04_系统/工具资源/scripts/brand-system/brand_control.py")
SCENE, INTENT, PRODUCER = "trust-content", "motion_diagram_production", "zhijian-motion-diagram"


def brand_controller() -> Path | None:
    """品牌控制器：环境变量 ZHIJIAN_BRAND_CONTROL → 当前工作目录下的约定位置（存在才用）。都没有就跳过品牌终检。"""
    env = os.environ.get("ZHIJIAN_BRAND_CONTROL")
    if env:
        return Path(env).expanduser().resolve()
    local = Path.cwd() / CONTROL_REL
    return local.resolve() if local.is_file() else None


def control(ctl: Path, command: str, payload: dict) -> tuple[int, dict]:
    r = subprocess.run([sys.executable, str(ctl), command], input=json.dumps(payload, ensure_ascii=False),
                       text=True, capture_output=True, check=False)
    return r.returncode, json.loads(r.stdout or "{}")


def fingerprint(kind: str, path: Path) -> dict:
    return {"type": kind, "path": str(path.resolve()), "sha256": hashlib.sha256(path.read_bytes()).hexdigest()}


def brand_check(out: Path, spec_path: Path, report: list[dict], claims: list[str], boundary: str) -> dict:
    """品牌 preflight / finalize，只查品牌主题的图。产物写进 qa/。找不到控制器时跳过，不算失败。"""
    ctl = brand_controller()
    if ctl is None:
        return {"finalize": "skipped", "reason": "no brand controller"}
    usage = {"claim_ids": claims, "asset_ids": [], "public_boundary": boundary}
    content = "\n".join(f"{r['title']}\n{r['conclusion']}" for r in report)
    code, pre = control(ctl, "preflight", {"scene": SCENE, "entry_intent": INTENT, "downstream_sequence": [PRODUCER],
                                      "content": content, "policy_usage": usage})
    failed = [f"brand:{x}" for x in pre.get("failed_policy_ids", ["preflight-error"])] if code else []
    report_path = out / "qa/report.json"
    task_qa = out / "qa/task-qa.json"
    task_qa.write_text(json.dumps({"producer": PRODUCER, "status": "fail" if failed else "pass", "figure_count": len(report),
                                   "failed_gate_ids": failed, "unresolved_repairs": failed, "policy_usage": usage},
                                  ensure_ascii=False, indent=2), encoding="utf-8")
    qa_return = {"schema_version": "1.0", "producer": PRODUCER, "artifact_fingerprint": fingerprint("motion-diagram-set", report_path),
                 "input_fingerprint": fingerprint("motion-diagram-spec", spec_path),
                 "effective_policy_digest": pre.get("effective_policy_digest", ""), "policy_usage": usage,
                 "status": "fail" if failed else "pass", "failed_gate_ids": failed, "warnings": [],
                 "task_qa_ref": fingerprint("task-qa", task_qa)}
    (out / "qa/qa-return.json").write_text(json.dumps(qa_return, ensure_ascii=False, indent=2), encoding="utf-8")
    if failed:
        return {"finalize": "skipped", "failed": failed}
    _, final = control(ctl, "finalize", {"scene": SCENE, "qa_return": qa_return})
    return {"finalize": final.get("status"), "failed": final.get("failed_policy_ids", [])}


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("spec")
    ap.add_argument("-o", "--out", required=True)
    ap.add_argument("--theme")
    ap.add_argument("--claims", nargs="*", default=[], help="图上用到的品牌 Claim ID")
    ap.add_argument("--boundary", choices=["public", "internal", "private"], default="public")
    ap.add_argument("--no-brand", action="store_true", help="跳过品牌终检；非品牌主题自动跳过")
    args = ap.parse_args()
    spec = json.loads(Path(args.spec).read_text(encoding="utf-8"))
    theme_name = args.theme or spec.get("theme", "zhijian-paper")
    out = Path(args.out)
    (out / "figures").mkdir(parents=True, exist_ok=True)
    (out / "qa").mkdir(parents=True, exist_ok=True)

    built, spec_errors = [], []
    for i, fs in enumerate(spec["figures"], 1):
        fid = fs.get("id") or f"fig-{i:02d}"
        try:
            built.append((fid, build_figure(fs, theme_name)))
        except SpecError as e:
            spec_errors.append({"id": fid, "error": str(e)})
    if spec_errors:
        print(json.dumps({"status": "spec-error", "errors": spec_errors}, ensure_ascii=False, indent=2))
        return 1

    report, rows = [], []
    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path=browser_path())
        page = browser.new_page(viewport={"width": W, "height": 900})
        hi = browser.new_page(viewport={"width": W, "height": 900}, device_scale_factor=3)
        for fid, fig in built:
            issues = check_structure(fig["svg"], fig.get("max_kb", MAX_KB)) + check_theme(load_theme(fig["theme"]))
            more, metrics, picks = check_rendered(page, fig, free=fig.get("free", False))
            issues += more
            svg_path, png_path = out / "figures" / f"{fid}.svg", out / "figures" / f"{fid}.png"
            svg_path.write_text(fig["svg"], encoding="utf-8")
            hi.set_content(PAGE.format(strip_animation(fig["svg"])))
            hi.wait_for_timeout(100)
            hi.locator("svg").screenshot(path=str(png_path))
            report.append({"id": fid, "type": fig["type"], "mode": fig["mode"], "theme": fig["theme"], "title": fig["title"],
                           "conclusion": fig["conclusion"], **metrics, "issues": issues})
            rows.append(picks)
        browser.close()

    w = W
    h = max(p[0].height for p in rows)
    sheet = Image.new("RGB", (4 * w + 18, (h + 6) * len(rows)), (150, 150, 150))
    for r, picks in enumerate(rows):
        for c, img in enumerate(picks):
            sheet.paste(img, (c * (w + 6), r * (h + 6)))
    sheet.save(out / "qa/contact.png")

    cards = "".join(f'<figure><figcaption>{html.escape(fid)}</figcaption>{fig["svg"]}</figure>' for fid, fig in built)
    (out / "qa/preview.html").write_text(
        '<!doctype html><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
        '<title>动态图解预览</title><style>body{margin:0;background:#ddd;display:grid;gap:20px;justify-content:center;padding:20px 0}'
        'figure{margin:0;width:358px;max-width:100vw}figcaption{font:12px sans-serif;color:#555;padding:4px}</style>' + cards, encoding="utf-8")
    status = "fail" if any(r["issues"] for r in report) else "pass"
    total_kb = round(sum(r["kb"] for r in report), 1)
    (out / "qa/report.json").write_text(json.dumps({"status": status, "total_kb": total_kb, "figures": report}, ensure_ascii=False, indent=2), encoding="utf-8")
    brand = {"finalize": "skipped"}
    if status == "pass" and not args.no_brand and all(fig["brand"] for _, fig in built):
        brand = brand_check(out, Path(args.spec), report, args.claims, args.boundary)
        if brand["finalize"] not in ("pass", "skipped") or brand.get("failed"):
            status = "fail"
    print(json.dumps({"status": status, "brand": brand, "total_kb": total_kb, "out": str(out),
                      "figures": [{k: r[k] for k in ("id", "dur", "hold", "kb", "issues")} for r in report]}, ensure_ascii=False, indent=1))
    return 0 if status == "pass" else 1


if __name__ == "__main__":
    raise SystemExit(main())
