"""快速契约检查：只用标准库，不需要浏览器、字体或 uv，适合无凭据 CI。

完整的渲染与红灯测试在 test_gates.py（需要 uv、Chromium 和霞鹜文楷）：
  uv run --script <skill-dir>/tests/test_gates.py
"""
import ast
import json
import re
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / "scripts"
FREE_EXAMPLES = ("parallel", "compress", "loop", "evidence")


def module_constant(path: Path, name: str):
    """从脚本源码里读常量，不导入（导入要 fontTools/Pillow/Playwright）。"""
    for node in ast.parse(path.read_text(encoding="utf-8")).body:
        targets = node.targets if isinstance(node, ast.Assign) else []
        for t in targets:
            if isinstance(t, ast.Name) and t.id == name:
                return node.value
            if isinstance(t, ast.Tuple) and isinstance(node.value, ast.Tuple):
                for k, v in zip(t.elts, node.value.elts):
                    if isinstance(k, ast.Name) and k.id == name:
                        return v
    raise KeyError(name)


def literal(path: Path, name: str):
    return ast.literal_eval(module_constant(path, name))


def contrast(a: str, b: str) -> float:
    ns: dict = {}
    src = (SCRIPTS / "figure.py").read_text(encoding="utf-8")
    fn = next(n for n in ast.parse(src).body if isinstance(n, ast.FunctionDef) and n.name == "contrast")
    exec(compile(ast.Module(body=[fn], type_ignores=[]), "figure.py", "exec"), ns)
    return ns["contrast"](a, b)


class Scripts(unittest.TestCase):
    def test_scripts_compile(self):
        for path in sorted(SCRIPTS.glob("*.py")) + sorted((ROOT / "tests").glob("*.py")):
            compile(path.read_text(encoding="utf-8"), str(path), "exec")


class Examples(unittest.TestCase):
    def test_specs_use_registered_structures(self):
        builders = {k.value for k in module_constant(SCRIPTS / "primitives.py", "BUILDERS").keys}
        builders |= {k.value for k in module_constant(SCRIPTS / "rich.py", "RICH").keys}
        for name in ("showcase.json", "workbuddy-skill-article.json", "rich.json"):
            spec = json.loads((ROOT / "examples" / name).read_text(encoding="utf-8"))
            self.assertNotIn("source", spec, name)
            self.assertTrue(spec["figures"], name)
            for fig in spec["figures"]:
                self.assertIn(fig["type"], builders, (name, fig.get("id")))
                self.assertTrue(fig.get("title") and fig.get("conclusion"), (name, fig.get("id")))

    def test_free_examples_follow_draft_conventions(self):
        allowed_tags = literal(SCRIPTS / "gates.py", "ALLOWED_TAGS")
        allowed_attrs = literal(SCRIPTS / "gates.py", "ALLOWED_ANIM_ATTRS")
        min_font = literal(SCRIPTS / "gates.py", "MIN_FONT")
        found = sorted(p.stem for p in (ROOT / "examples/free").glob("*.svg"))
        self.assertEqual(found, sorted(FREE_EXAMPLES))
        for name in FREE_EXAMPLES:
            src = (ROOT / "examples/free" / f"{name}.svg").read_text(encoding="utf-8")
            root = ET.fromstring(src)
            self.assertEqual(root.get("viewBox", "").split()[2], "360", name)
            tags = {e.tag.split("}")[-1] for e in root.iter()}
            self.assertLessEqual(tags, allowed_tags, name)
            self.assertFalse([e for e in root.iter() if e.get("id") or e.get("class") or e.get("style")], name)
            self.assertLessEqual(set(re.findall(r'attributeName="([^"]+)"', src)), allowed_attrs, name)
            self.assertEqual(len(re.findall(r'data-display="1"', src)), 1, name)
            self.assertEqual(len(set(re.findall(r'\bdur="([\d.]+)s"', src))), 1, name)
            for kt, ks in re.findall(r'keyTimes="([^"]+)"[^>]*?keySplines="([^"]+)"', src):
                self.assertEqual(len(ks.split(";")), len(kt.split(";")) - 1, name)
            for size in re.findall(r'font-size="([\d.]+)"', src):
                self.assertGreaterEqual(float(size), min_font, name)


class Themes(unittest.TestCase):
    def test_themes_pass_contrast(self):
        pairs = [("text", "bg"), ("muted", "bg"), ("faint", "bg"), ("text", "node"), ("keyText", "keyFill"), ("text", "sunken")]
        for path in sorted((ROOT / "assets/themes").glob("*.json")):
            theme = json.loads(path.read_text(encoding="utf-8"))
            self.assertTrue(theme["displayFont"].endswith(".ttf"), path.name)
            for a, b in pairs:
                self.assertGreaterEqual(contrast(theme[a], theme[b]), 4.5, (path.name, a, b))


class Portable(unittest.TestCase):
    def test_no_machine_specific_paths(self):
        home_prefix = "/" + "Users" + "/"
        for path in ROOT.rglob("*"):
            if path.is_file() and path.suffix in {".py", ".md", ".json", ".yaml", ".svg"}:
                text = path.read_text(encoding="utf-8")
                self.assertNotIn(home_prefix, text, path)
                self.assertNotIn(".claude" + "/skills/", text, path)


if __name__ == "__main__":
    unittest.main()
