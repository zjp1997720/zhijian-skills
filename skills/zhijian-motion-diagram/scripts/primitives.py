"""六种结构。每个函数画图解区、登记动画，返回图解区底边 y。"""
from __future__ import annotations

import math

from core import BUILD_FROM, EASE, INNER, LIN, M, RESET_FROM, RESET_TO, SpecError, W, Fig, balance, est_width, glyphs, wrap

NODE_LABEL_MAX = 12  # 品牌图解语法：节点文字不超过 12 字


def _label(s: str, where: str) -> str:
    if len(s) > NODE_LABEL_MAX:
        raise SpecError(f"{where}「{s}」超过 {NODE_LABEL_MAX} 字，缩短或放到说明里")
    return s


def _need(spec: dict, key: str, typ: str):
    if key not in spec:
        raise SpecError(f"{typ} 缺字段 {key}")
    return spec[key]


def _at_most_keys(items: list, limit: int, typ: str):
    if sum(1 for i in items if i.get("key")) > limit:
        raise SpecError(f"{typ} 的 key 最多 {limit} 个：强调色只给这张图要你看的那一处")


def sequence(f: Fig, s: dict, y: float) -> float:
    """序列或前后对比。按 len 定比例画块；static 行做参照，其余行按序生长，key 块长得慢。"""
    t, rows = f.t, _need(s, "rows", "sequence")
    gap = 6
    unit = min((INNER - gap * (len(r["segments"]) - 1)) / sum(g["len"] for g in r["segments"]) for r in rows)
    cur = BUILD_FROM + 0.1
    for row in rows:
        y += 18
        animated = not row.get("static")
        f.add(f.text(row["label"], M, y, 13, t["text"] if animated else t["muted"], 600 if animated else None))
        y += 10
        x, h, rings = float(M), 46, []
        for seg in row["segments"]:
            w = seg["len"] * unit
            key = bool(seg.get("key"))
            size = 15 if key else 14
            label = _label(seg["label"], "块")
            if est_width(label, size) + 4 > w:
                raise SpecError(f"块「{label}」放不下：len={seg['len']} 宽 {w:.0f}px，加大 len 或缩短文字")
            cx, tx = x + w / 2, y + h / 2 + size * 0.36
            if not animated:
                fill = t["sunken"] if key else t["node"]
                f.add(f.rect(x, y, w, h, fill, t["rule"]))
                color = t["keyText"] if key and t["keyFill"] == t["node"] else (t["text"] if key else t["faint"])
                f.add(f.text(label, cx, tx, 14, color, anchor="middle", box=(x, y, w, h)))
            else:
                fill, stroke, color = (t["keyFill"], t["keyStroke"], t["keyText"]) if key else (t["sunken"], t["struct"], t["text"])
                d = 0.8 if key else 0.3
                f.enter(f.rect(0, 0, w, h, fill, stroke, 1.4), cur, d, "grow", (x, y))
                f.enter(f.text(label, cx, tx, size, color, 600 if key else None, "middle", box=(x, y, w, h)), cur + d - 0.1, 0.2)
                if key:
                    rings.append((x - 3, y - 3, w + 6, h + 6))
                cur += d + 0.04
            x += w + gap
        for r in rings:
            f.enter(f.rect(*r, "none", t["keyStroke"], 1.6, 10), cur + 0.05, 0.3)
        y += h + 10
        f.add(f.line(M, y, x - gap, y))
        y += 6
    if s.get("axis"):
        y += 12
        f.add(f.text(s["axis"], M, y, 12, t["faint"]))
    return y


