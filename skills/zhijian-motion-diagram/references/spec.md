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

`route` 的内容始终可见，是最稳妥的动法。读者在哪个时刻看到都完整，优先考虑。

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
