"""画布、文字、字形路径和时间轴。基态永远等于终态，动画只负责"先收起、再按序回来"或"高亮巡游"。"""
from __future__ import annotations

import json
import os
import re
from pathlib import Path
from xml.sax.saxutils import escape

from fontTools.pens.basePen import BasePen
from fontTools.ttLib import TTFont

SKILL = Path(__file__).resolve().parents[1]
W, M = 360, 20
INNER = W - 2 * M
EASE, OUT, LIN = "0.42 0 0.58 1", "0.16 1 0.3 1", "0 0 1 1"
RESET_FROM, RESET_TO, BUILD_FROM = 0.4, 0.7, 0.8
HOLD_TAIL = 2.2
FONT_STACK = '"Noto Sans SC","PingFang SC","Microsoft YaHei",sans-serif'


class SpecError(ValueError):
    """规格写得放不下或不合规，消息直接告诉写规格的人怎么改。"""


def load_theme(name: str) -> dict:
    path = SKILL / "assets/themes" / f"{name}.json"
    if not path.exists():
        raise SpecError(f"没有主题 {name}；可用：{sorted(p.stem for p in path.parent.glob('*.json'))}")
    return json.loads(path.read_text(encoding="utf-8"))


def num(v: float) -> str:
    return f"{v:.1f}".rstrip("0").rstrip(".") if isinstance(v, float) else str(v)


def est_width(s: str, size: float) -> float:
    """布局用的估算宽度；真实宽度由 gates 在浏览器里复核。"""
    total = 0.0
    for c in s:
        if ord(c) > 0x2E7F:
            total += 1.0
        elif c in " .,:;!|'":
            total += 0.32
        elif c.isupper():
            total += 0.68
        elif c.isdigit():
            total += 0.6
        else:
            total += 0.56
    return total * size


def wrap(s: str, size: float, max_w: float) -> list[str]:
    """按估算宽度折行，标点不落到行首。"""
    lines, cur = [], ""
    tokens = re.findall(r"[A-Za-z0-9_.+\-/~@]+|\s|.", s)
    for tok in tokens:
        if cur and est_width(cur + tok, size) > max_w and tok not in "，。、；：！？）":
            lines.append(cur.rstrip())
            cur = tok.lstrip()
        else:
            cur += tok
    if cur.strip():
        lines.append(cur.rstrip())
    return lines


def balance(s: str, size: float, max_w: float, lines: int = 2) -> list[str]:
    """折两行时选最匀称的断点，优先断在标点后，避免"么长""美元"这种孤行。"""
    if est_width(s, size) <= max_w:
        return [s]
    greedy = wrap(s, size, max_w)
    if len(greedy) != 2 or lines != 2:
        return greedy
    tokens = re.findall(r"[A-Za-z0-9_.+\-/~@%]+|\s|.", s)
    best, best_score = greedy, float("inf")
    for i in range(1, len(tokens)):
        a, b = "".join(tokens[:i]).rstrip(), "".join(tokens[i:]).lstrip()
        if not a or not b or b[0] in "，。、；：！？）" or est_width(a, size) > max_w or est_width(b, size) > max_w:
            continue
        score = abs(est_width(a, size) - est_width(b, size)) - (size * 6 if a[-1] in "，。、；：！？" else 0)
        if score < best_score:
            best, best_score = [a, b], score
    return best


class _RelPen(BasePen):
    """相对坐标 + 一位小数，字形路径比绝对坐标短约三分之一。"""

    def __init__(self, gs, sx, ox, oy):
        super().__init__(gs)
        self.sx, self.ox, self.oy = sx, ox, oy
        self.out, self.cx, self.cy = [], 0.0, 0.0

    def _pt(self, p):
        return round(self.ox + p[0] * self.sx, 1), round(self.oy - p[1] * self.sx, 1)

    def _rel(self, x, y):
        return f"{num(round(x - self.cx, 1))} {num(round(y - self.cy, 1))}"

    def _moveTo(self, p):
        x, y = self._pt(p)
        self.out.append(f"M{num(x)} {num(y)}")
        self.cx, self.cy = x, y

    def _lineTo(self, p):
        x, y = self._pt(p)
        self.out.append("l" + self._rel(x, y))
        self.cx, self.cy = x, y

    def _qCurveToOne(self, c, p):
        cx, cy = self._pt(c)
        x, y = self._pt(p)
        self.out.append(f"q{self._rel(cx, cy)} {self._rel(x, y)}")
        self.cx, self.cy = x, y

    def _curveToOne(self, a, b, p):
        ax, ay = self._pt(a)
        bx, by = self._pt(b)
        x, y = self._pt(p)
        self.out.append(f"c{self._rel(ax, ay)} {self._rel(bx, by)} {self._rel(x, y)}")
        self.cx, self.cy = x, y

    def _closePath(self):
        self.out.append("z")

    def _endPath(self):
        pass