def timeline(f: Fig, s: dict, y: float) -> float:
    """事件落在时间轴上，游标走过时事件依次出现。span 标一段时长。"""
    t, ev = f.t, _need(s, "events", "timeline")
    ticks = s.get("ticks", [])
    _at_most_keys(ev, 2, "timeline")
    if not 2 <= len(ev) <= 4:
        raise SpecError("timeline 放 2–4 个事件，更多就拆成两张")
    x0, x1 = M + 4, W - M - 4
    span_w = x1 - x0
    pos = lambda a: x0 + a * span_w

    def card(e):
        lines = balance(_need(e, "label", "timeline.event"), 13, 150)
        if len(lines) > 3:
            raise SpecError(f"事件文字超过 3 行：{e['label']}")
        return lines, max(est_width(ln, 13) for ln in lines) + 20, len(lines) * 19 + 14

    sized = [(e, *card(e)) for e in ev]
    up_h = max([c[3] for c in sized if c[0].get("side", "up") == "up"] or [0])
    down_h = max([c[3] for c in sized if c[0].get("side", "up") == "down"] or [0])
    span = s.get("span")
    axis_y = y + 14 + up_h + (54 if span else 32)
    f.add(f.line(x0, axis_y, x1, axis_y, t["struct"], 2))
    for i, lab in enumerate(ticks):
        tx = x0 + span_w * i / max(1, len(ticks) - 1)
        f.add(f.line(tx, axis_y - 4, tx, axis_y + 4, t["struct"], 1.4))
        anchor = "start" if i == 0 else "end" if i == len(ticks) - 1 else "middle"
        f.add(f.text(lab, tx, axis_y + 20, 12, t["faint"], anchor=anchor))
    sweep_from, sweep = BUILD_FROM + 0.1, 2.4
    for e, lines, cw, ch in sized:
        at = _need(e, "at", "timeline.event")
        px = pos(at)
        hit = sweep_from + at * sweep
        up = e.get("side", "up") == "up"
        key = bool(e.get("key"))
        cy = axis_y - 32 - ch if up and not span else axis_y - 54 - ch if up else axis_y + 32
        cx = min(max(px - cw / 2, M), W - M - cw)
        fill, stroke, color = (t["keyFill"], t["keyStroke"], t["keyText"]) if key else (t["node"], t["rule"], t["text"])
        mk = f.rect(cx, cy, cw, ch, fill, stroke, 1.4 if key else 1)
        for j, ln in enumerate(lines):
            mk += f.text(ln, cx + 10, cy + 20 + j * 19, 13, color, 600 if key else None, box=(cx, cy, cw, ch))
        link_top, link_bot = (cy + ch, axis_y) if up else (axis_y, cy)
        mk = f.line(px, link_top, px, link_bot, t["keyStroke"] if key else t["rule"], 1) + mk
        mk += f'<circle cx="{px:.1f}" cy="{axis_y:.1f}" r="{5 if key else 4}" fill="{t["dot"] if key else t["struct"]}"/>'
        f.enter(mk, hit, 0.35, "rise")
    if span:
        sx0, sx1 = pos(span["from"]), pos(span["to"])
        by = axis_y - 12
        mk = f.line(sx0, by, sx1, by, t["keyStroke"], 1.6) + f.line(sx0, by - 4, sx0, by + 4, t["keyStroke"], 1.6) + f.line(sx1, by - 4, sx1, by + 4, t["keyStroke"], 1.6)
        mk += f.text(_label(span["label"], "时长"), (sx0 + sx1) / 2, by - 8, 15, t["keyText"], 600, "middle")
        f.enter(mk, sweep_from + span["to"] * sweep, 0.35)
    f.tracer([(x0, axis_y), (x1, axis_y)], sweep_from, sweep)
    return axis_y + 28 + (down_h + 16 if down_h else 0)


def stack(f: Fig, s: dict, y: float) -> float:
    """层层垫高：自下而上出现，顶部可放入口标签。layers 按自底向上写。"""
    t, layers = f.t, _need(s, "layers", "stack")
    _at_most_keys(layers, 1, "stack")
    if not 2 <= len(layers) <= 5:
        raise SpecError("stack 放 2–5 层")
    h, gap = 44, 8
    y += 14
    top_label = s.get("top")
    top_y = y
    if top_label:
        y += 42
    n = len(layers)
    at = BUILD_FROM + 0.1
    for i, layer in enumerate(layers):
        ly = y + (n - 1 - i) * (h + gap)
        key = bool(layer.get("key"))
        fill, stroke, color = (t["keyFill"], t["keyStroke"], t["keyText"]) if key else (t["node"], t["struct"], t["text"])
        desc = layer.get("desc", "")
        box = (M, ly, INNER, h)
        lab = _label(layer["label"], "层")
        if est_width(lab, 14) + est_width(desc, 13) + 38 > INNER:
            raise SpecError(f"层「{lab}」放不下：名称加说明要控制在一行内，缩短说明「{desc}」")
        mk = f.rect(M, ly, INNER, h, fill, stroke, 1.4)
        mk += f.text(lab, M + 12, ly + 27, 14, color, 600, box=box)
        if desc:
            mk += f.text(desc, W - M - 12, ly + 27, 13, t["keyText"] if key and t["keyFill"] != t["node"] else t["muted"], anchor="end", box=box)
        f.enter(mk, at, 0.4, "rise")
        at += 0.42
    if top_label:
        tw = est_width(top_label, 13) + 32
        tx = (W - tw) / 2
        mk = f.rect(tx, top_y, tw, 30, t["node"], t["keyStroke"], 1.6, 15)
        mk += f.text(_label(top_label, "顶部标签"), W / 2, top_y + 20, 14, t["keyText"], 600, "middle", box=(tx, top_y, tw, 30))
        f.enter(mk, at, 0.4, "rise")
    return y + n * h + (n - 1) * gap + 2


