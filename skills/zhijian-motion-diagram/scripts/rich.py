"""重型模板：好几路同时在动，全部由数据驱动。模型只写数据，脚本负责编排时间、密度、强调和复位。

- pulse：日历热力图逐周点亮 + 累计数滚动 + 几类对象按期结算的排名赛跑（领跑换色、关键对象最大一跳自动标注）。
- flow：来源 → 中枢 → 去处的粒子流。每期粒子密度按数据，当期主力实底高亮，中枢每期脉冲，去处累计数滚动。

输出是自由编排草稿（标题写成 data-display），由 free.compile_svg 转路径、压缩，再走同一套硬检查。
"""
from __future__ import annotations

import datetime as dt
import math
import re
from xml.sax.saxutils import escape

from core import SpecError, balance, est_width

LIN, ENTER, MOVE = "0 0 1 1", "0.16 1 0.3 1", "0.42 0 0.58 1"
EPS = 0.004
RICH_MAX_KB = 160  # 重型模板：粒子和逐期数字占体积，单张上限放宽；公众号整篇草稿已实测能存


# ---------------------------------------------------------------- 动画底座
class Clock:
    def __init__(self, dur: float):
        self.dur = dur

    def anim(self, points, attr="opacity", kind=None, ease=MOVE) -> str:
        """points: [(0–1 时刻, 值)]。值相同的段线性，其余用 ease；全线性时不写 keySplines。"""
        pts = []
        for t, v in points:
            t = round(min(max(float(t), 0.0), 1.0), 4)
            if pts and t <= pts[-1][0]:
                t = round(pts[-1][0] + 0.0005, 4)
            pts.append((t, v))
        if pts[0][0] != 0:
            pts.insert(0, (0, pts[0][1]))
        if pts[-1][0] < 1:
            pts.append((1, pts[-1][1]))
        elif pts[-1][0] > 1:
            pts[-1] = (1, pts[-1][1])
        fmt = (lambda v: " ".join(_n(x) for x in v)) if isinstance(pts[0][1], tuple) else _n
        sp = [LIN if a == b else ease for (_, a), (_, b) in zip(pts, pts[1:])]
        spl = "" if all(x == LIN for x in sp) else f' calcMode="spline" keySplines="{";".join(sp)}"'
        tag = "animateTransform" if kind else "animate"
        typ = f' type="{kind}"' if kind else ""
        kt = ";".join("0" if t == 0 else "1" if t == 1 else f"{t:.4f}".rstrip("0") for t, _ in pts)
        return (f'<{tag} attributeName="{"transform" if kind else attr}"{typ} dur="{_n(self.dur)}s" repeatCount="indefinite" '
                f'keyTimes="{kt}" values="{";".join(fmt(v) for _, v in pts)}"{spl}/>')


def _n(v) -> str:
    if isinstance(v, float):
        return f"{v:.2f}".rstrip("0").rstrip(".") if abs(v) < 10 else f"{v:.1f}".rstrip("0").rstrip(".")
    return str(v)


def _text(x, y, s, size, fill, weight=None, anchor="start") -> str:
    if size < 12:
        raise SpecError(f"字号 {size} 小于手机下限 12：{s}")
    w = f' font-weight="{weight}"' if weight else ""
    a = f' text-anchor="{anchor}"' if anchor != "start" else ""
    return f'<text x="{_n(float(x))}" y="{_n(float(y))}" font-size="{size}"{w} fill="{fill}"{a}>{escape(str(s))}</text>'


def _num(v: float) -> str:
    return f"{int(round(v)):,}"


def _stepper(c: Clock, x, y, values, times, size, fill, weight="600", anchor="end", end=0.95) -> list[str]:
    """数字或标签按 times 切换。末值是基态（删动画后看到的就是它），首值也在复位段显示。相邻重复值合并。"""
    merged = []
    for v, t in zip(values, times):
        if merged and merged[-1][0] == v:
            continue
        merged.append((v, t))
    out, n, reset = [], len(merged), end + 0.02
    for i, (v, t0) in enumerate(merged):
        t1 = merged[i + 1][1] if i + 1 < n else reset
        tx = _text(x, y, v, size, fill, weight, anchor)
        if n == 1:
            out.append(tx)
        elif i == n - 1:
            out.append(f'<g>{c.anim([(0, 0), (t0, 0), (t0 + EPS, 1), (reset, 1), (reset + EPS, 0)], ease=LIN)}{tx}</g>')
        elif i == 0:
            out.append(f'<g opacity="0">{c.anim([(0, 1), (t1, 1), (t1 + EPS, 0), (reset, 0), (reset + EPS, 1)], ease=LIN)}{tx}</g>')
        else:
            out.append(f'<g opacity="0">{c.anim([(0, 0), (t0, 0), (t0 + EPS, 1), (t1, 1), (t1 + EPS, 0)], ease=LIN)}{tx}</g>')
    return out