_fonts: dict = {}
FONT_HINT = ("安装霞鹜文楷 LXGW WenKai（OFL-1.1，https://github.com/lxgw/LxgwWenKai/releases）；"
             "macOS 可用 brew install --cask font-lxgw-wenkai，Linux 放进 ~/.local/share/fonts，"
             "或用环境变量 ZHIJIAN_FONT_DIR 指向字体所在目录")


def font_dirs() -> list[Path]:
    """按顺序找字体：ZHIJIAN_FONT_DIR → 用户/系统字体目录（macOS、Linux）。"""
    dirs = [Path(os.environ["ZHIJIAN_FONT_DIR"]).expanduser()] if os.environ.get("ZHIJIAN_FONT_DIR") else []
    home = Path.home()
    return dirs + [home / "Library/Fonts", Path("/Library/Fonts"), home / ".local/share/fonts", home / ".fonts", Path("/usr/share/fonts")]


def find_font(name: str) -> Path | None:
    for d in font_dirs():
        if not d.is_dir():
            continue
        if (d / name).is_file():
            return d / name
        hit = next((p for p in d.rglob(name) if p.is_file()), None)
        if hit:
            return hit
    return None


def glyphs(s: str, font: str, size: float, x: float, baseline: float, anchor: str = "middle") -> tuple[str, float]:
    """把判断字转成路径，微信里没有网络字体也能保住字形。返回 (d, 宽度)。"""
    if font not in _fonts:
        path = find_font(font)
        if path is None:
            raise SpecError(f"缺字体 {font}（已查 {', '.join(str(d) for d in font_dirs())}）；{FONT_HINT}")
        t = TTFont(path)
        _fonts[font] = (t.getGlyphSet(), t.getBestCmap(), t["head"].unitsPerEm)
    gs, cmap, upm = _fonts[font]
    k = size / upm
    missing = [c for c in s if ord(c) not in cmap]
    if missing:
        raise SpecError(f"字体 {font} 缺字：{''.join(missing)}")
    names = [cmap[ord(c)] for c in s]
    width = sum(gs[n].width for n in names) * k
    cur = x - width / 2 if anchor == "middle" else x
    d = []
    for n in names:
        pen = _RelPen(gs, k, cur, baseline)
        gs[n].draw(pen)
        d.extend(pen.out)
        cur += gs[n].width * k
    return "".join(d), width


def _anim(attr: str, frames: list, dur: float, typ: str | None = None) -> str:
    """frames: [(秒, 值, 进入该帧的缓动)]。"""
    kt = ";".join("0" if t == 0 else f"{t / dur:.4f}".rstrip("0").rstrip(".") for t, _, _ in frames)
    vals = ";".join(str(v) for _, v, _ in frames)
    sp = ";".join(s for _, _, s in frames[1:])
    tag, ty = ("animateTransform", f' type="{typ}"') if typ else ("animate", "")
    return (f'<{tag} attributeName="{attr}"{ty} values="{vals}" keyTimes="{kt}" calcMode="spline" '
            f'keySplines="{sp}" dur="{num(round(float(dur), 2))}s" begin="0s" repeatCount="indefinite"/>')


