# 规格字段

```json
{"theme": "zhijian-paper", "figures": [{"id": "英文短名", "type": "...", "kicker": "可选眉题", "title": "结论式标题", "conclusion": "结论句", ...}]}
```

通用限制：`title` 不超过 13 个汉字，`conclusion` 不超过两行（一行约 21 字），节点文字不超过 12 字，`key` 是强调色。主题：`zhijian-paper`（默认）、`zhijian-ink`、`terminal`（实验，非品牌）。

## 怎么选结构

| 要讲的关系 | type | 动法 |
|---|---|---|
| 前后对比、一串步骤、哪一段没变 | `sequence` | 块按序生长，key 块长得慢 |
| 事情发生的先后、隔了多久 | `timeline` | 圆点走过时间轴，事件依次出现 |
| 层层依赖、底层撑上层 | `stack` | 自下而上垫高 |
| 一分多、同一入口换去处 | `route` | 内容常驻，圆点轮流走向每个去处 |
| 闭环、前后数字变化 | `cycle` | 圆点绕一圈，节点依次亮起，中心数字切换 |
| 多个对象比指标 | `bars` | 条形按序生长 |
| 一段时间里几类对象此消彼长、谁先谁后反超 | `pulse` | 重型：日历逐周点亮、累计数滚动、按期排名赛跑，关键对象最大一跳自动标出 |
| 多个来源汇进一处、再分流出去，来源轮流当主力 | `flow` | 重型：粒子按每期数据流进中枢再分流，主力实底高亮，中枢每期脉冲 |

`route` 的内容始终可见，是最稳妥的动法。读者在哪个时刻看到都完整，优先考虑。

`pulse` 和 `flow` 是重型模板：好几路同时动，单张 40–120KB（上限 160KB）。只填数据，时间编排、粒子密度、领跑换色、强调标注都由脚本按数据算。它们最能撑场面，但前提是有一串真实的分期数据（每天、每周或每月的数）；只有两三个数时用 `bars` 或 `cycle`。一篇最多放一两张。完整范例：[examples/rich.json](../examples/rich.json)。

## sequence

`rows`：每行 `label`、`segments`，可加 `static: true` 做不动的参照行。`segments`：`label`、`len`（比例）、`key`。`axis` 可选，写在最后一行下方。

块宽按 `len` 成比例，读者会读成时长或分量。只是步骤没有比例关系时，所有 `len` 写相同的值。

## timeline

`ticks` 刻度文字（可选）；`events` 2–4 个：`at`（0–1 的位置）、`label`、`side`（`up`/`down`）、`key`；`span` 可选：`from`、`to`、`label`。相邻事件放在轴的两侧。

## stack

`layers` 2–5 层，**自底向上写**：`label`、`desc`、`key`。名称加说明要放进一行。`top` 可选，是顶部入口标签。

## route

`source`：`label`、`sub`。`targets` 2–4 个：`label`、`sub`、`key`。`edge` 可选，是连线说明。

## cycle

`nodes` 3–5 个，从顶部顺时针。`center` 可选：`label`、`from`、`to`、`note`。写了 `from` 才会切换数字；放不下时数字自动缩小。

## bars

`columns` 1–2 个：`label`、`max`、`prefix`、`suffix`。`rows` 2–5 行：`label`、`values`（顺序对应列）、`key`。值必须大于 0 且不超过 `max`。

## pulse（重型）

```json
{"type": "pulse", "title": "...", "conclusion": "结论里可用 [[强调词]]",
 "calendar": {"label": "知识库每日提交", "total_label": "累计提交", "start": "2026-06-29", "counts": [3, 0, 12, ...]},
 "race": {"label": "四类工作，累计提交排名", "periods": ["2026 · 7月", "..."],
          "ends": ["2026-07-31", "..."],
          "series": [{"label": "培训课程", "values": [95, 437, ...]}], "key": "客户交付", "note": "赭石条是当月领跑"}}
```

- `race.periods` 3–12 期；`series` 2–5 类，类名约 6 个字以内。`values` 写**每期新增量**（不是累计），个数等于期数，脚本自己累加。
- `key` 可选：这一类的名字变强调色，并自动在它增量最大的那一期标出「期名 +增量」。
- `calendar` 可选，写每日数：`start` 是第一天（YYYY-MM-DD），`counts` 从这天起每天一个数，28–210 天。`race.ends` 只在有日历时有用：写每期最后一天，排名按这些日子结算；不写就把日历平均分。没有日历就不写 `ends`。峰值那天自动圈出，`peak_note` 可改注释文字。没有日历时顶部换成期名、合计数和进度条。
- `race.label` 是排名卡片的小标题，`race.note` 是卡片底部的说明（默认「强调色条是当期领先」），`race.total_label` 是没有日历时顶部合计的名字。
- `unit` 可选，加在数字后面。`dur` 可选，默认 15 秒。

## flow（重型）

```json
{"type": "flow", "title": "...", "conclusion": "...",
 "periods": ["2026 · 1月", "..."], "lead_label": "主力",
 "totals": {"sources": "对话", "sinks": "记忆"},
 "sources": {"label": "存入的对话", "items": [{"label": "Codex", "values": [0, 0, 2, ...]}]},
 "hub": {"label": "记忆库", "sub": "Nowledge"},
 "sinks": {"label": "沉淀的记忆", "key": "做法", "items": [{"label": "事实", "values": [42, 26, ...]}]},
 "strip": {"label": "每月存入对话数", "unit": " 段", "ticks": ["1", "2", "..."]}}
```

- `periods` 3–12 期。`sources.items` 和 `sinks.items` 各 2–6 个，`values` 都写**每期数量**，个数等于期数。
- 来源名约 6 个字或 11 个字母以内；去处名最多 3 个字（右边要放累计数）；中枢名最多 4 个字，`sub` 可选。
- 每期数量越大，那条线上的粒子越密；当期最大的来源实底高亮，名字写进「主力」那一行（当期总量不到峰值一成时写「—」）。
- `sources.key` 可选：这个来源的名字和粒子用强调色，适合「谁在追上来」。`sinks.key` 可选：这一类的累计数用强调色。
- 来源合计和去处合计不必相等（比如一段对话能沉淀出好几条记忆），两边各自累计。
- `strip` 是底部每期总量柱，峰值那期用强调色；`ticks` 是柱下的短标签，不写就是 1、2、3…；写 `"strip": false` 去掉。`dur` 可选，默认 20 秒。