def _short(p: str) -> str:
    """期名的短形式：「2026 · 11月」→「11月」，用在标注里。"""
    return re.split(r"[·・]", p)[-1].strip()


def _runs(idx: list[int]) -> list[tuple[int, int]]:
    """[2,3,4,7] → [(2,5),(7,8)]：连续的期合并成一段，避免相邻期之间闪一下。"""
    runs: list[list[int]] = []
    for i in idx:
        if runs and runs[-1][1] == i:
            runs[-1][1] = i + 1
        else:
            runs.append([i, i + 1])
    return [(a, b) for a, b in runs]


# ---------------------------------------------------------------- 通用校验与骨架
def _need(obj: dict, key: str, where: str):
    if obj.get(key) in (None, "", [], {}):
        raise SpecError(f"{where} 缺 {key}")
    return obj[key]


def _numbers(vals, n: int, where: str) -> list[float]:
    if not isinstance(vals, list) or len(vals) != n:
        raise SpecError(f"{where} 的 values 要有 {n} 个数（和 periods 一一对应），收到 {len(vals) if isinstance(vals, list) else vals!r}")
    out = []
    for v in vals:
        if not isinstance(v, (int, float)) or v < 0:
            raise SpecError(f"{where} 的 values 只能是不小于 0 的数，收到 {v!r}")
        out.append(float(v))
    return out


def _fits(s: str, size: float, max_w: float, where: str):
    if est_width(s, size) > max_w:
        raise SpecError(f"{where}「{s}」太长（约 {est_width(s, size):.0f}px，限 {max_w:.0f}px），缩短")


def _frame(t: dict, title: str, conclusion: str, H: float, body: list[str]) -> str:
    """纸底、判断式标题、分隔线、两行结论。conclusion 里用 [[..]] 标强调词。"""
    plain = conclusion.replace("[[", "").replace("]]", "")
    lines = balance(plain, 15, 320)
    if len(lines) > 2:
        raise SpecError(f"结论句超过两行：{plain}")
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 360 {_n(float(H))}">',
           f'<rect x="0" y="0" width="360" height="{_n(float(H))}" fill="{t["bg"]}"/>',
           f'<text data-display="1" x="180" y="45" font-size="24" text-anchor="middle" fill="{t["text"]}">{escape(title)}</text>',
           f'<line x1="20" y1="62" x2="340" y2="62" stroke="{t["rule"]}" stroke-width="1"/>']
    out += body
    fy = H - 58
    out.append(f'<line x1="20" y1="{_n(float(fy))}" x2="340" y2="{_n(float(fy))}" stroke="{t["rule"]}" stroke-width="1"/>')
    # 把 [[..]] 落到折好的行上
    marks = [m.group(1) for m in re.finditer(r"\[\[(.+?)\]\]", conclusion)]
    for i, ln in enumerate(lines):
        s = escape(ln)
        for m in marks:
            s = s.replace(escape(m), f'<tspan fill="{t["keyText"]}">{escape(m)}</tspan>', 1)
        out.append(f'<text x="180" y="{_n(float(fy + 25 + i * 22))}" font-size="15" font-weight="600" fill="{t["text"]}" text-anchor="middle">{s}</text>')
    out.append("</svg>")
    return "\n".join(out)


def _card(t, x, y, w, h) -> str:
    return f'<rect x="{_n(float(x))}" y="{_n(float(y))}" width="{_n(float(w))}" height="{_n(float(h))}" rx="10" fill="{t["node"]}" stroke="{t["rule"]}" stroke-width="1"/>'