def _qbez(p0, c, p1, n=14):
    return [((1 - u) ** 2 * p0[0] + 2 * (1 - u) * u * c[0] + u * u * p1[0],
             (1 - u) ** 2 * p0[1] + 2 * (1 - u) * u * c[1] + u * u * p1[1]) for u in (i / n for i in range(n + 1))]


def route(f: Fig, s: dict, y: float) -> float:
    """一个来源分发到多个去处。内容常驻，小圆点轮流走向每个去处（巡游）。"""
    t = f.t
    src, targets = _need(s, "source", "route"), _need(s, "targets", "route")
    _at_most_keys(targets, 1, "route")
    if not 2 <= len(targets) <= 4:
        raise SpecError("route 放 2–4 个去处")
    f.mode = "tour"
    sw, sh = max(est_width(src["label"], 15) + 36, 136), 56 if src.get("sub") else 42
    sy = y + 16
    gap = 8
    tw = (INNER - gap * (len(targets) - 1)) / len(targets)
    ty = sy + sh + 74
    th = 62
    centers = [M + tw / 2 + i * (tw + gap) for i in range(len(targets))]
    start = (W / 2, sy + sh)
    curves = []
    for cx in centers:
        end = (cx, ty)
        ctrl = (cx, sy + sh + 18)
        curves.append(_qbez(start, ctrl, end))
        f.add(f'<path d="M{start[0]:.1f} {start[1]:.1f}Q{ctrl[0]:.1f} {ctrl[1]:.1f} {end[0]:.1f} {end[1]:.1f}" fill="none" stroke="{t["struct"]}" stroke-width="2" stroke-linecap="round"/>')
    box = ((W - sw) / 2, sy, sw, sh)
    f.add(f.rect(*box, t["node"], t["struct"], 2))
    f.add(f.text(_label(src["label"], "来源"), W / 2, sy + 24 if src.get("sub") else sy + 27, 15, t["text"], 600, "middle", box=box))
    if src.get("sub"):
        f.add(f.text(_label(src["sub"], "来源说明"), W / 2, sy + 43, 12, t["faint"], anchor="middle", box=box))
    if s.get("edge"):
        f.add(f.text(_label(s["edge"], "连线说明"), W / 2 + 8, sy + sh + 50, 12, t["faint"]))
    step = 1.5
    for i, (cx, tgt) in enumerate(zip(centers, targets)):
        x = cx - tw / 2
        key = bool(tgt.get("key"))
        fill, stroke, color = (t["keyFill"], t["keyStroke"], t["keyText"]) if key else (t["node"], t["rule"], t["text"])
        b = (x, ty, tw, th)
        f.add(f.rect(*b, fill, stroke, 1.6 if key else 1))
        size = 15 if key else 14
        for j, ln in enumerate(wrap(_label(tgt["label"], "去处"), size, tw - 10)[:2]):
            f.add(f.text(ln, cx, ty + 26 + j * 18, size, color, 600, "middle", box=b))
        if tgt.get("sub"):
            f.add(f.text(_label(tgt["sub"], "去处说明"), cx, ty + 46, 12, t["keyText"] if key and t["keyFill"] != t["node"] else t["faint"], anchor="middle", box=b))
        a0 = 0.3 + i * step
        f.tracer(curves[i], a0, 0.7)
        f.glow(f.rect(x - 3, ty - 3, tw + 6, th + 6, "none", t["keyStroke"], 2, 10), [(a0 + 0.65, a0 + step - 0.15)])
    f.fixed_dur = round(0.5 + len(targets) * step, 2)
    return ty + th + 4


