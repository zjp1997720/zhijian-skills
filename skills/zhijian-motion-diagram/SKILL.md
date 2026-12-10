---
name: zhijian-motion-diagram
description: 把定稿文章里的判断做成公众号内联动态 SVG 图解（前后对比、时间线、分层、分发、闭环、数据对比；有分期数据时做排名赛跑、粒子流这类多路同时动的重型图），脚本生成并硬检查，同时出静态 PNG。用户说动态图解、动态配图、SVG 动画配图时使用。静态氛围图、封面和信息图、视频不用。
---

# 智见动态图解

模型只写规格，脚本负责画图和拦错。三条原则贯穿全程：

- **一图一判断**：标题和结论句是判断，图解是证据，读者不读正文也能拿到结论。
- **动画在论证**：只有时间、顺序或变化本身就是论点时才动。动起来不增加信息，就用同一系统出静图。
- **基态完整**：删掉全部动画，画面就是完整的终态。动画失效的平台只会少了动效，内容一个不缺。

## 1. 选点

通读定稿正文，列候选表：段落位置、要证明的判断、关系类型、动图还是静图。结构选型和字段见 [references/spec.md](references/spec.md)。

- 每个候选先问：写成一列文字，读者会丢掉什么？什么都不丢就用 `wechat-styler` 的组件或原表格，丢掉的是大小、闭环、分发、分层、时间间隔这类形状才做图。
- 一张图只讲一种关系；讲两种就拆。同一处只用一种表达，和同内容的静态配图只留一个。
- 一篇不超过 5 张，和组件共用 3–6 个的总量，两张之间至少隔一段正文。
- 上图的每个数字和事实都要在正文里有出处，正文没写的不补。

完成标准：每张候选都能说出一句它要证明的判断，上图内容都能指回原文段落。

## 2. 写规格

按 `references/spec.md` 写一份 JSON，放在文章的项目目录。范例：[examples/workbuddy-skill-article.json](examples/workbuddy-skill-article.json)。

`title` 写结论，`conclusion` 写读者该带走的那句话，`key` 只给这张图要你看的那一处。

完成标准：`title` 换成正文里的话也说得通，去掉图解后标题和结论句仍然讲得清判断。

手上有一串真实的分期数据（每天、每周、每月），论点是此消彼长、谁反超谁、来源轮流换而总量一直涨时，用重型模板 `pulse` 或 `flow`：只填数据，几路动画、密度和强调都由脚本算，范例 [examples/rich.json](examples/rich.json)。它们是一篇里的压轴图，最多一两张。

论点本身是一段变化（之前 → 变化 → 后果），模板只能让元素依次出现、讲不出那一下变化时，改走自由编排：按 [references/free-compose.md](references/free-compose.md) 手写 SVG 草稿，范例在 `examples/free/`。

## 3. 生成与检查

`<skill-dir>` 是本 Skill 所在目录（含 `SKILL.md`）：

```bash
uv run --script <skill-dir>/scripts/build.py <spec.json> -o <输出目录>
```

自由编排的草稿用：

```bash
uv run --script <skill-dir>/scripts/free.py <草稿.svg> [...] -o <输出目录>
```

依赖：`uv`、霞鹜文楷 LXGW WenKai 字体（自行安装，找不到时报错会给安装方法；也可用 `ZHIJIAN_FONT_DIR` 指定目录）、Chromium（优先 `ZHIJIAN_CHROMIUM`，其次 Playwright 缓存；都没有时用 Playwright 自带的，需先 `uvx playwright install chromium`）。

两条命令都输出 `figures/<id>.svg`、`figures/<id>.png`、`qa/contact.png`、`qa/preview.html`、`qa/report.json`。退出码非 0 时：

