#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.11,<3.14"
# dependencies = ["fonttools", "pillow", "playwright"]
# ///
"""每道硬检查都要能亮红灯：喂坏图，确认被拦下。"""
import json
import re
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from playwright.sync_api import sync_playwright

import core

from core import SpecError, W, balance, load_theme, strip_animation
from embed import embed
from figure import build_figure
from gates import browser_path, check_rendered, check_structure, check_theme

SPECS = {f["id"]: f for f in json.loads((ROOT / "examples/showcase.json").read_text(encoding="utf-8"))["figures"]}


def good(fid="stack", theme="zhijian-paper"):
    return build_figure(json.loads(json.dumps(SPECS[fid])), theme)


def mutate(fig, fn):
    return {**fig, "svg": fn(fig["svg"]), "qa": fn(fig["qa"])}


class Structure(unittest.TestCase):
    def test_clean(self):
        for fid in SPECS:
            self.assertEqual(check_structure(good(fid)["svg"]), [], fid)

    def test_blocks_unproven_tags_and_attrs(self):
        svg = good()["svg"]
        for bad, want in [("<style>a{}</style>", "tag-not-allowed:style"),
                          ('<image href="x"/>', "tag-not-allowed:image"),
                          ('<g id="a"></g>', "id-attribute"),
                          ('<text x="1" y="1" font-size="10">小</text>', "font-too-small:10"),
                          ('<rect><animate attributeName="width" values="1;2" dur="1s"/></rect>', "anim-attr-not-allowed:width")]:
            issues = check_structure(svg.replace("</svg>", bad + "</svg>"))
            self.assertTrue(any(want in i for i in issues), (bad, issues))

    def test_blocks_oversize(self):
        svg = good()["svg"].replace("</svg>", '<path d="' + "M0 0" * 12000 + '"/></svg>')
        self.assertTrue(any("too-large" in i for i in check_structure(svg)))

    def test_themes_pass_contrast(self):
        for name in ("zhijian-paper", "zhijian-ink", "terminal"):
            self.assertEqual(check_theme(load_theme(name)), [], name)
        self.assertTrue(check_theme({**load_theme("zhijian-paper"), "faint": "#CCCCCC"}))


class Spec(unittest.TestCase):
    def test_rejects_what_cannot_fit(self):
        s = json.loads(json.dumps(SPECS["stack"]))
        s["title"] = "这是一个远远超过十三个字的结论式标题写法"
        with self.assertRaises(SpecError):
            build_figure(s, "zhijian-paper")
        s = json.loads(json.dumps(SPECS["stack"]))
        s["layers"][0]["label"] = "超过十二个字的节点文字写在这里了"
        with self.assertRaises(SpecError):
            build_figure(s, "zhijian-paper")
        s = json.loads(json.dumps(SPECS["bars"]))
        s["rows"][1]["key"] = True
        with self.assertRaises(SpecError):
            build_figure(s, "zhijian-paper")

    def test_balance_avoids_orphans(self):
        lines = balance("调研、设计、开发都快了，中间两次转述还是那么长的这件事", 15, 320)
        self.assertEqual(len(lines), 2)
        self.assertGreater(min(len(x) for x in lines), 6)