def cycle(f: Fig, s: dict, y: float) -> float:
    """闭环：圆点绕一圈，节点依次亮起；走完一圈后中心数字变成结果。"""
    t, nodes = f.t, _need(s, "nodes", "cycle")
    if not 3 <= len(nodes) <= 5:
        raise SpecError("cycle 放 3–5 个节点")
    center = s.get("center", {})
    r = 90
    cx, cy = W / 2, y + 30 + r
    f.add(f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="none" stroke="{t["rule"]}" stroke-width="2"/>')
    step = 0.9
    lap_from = BUILD_FROM - 0.4
    n = len(nodes)
    ang = lambda k: -math.pi / 2 + 2 * math.pi * k / n
    free_l, free_r = M, W - M  # 中心数字可用的横向空间，由左右节点挤出来
    for k, label in enumerate(nodes):
        a = ang(k)
        nx, ny = cx + r * math.cos(a), cy + r * math.sin(a)
        lab = _label(label, "节点")
        pw, ph = est_width(lab, 14) + 24, 34
        px = min(max(nx - pw / 2, M - 8), W - M + 8 - pw)
        if abs(ny - cy) < 50:
            if nx < cx:
                free_l = max(free_l, px + pw)
            else:
                free_r = min(free_r, px)
        mk = f.rect(px, ny - ph / 2, pw, ph, t["node"], t["struct"], 1.4, 17)
        mk += f.text(lab, px + pw / 2, ny + 5, 14, t["text"], 600, "middle", box=(px, ny - ph / 2, pw, ph))
        hit = lap_from + k * step
        f.add(mk)
        f.glow(f.rect(px - 3, ny - ph / 2 - 3, pw + 6, ph + 6, "none", t["keyStroke"], 2, 20), [(hit, hit + 0.5)])
    pts = [(cx + r * math.cos(-math.pi / 2 + 2 * math.pi * i / 48), cy + r * math.sin(-math.pi / 2 + 2 * math.pi * i / 48)) for i in range(49)]
    f.tracer(pts, lap_from, step * n)
    swap_at = lap_from + step * n
    if center:
        if center.get("label"):
            f.add(f.text(center["label"], cx, cy - 26, 13, t["muted"], anchor="middle"))
        to = str(_need(center, "to", "cycle.center"))
        room = min(cx - free_l, free_r - cx) * 2 - 16
        widest = max(glyphs(v, t["displayFont"], 40, cx, cy)[1] for v in (to, str(center.get("from", to))))
        big = max(20, int(min(40, 40 * room / widest)))
        if center.get("from") is not None:
            f.glow(f.display(str(center["from"]), cx, cy + 16, big, t["faint"]), [(RESET_TO, swap_at - 0.15)])
            f.swap(f.display(to, cx, cy + 16, big, t["keyStroke"] if t["keyFill"] == t["node"] else t["text"]),
                   [(0, 1, LIN), (RESET_FROM, 1, LIN), (RESET_TO, 0, EASE), (swap_at, 0, LIN), (swap_at + 0.3, 1, EASE)])
        else:
            f.add(f.display(to, cx, cy + 16, big, t["text"]))
        if center.get("note"):
            f.add(f.text(center["note"], cx, cy + 38, 13, t["muted"], anchor="middle"))
    return cy + r + 24


def bars(f: Fig, s: dict, y: float) -> float:
    """指标对比：每行一个对象，每列一个指标。条形按序生长，key 行用强调色并圈出。"""
    t = f.t
    cols, rows = _need(s, "columns", "bars"), _need(s, "rows", "bars")
    _at_most_keys(rows, 1, "bars")
    if not 1 <= len(cols) <= 2 or not 2 <= len(rows) <= 5:
        raise SpecError("bars 放 1–2 列、2–5 行")
    y += 10
    label_w = max(est_width(r["label"], 13) for r in rows) + 6
    gap = 14
    cw = (INNER - label_w - 8 - gap * (len(cols) - 1)) / len(cols)
    xs = [M + label_w + 8 + i * (cw + gap) for i in range(len(cols))]
    for x, c in zip(xs, cols):
        f.add(f.text(_label(c["label"], "列名"), x, y + 12, 12, t["faint"]))
    y += 24
    at = BUILD_FROM + 0.1
    rh = 58
    rings = []
    for row in rows:
        key = bool(row.get("key"))
        f.add(f.text(_label(row["label"], "行名"), M, y + 28, 13, t["keyText"] if key and t["keyFill"] == t["node"] else t["text"], 600))
        for x, c, v in zip(xs, cols, row["values"]):
            frac = float(v) / float(c["max"])
            if not 0 < frac <= 1:
                raise SpecError(f"{row['label']} 的值 {v} 超出 max={c['max']}")
            disp = f"{c.get('prefix', '')}{v}{c.get('suffix', '')}"
            f.add(f.text(disp, x, y + 29, 19, t["keyText"] if key and t["keyFill"] == t["node"] else t["text"], 600))
            bw = max(cw * frac, 6)
            f.add(f.rect(x, y + 37, cw, 6, t["sunken"], rx=3))
            f.enter(f.rect(0, 0, bw, 6, t["keyStroke"] if key and t["keyFill"] == t["node"] else t["struct"], rx=3), at, 0.5, "grow", (x, y + 37))
            at += 0.12
        if key:
            rings.append(f.rect(M - 6, y + 6, INNER + 12, rh - 6, "none", t["keyStroke"], 1.6, 10))
        at += 0.2
        y += rh
    for ring in rings:
        f.enter(ring, at + 0.2, 0.3)
    return y + 2


BUILDERS = {"sequence": sequence, "timeline": timeline, "stack": stack, "route": route, "cycle": cycle, "bars": bars}