class Fig:
    def __init__(self, spec: dict, theme: dict):
        self.spec, self.t = spec, theme
        self.parts: list = []
        self.end = BUILD_FROM
        self.mode = "build"
        self.fixed_dur: float | None = None
        self.y = 0.0

    # —— 绘制 ——
    def add(self, part):
        self.parts.append(part)

    def text(self, s, x, y, size, fill, weight=None, anchor="start", box=None, aux=False) -> str:
        if size < 12:
            raise SpecError(f"字号 {size} 小于手机下限 12：{s}")
        attrs = f' font-weight="{weight}"' if weight else ""
        if anchor != "start":
            attrs += f' text-anchor="{anchor}"'
        if box:
            attrs += f' data-box="{num(float(box[0]))},{num(float(box[1]))},{num(float(box[2]))},{num(float(box[3]))}"'
        if aux:
            attrs += ' data-aux="1"'
        return f'<text x="{num(float(x))}" y="{num(float(y))}" font-size="{size}"{attrs} fill="{fill}">{escape(s)}</text>'

    def rect(self, x, y, w, h, fill="none", stroke=None, sw=1, rx=8) -> str:
        st = f' stroke="{stroke}" stroke-width="{sw}"' if stroke else ""
        return f'<rect x="{num(float(x))}" y="{num(float(y))}" width="{num(float(w))}" height="{num(float(h))}" rx="{rx}" fill="{fill}"{st}/>'

    def line(self, x1, y1, x2, y2, stroke=None, sw=1) -> str:
        return (f'<line x1="{num(float(x1))}" y1="{num(float(y1))}" x2="{num(float(x2))}" y2="{num(float(y2))}" '
                f'stroke="{stroke or self.t["rule"]}" stroke-width="{sw}" stroke-linecap="round"/>')

    def display(self, s, x, baseline, size, fill, anchor="middle") -> str:
        d, _ = glyphs(s, self.t["displayFont"], size, x, baseline, anchor)
        return f'<path d="{d}" fill="{fill}"/>'

    # —— 时间轴：enter 系列的基态都是终态 ——
    def _claim(self, at, d):
        self.end = max(self.end, at + d)

    def enter(self, markup, at, d=0.4, how="fade", origin=(0, 0), axis="x"):
        """先收起再回来。how: fade 淡入 / rise 上浮 / grow 从 origin 沿 axis 生长（markup 用局部坐标）。"""
        self._claim(at, d)

        def render(dur):
            op = [(0, 1, LIN), (RESET_FROM, 1, LIN), (RESET_TO, 0, EASE), (at, 0, LIN)]
            if how == "grow":
                op += [(at + 0.02, 1, LIN), (dur, 1, LIN)]
                s0 = "0.02 1" if axis == "x" else "1 0.02"
                sc = [(0, "1 1", LIN), (RESET_TO, "1 1", LIN), (at, s0, LIN), (at + d, "1 1", OUT), (dur, "1 1", LIN)]
                return (f'<g>{_anim("opacity", op, dur)}<g transform="translate({num(float(origin[0]))} {num(float(origin[1]))})">'
                        f'<g>{_anim("transform", sc, dur, "scale")}{markup}</g></g></g>')
            op += [(at + d, 1, OUT), (dur, 1, LIN)]
            if how == "rise":
                tr = [(0, "0 0", LIN), (RESET_TO, "0 0", LIN), (at, "0 10", LIN), (at + d, "0 0", OUT), (dur, "0 0", LIN)]
                return f'<g>{_anim("opacity", op, dur)}<g>{_anim("transform", tr, dur, "translate")}{markup}</g></g>'
            return f'<g>{_anim("opacity", op, dur)}{markup}</g>'

        self.add(render)

    def glow(self, markup, windows):
        """基态隐藏的辅助高亮（不承载语义）：windows=[(开始, 结束), ...]。"""
        self._claim(windows[-1][1], 0)

        def render(dur):
            fr = [(0, 0, LIN)]
            for a, b in windows:
                fr += [(a, 0, LIN), (a + 0.15, 1, EASE), (b, 1, LIN), (min(b + 0.15, dur), 0, EASE)]
            if fr[-1][0] < dur:
                fr.append((dur, 0, LIN))
            return f'<g opacity="0">{_anim("opacity", fr, dur)}{markup}</g>'

        self.add(render)

    def swap(self, markup, frames):
        """显式写透明度曲线的元素（数字切换用）；frames 首尾必须等于基态 1。"""
        self._claim(frames[-1][0], 0)
        self.add(lambda dur: f'<g>{_anim("opacity", frames + [(dur, 1, LIN)], dur)}{markup}</g>')

    def tracer(self, points, at, d, r=5):
        """沿折线走的小圆点，基态隐藏。"""
        self._claim(at, d)

        def render(dur):
            n = len(points) - 1
            tr = [(0, f"{num(points[0][0])} {num(points[0][1])}", LIN)]
            if at > 0:
                tr.append((at, f"{num(points[0][0])} {num(points[0][1])}", LIN))
            for i, p in enumerate(points[1:], 1):
                tr.append((at + d * i / n, f"{num(p[0])} {num(p[1])}", LIN))
            if tr[-1][0] < dur:
                tr.append((dur, f"{num(points[-1][0])} {num(points[-1][1])}", LIN))
            op = [(0, 0, LIN), (at, 0, LIN), (at + 0.1, 1, EASE), (at + d, 1, LIN), (min(at + d + 0.12, dur), 0, EASE)]
            if op[-1][0] < dur:
                op.append((dur, 0, LIN))
            return (f'<g opacity="0">{_anim("opacity", op, dur)}{_anim("transform", tr, dur, "translate")}'
                    f'<circle cx="0" cy="0" r="{r}" fill="{self.t["dot"]}"/></g>')

        self.add(render)

    # —— 组装 ——
    def duration(self) -> float:
        if self.fixed_dur:
            return self.fixed_dur
        return round(self.end + HOLD_TAIL, 2)

    def render(self, height: float) -> tuple[str, str, float]:
        """返回 (发布版 SVG, 质检版 SVG, 时长)。质检版多 data-* 标记。"""
        dur = self.duration()
        body = "".join(p(dur) if callable(p) else p for p in self.parts)
        h = int(round(height))
        qa = (f'<svg viewBox="0 0 {W} {h}" width="{W}" height="{h}" xmlns="http://www.w3.org/2000/svg" '
              f"style='display:block;width:100%;max-width:100%;height:auto;font-family:{FONT_STACK};'>"
              f'<rect x="0" y="0" width="{W}" height="{h}" fill="{self.t["bg"]}"/>{body}</svg>')
        return re.sub(r' data-(box|aux)="[^"]*"', "", qa), qa, dur


def strip_animation(svg: str) -> str:
    return re.sub(r"<animate(?:Transform)?\b[^>]*/>", "", svg)