class Rendered(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.pw = sync_playwright().start()
        cls.browser = cls.pw.chromium.launch(executable_path=browser_path())
        cls.page = cls.browser.new_page(viewport={"width": W, "height": 900})

    @classmethod
    def tearDownClass(cls):
        cls.browser.close()
        cls.pw.stop()

    def issues(self, fig):
        return check_rendered(self.page, fig)[0]

    def test_all_examples_pass_in_every_theme(self):
        for theme in ("zhijian-paper", "zhijian-ink", "terminal"):
            for fid in SPECS:
                self.assertEqual(self.issues(good(fid, theme)), [], (theme, fid))

    def test_stripped_equals_final(self):
        fig = good("sequence")
        self.assertNotIn("<animate", strip_animation(fig["svg"]))
        self.assertGreaterEqual(check_rendered(self.page, fig)[1]["hold"], 2.0)

    def test_catches_content_hidden_in_base(self):
        """原文第 8 张的毛病：语义内容基态透明，删动画就没了。"""
        fig = mutate(good("stack"), lambda s: s.replace('<g><animate attributeName="opacity"', '<g opacity="0"><animate attributeName="opacity"', 1).replace('values="1;1;0;0;1;1"', 'values="0;0;0;0;1;1"', 1))
        self.assertTrue(any("hold-too-short" in i for i in self.issues(fig)), self.issues(fig))

    def test_catches_short_hold(self):
        core.HOLD_TAIL = 0.3
        try:
            fig = good("stack")
        finally:
            core.HOLD_TAIL = 2.2
        self.assertTrue(any("hold-too-short" in i for i in self.issues(fig)))

    def test_catches_text_overlap_and_off_canvas(self):
        extra = '<text x="350" y="30" font-size="14" fill="#000">出界的字</text><text x="180" y="28" font-size="12" fill="#000" text-anchor="middle">示例：层层垫高</text>'
        issues = self.issues(mutate(good("stack"), lambda s: s.replace("</svg>", extra + "</svg>")))
        self.assertTrue(any("text-off-canvas" in i for i in issues), issues)
        self.assertTrue(any("text-overlap" in i for i in issues), issues)

    def test_catches_text_on_line(self):
        extra = '<text x="60" y="81" font-size="13" fill="#000">压在分隔线上</text>'
        issues = self.issues(mutate(good("stack"), lambda s: s.replace("</svg>", extra + "</svg>")))
        self.assertTrue(any("text-on-line" in i for i in issues), issues)

    def test_catches_text_out_of_box(self):
        fig = good("stack")
        qa = re.sub(r'data-box="[^"]+"', 'data-box="20,0,40,20"', fig["qa"], count=1)
        self.assertTrue(any("text-out-of-box" in i for i in self.issues({**fig, "qa": qa})))

    def test_big_center_number_shrinks_to_fit(self):
        s = json.loads(json.dumps(SPECS["cycle"]))
        s["nodes"] = ["人来实践", "AI 复盘提议", "人来判断", "AI 固化"]
        s["center"] = {"label": "第几版", "from": 1, "to": 100}
        self.assertEqual(self.issues(build_figure(s, "zhijian-paper")), [])

    def test_catches_display_number_on_node(self):
        bad = '<path d="M150 90h100v30h-100z" fill="#000"/>'
        fig = good("route")
        self.assertTrue(any("压住节点框" in i for i in self.issues(mutate(fig, lambda s: s.replace("</svg>", bad + "</svg>")))))

    def test_catches_dead_animation(self):
        fig = good("stack")
        self.assertIn("not-animated", self.issues({**fig, "svg": strip_animation(fig["svg"])}))


class Embed(unittest.TestCase):
    def test_both_targets(self):
        with tempfile.TemporaryDirectory() as d:
            fig_dir = Path(d)
            (fig_dir / "a.svg").write_text("<svg></svg>", encoding="utf-8")
            (fig_dir / "a.png").write_bytes(b"x")
            md = "前\n\n<!-- motion:a -->\n\n后"
            self.assertIn('<section style="margin:20px 0;line-height:0;"><svg></svg></section>', embed(md, fig_dir, "wechat"))
            self.assertIn("a.png)", embed(md, fig_dir, "static"))
            with self.assertRaises(SystemExit):
                embed("<!-- motion:none -->", fig_dir, "wechat")


FREE_EXAMPLES = ("parallel", "compress", "loop", "evidence")
RICH_SPECS = {f["id"]: f for f in json.loads((ROOT / "examples/rich.json").read_text(encoding="utf-8"))["figures"]}


class Rich(unittest.TestCase):
    """重型模板：范例在三套主题都过关；数据写错时报得出怎么改；体积预算只对重型模板放宽。"""

    @classmethod
    def setUpClass(cls):
        cls.pw = sync_playwright().start()
        cls.browser = cls.pw.chromium.launch(executable_path=browser_path())
        cls.page = cls.browser.new_page(viewport={"width": W, "height": 900})

    @classmethod
    def tearDownClass(cls):
        cls.browser.close()
        cls.pw.stop()

    def build(self, fid, theme="zhijian-paper", edit=None):
        spec = json.loads(json.dumps(RICH_SPECS[fid]))
        if edit:
            edit(spec)
        return build_figure(spec, theme)

    def test_examples_pass_in_every_theme(self):
        from rich import RICH_MAX_KB
        for theme in ("zhijian-paper", "zhijian-ink", "terminal"):
            for fid in RICH_SPECS:
                fig = self.build(fid, theme)
                self.assertEqual(check_structure(fig["svg"], fig["max_kb"]), [], (theme, fid))
                self.assertEqual(check_rendered(self.page, fig, free=True)[0], [], (theme, fid))
                self.assertEqual(fig["max_kb"], RICH_MAX_KB)

    def test_template_budget_stays_strict(self):
        from gates import MAX_KB
        fig = self.build("memory-flow")
        self.assertTrue([i for i in check_structure(fig["svg"], MAX_KB) if i.startswith("too-large")])
        self.assertTrue([i for i in check_structure(fig["svg"] + " " * 200_000, fig["max_kb"]) if i.startswith("too-large")])

    def test_rejects_bad_data_with_a_fix(self):
        bad = {
            "vault-pulse": [
                lambda s: s["race"]["series"][0]["values"].pop(),
                lambda s: s["race"]["series"][0]["values"].__setitem__(0, -1),
                lambda s: s["race"].__setitem__("key", "不存在"),
                lambda s: s["race"]["series"][0].__setitem__("label", "一个特别特别长的类别名字"),
                lambda s: s["race"]["ends"].reverse(),
                lambda s: s["calendar"].__setitem__("start", "2026/06/29"),
            ],
            "memory-flow": [
                lambda s: s["sources"]["items"][0]["values"].append(1),
                lambda s: s["sinks"].__setitem__("key", "不存在"),
                lambda s: s["sources"].__setitem__("key", "不存在"),
                lambda s: s["sinks"]["items"][0].__setitem__("label", "太长的去处"),
                lambda s: s.__setitem__("periods", s["periods"][:2]),
            ],
        }
        for fid, edits in bad.items():
            for edit in edits:
                with self.assertRaises(SpecError, msg=fid):
                    self.build(fid, edit=edit)

    def test_race_without_calendar(self):
        fig = self.build("vault-pulse", edit=lambda s: s.pop("calendar"))
        self.assertEqual(check_rendered(self.page, fig, free=True)[0], [])




class Free(unittest.TestCase):
    """自由编排：范例要过关，约定被破坏要拦下，放宽只放宽同位同字的叠层。"""

    @classmethod
    def setUpClass(cls):
        from free import compile_svg
        cls.compile = staticmethod(compile_svg)
        cls.font = load_theme("zhijian-paper")["displayFont"]
        cls.drafts = {n: (ROOT / "examples/free" / f"{n}.svg").read_text(encoding="utf-8") for n in FREE_EXAMPLES}
        cls.pw = sync_playwright().start()
        cls.browser = cls.pw.chromium.launch(executable_path=browser_path())
        cls.page = cls.browser.new_page(viewport={"width": W, "height": 900})

    @classmethod
    def tearDownClass(cls):
        cls.browser.close()
        cls.pw.stop()

    def fig(self, src):
        svg, qa, meta = self.compile(src, self.font)
        return {"svg": svg, "qa": qa, "dur": meta["dur"], "mode": "build"}

    def test_examples_pass(self):
        from gates import FREE_MAX_KB
        self.assertEqual(sorted(self.drafts), sorted(p.stem for p in (ROOT / "examples/free").glob("*.svg")))
        for name, src in self.drafts.items():
            fig = self.fig(src)
            self.assertEqual(check_structure(fig["svg"], FREE_MAX_KB), [], name)
            self.assertEqual(check_rendered(self.page, fig, free=True)[0], [], name)
            self.assertNotIn("data-", fig["svg"], name)

    def test_rejects_broken_conventions(self):
        src = next(iter(self.drafts.values()))
        for bad in (src.replace('viewBox="0 0 360', 'viewBox="0 0 1080', 1),
                    src.replace('data-display="1"', ""),
                    re.sub(r'keySplines="[^"]+"', 'keySplines="0 0 1 1"', src, count=1),
                    re.sub(r'dur="[\d.]+s"', 'dur="3s"', src, count=1)):
            with self.assertRaises(SpecError):
                self.compile(bad, self.font)

    def test_layered_same_text_only_passes_in_free_mode(self):
        fig = self.fig(next(iter(self.drafts.values())))
        add = lambda s: s.replace("</svg>", '<text x="100" y="300" font-size="13">完成</text><text x="100" y="300" font-size="13">完成</text></svg>')
        fig = {**fig, "svg": add(fig["svg"]), "qa": add(fig["qa"])}
        self.assertFalse([i for i in check_rendered(self.page, fig, free=True)[0] if "完成|完成" in i])
        self.assertTrue([i for i in check_rendered(self.page, fig)[0] if "完成|完成" in i])


if __name__ == "__main__":
    unittest.main(verbosity=1)