# ---------------------------------------------------------------- pulse
def pulse(spec: dict, t: dict) -> str:
    title, conclusion = _need(spec, "title", "pulse"), _need(spec, "conclusion", "pulse")
    race = spec.get("race")
    cal = spec.get("calendar")
    if not race:
        raise SpecError("pulse 要有 race（几类对象按期比累计量）；calendar（每日数）可选")
    periods = _need(race, "periods", "race")
    P = len(periods)
    if not 3 <= P <= 12:
        raise SpecError("race.periods 放 3–12 期")
    for p in periods:
        _fits(p, 13, 150, "race.periods 的期名")
    series = _need(race, "series", "race")
    if not 2 <= len(series) <= 5:
        raise SpecError("race.series 放 2–5 类")
    labels = [_need(s, "label", "race.series") for s in series]
    for s in labels:
        _fits(s, 13, 82, "race.series 的类名")
    if len(set(labels)) != len(labels):
        raise SpecError("race.series 的类名不能重复")
    inc = {s["label"]: _numbers(s.get("values"), P, f"race.series「{s['label']}」") for s in series}
    cum = {k: [sum(v[:i + 1]) for i in range(P)] for k, v in inc.items()}
    if any(cum[k][-1] <= 0 for k in cum):
        raise SpecError("race.series 每一类最终累计都要大于 0")
    key = race.get("key")
    if key is not None and key not in cum:
        raise SpecError(f"race.key「{key}」不在 series 的类名里：{labels}")
    unit = race.get("unit", "")

    dur = float(spec.get("dur", 15))
    c = Clock(dur)
    S0, S1, END = 0.05, 0.68, 0.94
    body: list[str] = []
    y = 74

    # —— 日历（可选）：时间轴由日历决定，期末按 race.ends 落在日历上 ——
    if cal:
        start = _date(_need(cal, "start", "calendar"), "calendar.start")
        counts = cal.get("counts")
        if not isinstance(counts, list) or not 28 <= len(counts) <= 210:
            raise SpecError("calendar.counts 写每日数，28–210 天")
        for v in counts:
            if not isinstance(v, (int, float)) or v < 0:
                raise SpecError(f"calendar.counts 只能是不小于 0 的数，收到 {v!r}")
        days = len(counts)
        end_d = start + dt.timedelta(days - 1)
        off = start.weekday()
        weeks = math.ceil((off + days) / 7)
        pitch = min(12.0, 292 / weeks)
        cs = round(pitch - 2, 1)

        def t_day(d):  # d: 距 start 的天数
            return S0 + (S1 - S0) * (d + off) / (weeks * 7)

        ends = race.get("ends")
        if ends:
            if len(ends) != P:
                raise SpecError(f"race.ends 要有 {P} 个日期（每期最后一天）")
            cp = [t_day((_date(e, "race.ends") - start).days + 1) for e in ends]
            if any(b <= a for a, b in zip(cp, cp[1:])) or cp[-1] > t_day(days) + 1e-6:
                raise SpecError("race.ends 要按时间递增，且不晚于日历最后一天")
            cp[-1] = S1
        else:
            cp = [t_day(days * (i + 1) / P) for i in range(P)]

        h = 200
        body.append(_card(t, 20, y, 320, h))
        body.append(_text(32, y + 22, cal.get("label", "每日数量"), 12, t["faint"]))
        body.append(_text(328, y + 22, cal.get("total_label", "累计"), 12, t["faint"], anchor="end"))
        body += _stepper(c, 32, y + 48, periods, [0] + cp[:-1], 13, t["text"], anchor="start", end=END)
        # 累计总数：约 12 跳
        steps = min(12, weeks)
        st = [0.0] + [S0 + (S1 - S0) * (i + 1) / steps for i in range(steps)]
        vals = ["0"] + [_num(sum(counts[:max(0, min(days, round((off + days) * (i + 1) / steps) - off))])) + unit for i in range(steps)]
        vals[-1] = _num(sum(counts)) + unit
        body += _stepper(c, 328, y + 50, vals, st, 20, t["struct"], end=END)
        gx, gy = 34.0, y + 80
        # 月份刻度
        m = dt.date(start.year, start.month, 1)
        last_x = -99.0
        while m <= end_d:
            d = max(0, (m - start).days)
            w = math.ceil((off + d) / 7) if m > start else 0
            x = gx + w * pitch
            nxt = dt.date(m.year + (m.month == 12), m.month % 12 + 1, 1)
            partial = m <= start and (nxt - start).days < 14  # 起始月只露几天就不标
            if x - last_x >= 26 and w < weeks and not partial:
                body.append(_text(x, gy - 6, f"{m.month}月", 12, t["faint"]))
                last_x = x
            m = dt.date(m.year + (m.month == 12), m.month % 12 + 1, 1)
        # 空格底：每个星期几一条虚线
        for r in range(7):
            cols = [w for w in range(weeks) if 0 <= w * 7 + r - off < days]
            if not cols:
                continue
            yy = gy + r * pitch + cs / 2
            body.append(f'<line x1="{_n(gx + cols[0] * pitch)}" y1="{_n(yy)}" x2="{_n(gx + cols[-1] * pitch + cs)}" y2="{_n(yy)}" '
                        f'stroke="{t["sunken"]}" stroke-width="{_n(cs)}" stroke-dasharray="{_n(cs)} {_n(pitch - cs)}"/>')
        # 有数的格子：四档深浅，各合并成一条路径
        nz = sorted(v for v in counts if v > 0)
        qs = [nz[int(len(nz) * q)] for q in (0.25, 0.5, 0.75)] if nz else [1, 2, 3]
        levels = [(0, qs[0], 0.28), (qs[0], qs[1], 0.5), (qs[1], qs[2], 0.74), (qs[2], float("inf"), 1)]
        for lo, hi, op in levels:
            d = "".join(f"M{_n(gx + ((i + off) // 7) * pitch)} {_n(gy + ((i + off) % 7) * pitch)}h{_n(cs)}v{_n(cs)}h-{_n(cs)}z"
                        for i, v in enumerate(counts) if v > 0 and lo < v <= hi)
            if d:
                body.append(f'<path d="{d}" fill="{t["struct"]}" opacity="{op}"/>')
        # 遮罩随扫描收缩 + 扫描线
        cw_, ch_ = weeks * pitch + 4, 7 * pitch + 4
        xr = gx - 2 + cw_
        body.append(f'<g opacity="0">{c.anim([(0, 1), (S1, 1), (S1 + 0.002, 0), (END + 0.02, 0), (END + 0.03, 1)], ease=LIN)}'
                    f'<g transform="translate({_n(xr)} {_n(gy - 2)})"><g>'
                    f'{c.anim([(0, (1, 1)), (S0, (1, 1)), (S1, (0.001, 1)), (END + 0.02, (0.001, 1)), (END + 0.025, (1, 1))], kind="scale", ease=LIN)}'
                    f'<rect x="-{_n(cw_)}" y="0" width="{_n(cw_)}" height="{_n(ch_)}" rx="0" fill="{t["node"]}"/></g></g></g>')
        body.append(f'<g opacity="0">{c.anim([(0, 0), (S0 - 0.01, 0), (S0, 1), (S1, 1), (S1 + 0.02, 0)], ease=LIN)}'
                    f'<g>{c.anim([(0, (gx - 2, 0)), (S0, (gx - 2, 0)), (S1, (gx + weeks * pitch, 0))], kind="translate", ease=LIN)}'
                    f'<line x1="0" y1="{_n(gy - 3)}" x2="0" y2="{_n(gy + 7 * pitch)}" stroke="{t["dot"]}" stroke-width="1.5" stroke-linecap="round"/></g></g>')
        # 峰值格与注释
        pi = max(range(days), key=lambda i: counts[i])
        pk = start + dt.timedelta(pi)
        px, py = gx + ((pi + off) // 7) * pitch, gy + ((pi + off) % 7) * pitch
        tp = t_day(pi) + 0.01
        pk_op = c.anim([(0, 0), (tp, 0), (tp + 0.03, 1), (END, 1), (END + 0.03, 0)], ease=ENTER)
        body.append(f'<g>{pk_op}<rect x="{_n(px - 2)}" y="{_n(py - 2)}" width="{_n(cs + 4)}" height="{_n(cs + 4)}" rx="3" fill="none" stroke="{t["dot"]}" stroke-width="1.8"/></g>')
        ly = gy + 7 * pitch + 22
        note = cal.get("peak_note") or f"单日最多 {_num(counts[pi])}{unit}（{pk.month}月{pk.day}日）"
        _fits(note, 12, 170, "calendar.peak_note")
        body.append(f'<g>{pk_op}<circle cx="{_n(gx + 3)}" cy="{_n(ly - 4)}" r="3.5" fill="{t["dot"]}"/>'
                    + _text(gx + 12, ly, note, 12, t["keyText"], "600") + '</g>')
        lx = 328 - 5 * 13 - 18
        body.append(_text(lx - 4, ly, "少", 12, t["faint"], anchor="end"))
        for i, op in enumerate([None, 0.28, 0.5, 0.74, 1]):
            fill, o = (t["sunken"], "") if op is None else (t["struct"], f' opacity="{op}"')
            body.append(f'<rect x="{_n(float(lx + i * 13))}" y="{_n(ly - 9.5)}" width="10" height="10" rx="2" fill="{fill}"{o}/>')
        body.append(_text(328, ly, "多", 12, t["faint"], anchor="end"))
        y += h + 12
    else:
        cp = [S0 + (S1 - S0) * (i + 1) / P for i in range(P)]
        body.append(_card(t, 20, y, 320, 46))
        body += _stepper(c, 32, y + 28, periods, [0] + cp[:-1], 13, t["text"], anchor="start", end=END)
        tot = [sum(cum[k][i] for k in cum) for i in range(P)]
        body.append(_text(250, y + 28, race.get("total_label", "合计"), 12, t["faint"], anchor="end"))
        body += _stepper(c, 328, y + 29, ["0"] + [_num(v) + unit for v in tot], [0] + cp, 18, t["struct"], end=END)
        # 进度条
        body.append(f'<rect x="32" y="{y + 38}" width="296" height="2" rx="1" fill="{t["sunken"]}"/>')
        body.append(f'<g transform="translate(32 {y + 38})"><g>{c.anim([(0, (0.001, 1)), (S0, (0.001, 1)), (S1, (1, 1)), (END, (1, 1)), (END + 0.04, (0.001, 1))], kind="scale", ease=LIN)}'
                    f'<rect x="0" y="0" width="296" height="2" rx="1" fill="{t["dot"]}"/></g></g>')
        y += 58

    # —— 排名赛跑 ——
    n = len(series)
    lh = 32
    h = 36 + n * lh + 24
    body.append(_card(t, 20, y, 320, h))
    body.append(_text(32, y + 22, race.get("label", "累计排名"), 12, t["faint"]))
    final_rank = sorted(cum, key=lambda k: -cum[k][-1])
    ranks = [sorted(cum, key=lambda k: -cum[k][i]) for i in range(P)]
    leaders = [r[0] if cum[r[0]][i] > 0 else None for i, r in enumerate(ranks)]
    lane0 = y + 36
    bx, bmax = 118.0, 162.0
    vmax = max(cum[k][-1] for k in cum)
    # 关键对象最大的一跳
    jump = None
    if key:
        ji = max(range(P), key=lambda i: inc[key][i])
        if inc[key][ji] > 0:
            jump = (ji, inc[key][ji])
    key_tag = None
    for k in labels:
        base_y = lane0 + final_rank.index(k) * lh
        dy = lambda i: (0, (ranks[i].index(k) - final_rank.index(k)) * lh)
        pos = [(0, dy(0))]
        for i in range(1, P):  # 名次跟数字同一刻换：第 i 期结算（cp[i]）时
            pos += [(cp[i], pos[-1][1]), (cp[i] + 0.03, dy(i))]
        pos += [(END + 0.01, pos[-1][1]), (END + 0.05, dy(0))]
        is_key = k == key
        lane = [f'<g>{c.anim(pos, kind="translate")}', _text(32, base_y + 17, k, 13, t["keyText"] if is_key else t["text"], "600")]
        wfin = bmax * cum[k][-1] / vmax
        frac = lambda i: (max(cum[k][i] / cum[k][-1], 0.002), 1)
        sc = [(0, (0.002, 1)), (cp[0], frac(0))]
        for i in range(1, P):
            sc += [(cp[i - 1] + 0.001, sc[-1][1]), (cp[i], frac(i))]
        sc += [(END, sc[-1][1]), (END + 0.05, (0.002, 1))]
        bar = lambda fill, op: (f'<g transform="translate({_n(bx)} {_n(base_y + 7)})"><g>{c.anim(sc, kind="scale")}'
                                f'<rect x="0" y="0" width="{_n(wfin)}" height="14" rx="3" fill="{fill}"{op}/></g></g>')
        lane.append(bar(t["struct"], ' opacity="0.82"'))
        wins = _runs([i for i in range(P) if leaders[i] == k])
        if wins:
            pts = [(0, 0)]
            for a, z in wins:
                ta = 0 if a == 0 else cp[a]
                tz = cp[z] if z < P else END + 0.04
                pts += ([(0, 1)] if ta == 0 else [(ta, 0), (ta + 0.02, 1)]) + [(tz, 1), (tz + 0.02, 0)]
            if pts[1] == (0, 1):
                pts = pts[1:]
            hide = "" if wins[-1][1] == P else ' opacity="0"'
            lane.append(f'<g{hide}>{c.anim(pts, ease=LIN)}{bar(t["dot"], "")}</g>')
        lane += _stepper(c, 328, base_y + 18, ["0"] + [_num(v) for v in cum[k]], [0] + cp, 13,
                         t["keyText"] if is_key else t["text"], end=END)
        if is_key and jump:
            ji, dv = jump
            tag = f"{_short(periods[ji])} +{_num(dv)}"
            ta = cp[ji]
            tag_op = c.anim([(0, 0), (ta, 0), (ta + 0.03, 1), (END, 1), (END + 0.03, 0)], ease=ENTER)
            tx = bx + wfin + 8
            if tx + est_width(tag, 12) <= 328 - est_width(_num(cum[k][-1]), 13) - 6:
                lane.append(f'<g>{tag_op}' + _text(tx, base_y + 18, tag, 12, t["keyText"], "600") + '</g>')
            else:  # 条形后放不下，挪到卡片底行右侧
                key_tag = (tag_op, f"{k} {tag}")
        lane.append("</g>")
        body += lane
    body.append(_text(32, lane0 + n * lh + 14, race.get("note", "强调色条是当期领先"), 12, t["faint"]))
    if key_tag:
        body.append(f'<g>{key_tag[0]}' + _text(328, lane0 + n * lh + 14, key_tag[1], 12, t["keyText"], "600", "end") + '</g>')
    y += h
    return _frame(t, title, conclusion, y + 12 + 58 + 6, body).replace("\n", "")


def _date(s, where: str) -> dt.date:
    try:
        return dt.date.fromisoformat(str(s))
    except ValueError:
        raise SpecError(f"{where} 要写成 YYYY-MM-DD，收到 {s!r}") from None


# ---------------------------------------------------------------- flow
TRIP = 0.055


def _cubic(p0, p1, p2, p3, n=7):
    pts = []
    for i in range(n + 1):
        u = i / n
        a, b, cc, d = (1 - u) ** 3, 3 * (1 - u) ** 2 * u, 3 * (1 - u) * u * u, u ** 3
        pts.append((round(a * p0[0] + b * p1[0] + cc * p2[0] + d * p3[0], 1),
                    round(a * p0[1] + b * p1[1] + cc * p2[1] + d * p3[1], 1)))
    return pts


def _particles(c: Clock, path, starts, r, fill, max_elems=12) -> list[str]:
    """沿折线跑的粒子。starts 是出发时刻；每个元素可以跑多趟，元素间轨道略错开、大小深浅不同。基态隐藏。"""
    pools: list[list[float]] = []
    for s in sorted(starts):
        for p in pools:
            if p[-1] + TRIP + 0.006 < s:
                p.append(s)
                break
        else:
            if len(pools) < max_elems:
                pools.append([s])
    out, n = [], len(path) - 1
    for k, trips in enumerate(pools):
        jit = ((k % 3) - 1) * 1.8
        pp = [path[0]] + [(x, round(y + jit, 1)) for x, y in path[1:-1]] + [path[-1]]
        rr, oo = (r, r * 0.7, r * 0.85)[k % 3], (1, 0.55, 0.8)[k % 3]
        tr, op = [(0, pp[0])], [(0, 0)]
        for s in trips:
            tr.append((s, pp[0]))
            tr += [(s + TRIP * i / n, p) for i, p in enumerate(pp[1:], 1)]
            tr.append((s + TRIP + 0.001, pp[0]))
            op += [(s, 0), (s + 0.006, oo), (s + TRIP - 0.006, oo), (s + TRIP, 0)]
        out.append(f'<g opacity="0">{c.anim(op, ease=LIN)}<g>{c.anim(tr, kind="translate", ease=LIN)}'
                   f'<circle cx="0" cy="0" r="{_n(float(rr))}" fill="{fill}"/></g></g>')
    return out


def flow(spec: dict, t: dict) -> str:
    title, conclusion = _need(spec, "title", "flow"), _need(spec, "conclusion", "flow")
    periods = _need(spec, "periods", "flow")
    P = len(periods)
    if not 3 <= P <= 12:
        raise SpecError("flow.periods 放 3–12 期")
    for p in periods:
        _fits(p, 13, 150, "flow.periods 的期名")
    src_spec, snk_spec = _need(spec, "sources", "flow"), _need(spec, "sinks", "flow")
    hubs = _need(spec, "hub", "flow")
    srcs = _need(src_spec, "items", "flow.sources")
    snks = _need(snk_spec, "items", "flow.sinks")
    if not 2 <= len(srcs) <= 6 or not 2 <= len(snks) <= 6:
        raise SpecError("flow.sources.items 和 flow.sinks.items 各放 2–6 个")
    for s in srcs:
        _fits(_need(s, "label", "flow.sources.items"), 12, 76, "来源名")
    for s in snks:
        _fits(_need(s, "label", "flow.sinks.items"), 12, 36, "去处名（最多 3 个字，留位置给累计数）")
    sv = {s["label"]: _numbers(s.get("values"), P, f"来源「{s['label']}」") for s in srcs}
    kv = {s["label"]: _numbers(s.get("values"), P, f"去处「{s['label']}」") for s in snks}
    if len(sv) != len(srcs) or len(kv) != len(snks):
        raise SpecError("来源名、去处名各自不能重复")
    hub_label = _need(hubs, "label", "flow.hub")
    _fits(hub_label, 13, 56, "flow.hub.label")
    if hubs.get("sub"):
        _fits(hubs["sub"], 12, 60, "flow.hub.sub")
    key = snk_spec.get("key")
    if key is not None and key not in kv:
        raise SpecError(f"flow.sinks.key「{key}」不在去处名里：{list(kv)}")
    skey = src_spec.get("key")
    if skey is not None and skey not in sv:
        raise SpecError(f"flow.sources.key「{skey}」不在来源名里：{list(sv)}")
    totals = spec.get("totals", {})
    lead_label = spec.get("lead_label", "主力")

    dur = float(spec.get("dur", 20))
    c = Clock(dur)
    S0, S1, END = 0.04, 0.80, 0.95
    span = (S1 - S0) / P
    mt = [S0 + span * i for i in range(P + 1)]
    tot_s = [sum(v[i] for v in sv.values()) for i in range(P)]
    floor = 0.1 * max(tot_s) if max(tot_s) else 1
    leader = [max(sv, key=lambda k: sv[k][i]) if tot_s[i] >= floor else None for i in range(P)]
    body: list[str] = []

    # —— 顶栏 ——
    y = 74
    body.append(_card(t, 20, y, 320, 62))
    body += _stepper(c, 32, y + 25, periods, mt[:-1], 13, t["text"], anchor="start", end=END)
    body += _stepper(c, 32, y + 48, [f"{lead_label} {leader[i]}" if leader[i] else f"{lead_label} —" for i in range(P)],
                     mt[:-1], 12, t["keyText"], anchor="start", end=END)
    cs_, ck_ = [], []
    for i in range(P):
        cs_.append(_num(sum(tot_s[:i + 1])))
        ck_.append(_num(sum(sum(v[:i + 1]) for v in kv.values())))
    body.append(_text(240, y + 25, totals.get("sources", "流入"), 12, t["faint"], anchor="end"))
    body += _stepper(c, 328, y + 26, ["0"] + cs_, [0] + mt[1:], 15, t["text"], end=END)
    body.append(_text(240, y + 49, totals.get("sinks", "沉淀"), 12, t["faint"], anchor="end"))
    body += _stepper(c, 328, y + 50, ["0"] + ck_, [0] + mt[1:], 15, t["struct"], end=END)

    # —— 主体：来源 → 中枢 → 去处 ——
    rows = max(len(srcs), len(snks))
    gapy = 44
    top = y + 62 + 46
    hub = (180.0, top + gapy * (rows - 1) / 2)
    R = 34
    sx0, sx1, tx0, tx1 = 20, 104, 252, 340
    s_y = [hub[1] + gapy * (i - (len(srcs) - 1) / 2) for i in range(len(srcs))]
    t_y = [hub[1] + gapy * (i - (len(snks) - 1) / 2) for i in range(len(snks))]
    body.append(_text(sx0, top - 24, src_spec.get("label", "来源"), 12, t["faint"]))
    body.append(_text(tx1, top - 24, snk_spec.get("label", "去处"), 12, t["faint"], anchor="end"))

    def curve_in(yy):
        ang = math.atan2(yy - hub[1], hub[0] - sx1)
        ex, ey = hub[0] - R * math.cos(ang), hub[1] + R * math.sin(ang)
        return (sx1 + 2, yy), (sx1 + 32, yy), (ex - 24, ey), (ex, ey)

    def curve_out(yy):
        ang = math.atan2(yy - hub[1], tx0 - hub[0])
        ex, ey = hub[0] + R * math.cos(ang), hub[1] + R * math.sin(ang)
        return (ex, ey), (ex + 22, ey), (tx0 - 28, yy), (tx0 - 2, yy)

    def cpath(p):
        return "M{} {}C{} {} {} {} {} {}".format(*(_n(float(v)) for q in p for v in q))

    cin, cout = [curve_in(v) for v in s_y], [curve_out(v) for v in t_y]
    max_si, max_ki = max(sum(v) for v in sv.values()) or 1, max(sum(v) for v in kv.values()) or 1
    for p, vals in zip(cin, sv.values()):
        k = 1 + round(2 * sum(vals) / max_si)
        for j in range(k):
            off = (j - (k - 1) / 2) * 2.2
            body.append(f'<path d="{cpath([(x, yy + off) for x, yy in p[:2]] + list(p[2:]))}" fill="none" stroke="{t["struct"]}" stroke-opacity="0.22" stroke-width="1"/>')
    for p, vals in zip(cout, kv.values()):
        k = 1 + round(2 * sum(vals) / max_ki)
        for j in range(k):
            off = (j - (k - 1) / 2) * 2.2
            body.append(f'<path d="{cpath(list(p[:2]) + [(x, yy + off) for x, yy in p[2:]])}" fill="none" stroke="{t["dot"]}" stroke-opacity="0.3" stroke-width="1"/>')

    vmax_s = max(max(v) for v in sv.values()) or 1
    vmax_k = max(max(v) for v in kv.values()) or 1
    for idx, vals in enumerate(sv.values()):
        starts = []
        for i, v in enumerate(vals):
            if v > 0:
                n = max(1, round(12 * v / vmax_s))
                starts += [mt[i] + span * (j + 0.15 * (idx % 3)) / n for j in range(n)]
        body += _particles(c, _cubic(*cin[idx]), starts, 2.6, t["dot"] if list(sv)[idx] == skey else t["struct"])
    for idx, vals in enumerate(kv.values()):
        starts = []
        for i, v in enumerate(vals):
            if v > 0:
                n = max(1, round(10 * v / vmax_k))
                starts += [mt[i] + span * (j + 0.5 + 0.12 * (idx % 3)) / n for j in range(n)]
        body += _particles(c, _cubic(*cout[idx]), starts, 2.6, t["dot"])

    for idx, name in enumerate(sv):
        yy = s_y[idx]
        pill = lambda fill, stroke: f'<rect x="{sx0}" y="{_n(yy - 14)}" width="{sx1 - sx0}" height="28" rx="14" fill="{fill}"{stroke}/>'
        body.append(pill(t["node"], f' stroke="{t["rule"]}" stroke-width="1"'))
        body.append(_text((sx0 + sx1) / 2, yy + 4.5, name, 12, t["keyText"] if name == skey else t["text"], "600", "middle"))
        runs = _runs([i for i in range(P) if leader[i] == name])
        if runs:
            pts = [(0, 0)]
            for a, z in runs:
                pts += [(mt[a], 0), (mt[a] + 0.012, 1), (mt[z], 1), (mt[z] + 0.012, 0)]
            body.append(f'<g opacity="0">{c.anim(pts, ease=LIN)}{pill(t["struct"], "")}'
                        + _text((sx0 + sx1) / 2, yy + 4.5, name, 12, t["bg"], "600", "middle") + '</g>')

    pulse_pts, pop = [(0, (1, 1))], [(0, 0)]
    for i in range(P):
        if tot_s[i] >= floor:
            t0 = mt[i] + 0.004
            pulse_pts += [(t0, (1, 1)), (t0 + 0.04, (1.45, 1.45))]
            pop += [(t0, 0), (t0 + 0.004, 0.7), (t0 + 0.04, 0)]
    body.append(f'<g transform="translate({_n(hub[0])} {_n(hub[1])})"><g opacity="0">{c.anim(pop, ease=LIN)}'
                f'<g>{c.anim(pulse_pts, kind="scale", ease=ENTER)}<circle cx="0" cy="0" r="{R}" fill="none" stroke="{t["dot"]}" stroke-width="2"/></g></g></g>')
    body.append(f'<circle cx="{_n(hub[0])}" cy="{_n(hub[1])}" r="{R}" fill="{t["struct"]}"/>')
    if hubs.get("sub"):
        body.append(_text(hub[0], hub[1] - 4, hub_label, 13, t["bg"], "600", "middle"))
        body.append(_text(hub[0], hub[1] + 13, hubs["sub"], 12, t["bg"], None, "middle"))
    else:
        body.append(_text(hub[0], hub[1] + 4.5, hub_label, 13, t["bg"], "600", "middle"))

    for idx, name in enumerate(kv):
        yy = t_y[idx]
        body.append(f'<rect x="{tx0}" y="{_n(yy - 14)}" width="{tx1 - tx0}" height="28" rx="14" fill="{t["node"]}" stroke="{t["rule"]}" stroke-width="1"/>')
        body.append(_text(tx0 + 12, yy + 4.5, name, 12, t["text"], "600"))
        cum = [_num(sum(kv[name][:i + 1])) for i in range(P)]
        body += _stepper(c, tx1 - 11, yy + 4.5, ["0"] + cum, [0] + mt[1:], 12,
                         t["keyText"] if name == key else t["struct"], end=END)

    y = top + gapy * (rows - 1) + 36
    # —— 底部：每期流入总量 ——
    strip = spec.get("strip", {})
    if strip is not False:
        body.append(_card(t, 20, y, 320, 96))
        body.append(_text(32, y + 20, strip.get("label", "每期流入"), 12, t["faint"]))
        pk = max(range(P), key=lambda i: tot_s[i])
        note = strip.get("peak_note") or f"峰值 {_short(periods[pk])} {_num(tot_s[pk])}{strip.get('unit', '')}"
        _fits(note, 12, 170, "strip.peak_note")
        body.append(_text(328, y + 20, note, 12, t["keyText"], "600", "end"))
        base = y + 70
        gap = 296 / P
        bw = min(18.0, gap * 0.7)
        vmax = max(tot_s) or 1
        ticks = strip.get("ticks") or [str(i + 1) for i in range(P)]
        if len(ticks) != P:
            raise SpecError(f"strip.ticks 要有 {P} 个（和 periods 对应）")
        for i in range(P):
            hh = max(2.0, 38 * tot_s[i] / vmax)
            x = 32 + i * gap + (gap - bw) / 2
            fill, op = (t["dot"], "1") if i == pk else (t["struct"], "0.55")
            g = c.anim([(0, (1, 0.02)), (mt[i], (1, 0.02)), (mt[i] + 0.03, (1, 1)), (END, (1, 1)), (END + 0.03, (1, 0.02))], kind="scale", ease=ENTER)
            body.append(f'<g transform="translate({_n(x)} {_n(base)})"><g>{g}<rect x="0" y="{_n(-hh)}" width="{_n(bw)}" height="{_n(hh)}" rx="2" fill="{fill}" opacity="{op}"/></g></g>')
            _fits(ticks[i], 12, gap - 2, "strip.ticks")
            body.append(_text(x + bw / 2, base + 16, ticks[i], 12, t["faint"], None, "middle"))
        y += 96
    return _frame(t, title, conclusion, y + 12 + 58 + 6, body).replace("\n", "")


RICH = {"pulse": pulse, "flow": flow}