- `spec-error`：消息会说哪里放不下，缩短文字或拆图，不要调脚本常量绕过。
- `issues` 里的硬检查项：标签白名单、手机字号不低于 12px、文字出框或压线或互相重叠、定格不足 2 秒、删动画后不完整、单张不超过 30KB（自由编排 40KB，重型模板 160KB）。
- `brand`：按品牌终检的失败项改文字。图上用了品牌 Claim 时用 `--claims` 列全；内部用图加 `--boundary internal`。品牌终检只在设置了 `ZHIJIAN_BRAND_CONTROL`，或当前工作目录就是放着品牌控制器的工作区根目录时运行；都不满足时输出 `"finalize": "skipped"`，不算失败。要品牌终检就从工作区根目录运行或设环境变量，并确认输出不是 `skipped`。

完成标准：退出码 0。

## 4. 目检

打开 `qa/contact.png`，每行是三个动画中途帧和最右一列的静态图。逐张确认：

- 不读正文，只看这张图，判断成立；
- 中途帧看得出“动的就是论点”；
- 强调色落在要看的那一处；
- 静态图和定格时一样完整。

有问题回第 2 步。把 `qa/preview.html` 或拼图发给用户，确认后再进入下一步。

完成标准：每张都看过，用户确认。

## 5. 放进文章

在 Markdown 需要配图的位置写 `<!-- motion:<id> -->`，然后：

```bash
# 公众号：内联动态 SVG，再交 wechat-styler 排版和注入
<skill-dir>/scripts/embed.py article.md --figures <输出目录>/figures --to wechat -o article_motion.md

# 知乎、CSDN、头条等：换成 PNG，再交给其他平台的分发流程
<skill-dir>/scripts/embed.py article.md --figures <输出目录>/figures --to static -o article_static.md
```

本 Skill 不排版、不注入、不发布。注入后用 `inject-to-wechat.mjs --verify-only --profile default` 确认 SVG 和动画数量不变；不带 `--profile` 会连不上已登录的后台。

完成标准：回读的 SVG 数量和动画数量与本地 HTML 一致。

## 扩展

- **皮肤**：`assets/themes/` 下加一个 JSON，token 按语义定义。墨蓝底上赭石色不能承载文字，所以 `keyFill` 和 `keyText` 要成对设计。`brand: false` 的主题跳过品牌终检，不用于智见对外内容。
- **结构**：在 `scripts/primitives.py` 加函数并登记到 `BUILDERS`，同时在 `tests/test_gates.py` 的范例里覆盖。
- **标签白名单**：`gates.py` 只放行已验证的标签和动画属性。新增前先存一篇草稿，重新加载后回读，确认微信保留再放开。

改动脚本后运行：

```bash
uv run --script <skill-dir>/tests/test_gates.py
```

每道检查都有一张坏图验证它能亮红灯，新增检查也要配一张。

## 微信实测（2026-12-09，编辑器存草稿、重新加载后回读）

- 一篇未发布的测试稿里 8 张 SVG、91 个动画节点全部保留：`stroke-dashoffset` 描线、`animateMotion`（含 `path`）、`path` 的 `d` 形变、`additive="sum"`、负 `begin` 错峰，以及 3 张自由编排图。
- 这只证明编辑器和草稿存储不剥离；正式阅读器和手机预览还没看。手机上确认之前，`gates.py` 白名单不放开。

## 微信实测（2026-11-02，草稿重新加载后回读）

- 保留：内联 SVG、SMIL 循环动画（44/44，含 `keyTimes`、`keySplines`、`repeatCount`）、`text-anchor`、`font-family`、`width:100%`、`opacity="0"`。
- SVG 里的 `<image>`：微信素材地址（`mmbiz.qpic.cn`）保留；外部地址整个节点被删；data URI 节点还在但地址被清空。需要底纹时先传素材库，默认用纯色底。

手机预览（一台手机，机型未记录）：一篇 5 张图都循环播放，字号和图宽没有问题。预览不能代替正式阅读器：iOS 正式阅读器有过中英混排漏掉英文的记录（`wechat-styler` 的 `svg-animation-design.md` 踩坑 14），首篇发布后要专门看含英文的图，漏字就把英文段转成路径。安卓的表现还没测。
