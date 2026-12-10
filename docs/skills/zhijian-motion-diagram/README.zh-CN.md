# 智见动态图解 · Zhijian Motion Diagram

<p align="center">
  <img src="./assets/readme/hero.svg" width="100%" alt="智见动态图解：一张图的动画中途帧收敛到完整的静态终态，并经过硬检查">
</p>

<p align="center"><strong>把定稿文章里的判断做成公众号内联动态 SVG 图解，每张同时出静态 PNG，脚本生成、硬检查拦错。</strong></p>

<p align="center"><a href="./README.md">English</a> · <a href="https://github.com/zjp1997720/zhijian-skills/tree/main/skills/zhijian-motion-diagram">统一源码</a></p>

适合文章已经写好、其中几处判断（前后对比、闭环、分发、差距拉开）画成图更好懂的时候；图只在“变化本身就是论点”的地方动。

## 安装

```bash
npx skills add zjp1997720/zhijian-skills --skill zhijian-motion-diagram
```

全局安装到指定 Harness：

```bash
npx skills add zjp1997720/zhijian-skills --skill zhijian-motion-diagram --agent claude-code --global --copy --yes
```

## 效果

**重型模板（1.1.0 新增）。** 好几路同时在动，全部由真实数据驱动。模型只填数字，时间编排、粒子密度、领跑换色和强调标注都由脚本算。规格见 `skills/zhijian-motion-diagram/examples/rich.json`。

<table>
  <tr>
    <td width="50%"><img src="./assets/readme/example-pulse.png" width="100%" alt="pulse 范例：半年提交日历逐周点亮，累计数滚动，四类工作按月排名赛跑，11 月客户交付反超内容创作"></td>
    <td width="50%"><img src="./assets/readme/example-flow.png" width="100%" alt="flow 范例：粒子按月从五个 AI 工具流进记忆库，再分流成各类记忆；主力工具换了四轮，记忆一直在涨"></td>
  </tr>
  <tr>
    <td><code>pulse</code> · 日历 + 排名赛跑 · <a href="./assets/readme/example-pulse.svg">动态 SVG</a></td>
    <td><code>flow</code> · 粒子流过中枢 · <a href="./assets/readme/example-flow.svg">动态 SVG</a></td>
  </tr>
</table>

`skills/zhijian-motion-diagram/examples/free/` 里有四张原创的自由编排范例。下面是它们的静态 PNG（与动画定格帧一致），点 SVG 链接可以看动画，GitHub 会直接播放。

<table>
  <tr>
    <td width="50%"><img src="./assets/readme/example-parallel.png" width="100%" alt="并行范例：五件任务排队一件件做，对比分身同时开工，总时长只等最慢的一件"></td>
    <td width="50%"><img src="./assets/readme/example-compress.png" width="100%" alt="压缩范例：上下文窗口快满时，早先对话压成一段摘要，原文存档，腾出空间"></td>
  </tr>
  <tr>
    <td>排队做，不如分身同时做 · <a href="./assets/readme/example-parallel.svg">动态 SVG</a></td>
    <td>上下文快满，先压成摘要 · <a href="./assets/readme/example-compress.svg">动态 SVG</a></td>
  </tr>
  <tr>
    <td><img src="./assets/readme/example-loop.png" width="100%" alt="循环范例：读需求、写代码、跑测试、改问题；第一轮没通过回到循环，第二轮通过后交付"></td>
    <td><img src="./assets/readme/example-evidence.png" width="100%" alt="取证范例：一个问题分别查网页、文档、记忆，对得上的写进答案，只有一处这么说的先存疑"></td>
  </tr>
  <tr>
    <td>没通过，就回到循环里 · <a href="./assets/readme/example-loop.svg">动态 SVG</a></td>
    <td>三路取证，只留对得上的 · <a href="./assets/readme/example-evidence.svg">动态 SVG</a></td>
  </tr>
</table>

## 环境要求

- [`uv`](https://docs.astral.sh/uv/)。脚本自带依赖声明（`fonttools`、`pillow`、`playwright`、`pyyaml`），第一次 `uv run` 会从 PyPI 下载，之后离线运行。
- 霞鹜文楷 LXGW WenKai 字体（SIL OFL-1.1）。**不随包分发**，请自行从 [lxgw/LxgwWenKai releases](https://github.com/lxgw/LxgwWenKai/releases) 安装，macOS 也可以 `brew install --cask font-lxgw-wenkai`。脚本依次查找 `ZHIJIAN_FONT_DIR`、`~/Library/Fonts`、`/Library/Fonts`、`~/.local/share/fonts`、`~/.fonts`、`/usr/share/fonts`。
- 渲染检查用的 Chromium：优先 `ZHIJIAN_CHROMIUM`，其次 Playwright 缓存里最新的 Chromium，都没有时用 Playwright 自带的（`uvx playwright install chromium`）。
- 可选的品牌终检：用 `ZHIJIAN_BRAND_CONTROL` 指向品牌控制器脚本。没有时输出 `"finalize": "skipped"`，构建照常通过。

## 它做什么

- **只挑值得画的判断。** 先问写成一列文字读者会丢掉什么；只有大小、闭环、分发、分层、时间间隔这类形状才做图，一篇不超过 5 张。
- **六种规格驱动的结构。** `sequence`、`timeline`、`stack`、`route`、`cycle`、`bars`，一份简短 JSON 写清结论标题和结论句即可生成。
- **两种重型模板。** `pulse`（日历热力图 + 排名赛跑）和 `flow`（粒子流过中枢）把一串分期数字变成多路同时动的图，能力弱一些的模型也只需要写数据。
- **讲变化用自由编排。** 论点是一段变化（之前 → 转折 → 后果）时，手写 SVG 草稿，走同一套编译和检查。
- **基态完整。** 删掉全部动画，画面仍是完整的终态；动画被剥掉的平台只少了动效。
- **静态孪生图。** 每张图同时导出 PNG，`embed.py` 把 `<!-- motion:<id> -->` 换成内联 SVG 或 PNG。

## 工作原理

1. 写规格（`references/spec.md`）或自由编排草稿（`references/free-compose.md`）。
2. `scripts/build.py` 或 `scripts/free.py` 输出 `figures/<id>.svg` 和 `.png`，以及 `qa/contact.png`、`qa/preview.html`、`qa/report.json`。
3. 硬检查在 Python 和无头 Chromium 里跑：标签与动画属性白名单、手机字号不低于 12px、文字不出框不压线不重叠、定格不少于 2 秒、删动画后与终态一致、单张不超过 30KB（自由编排 40KB，重型模板 160KB）。任一失败退出码非 0。
4. 判断式标题转成霞鹜文楷字形路径，公众号里不依赖网络字体。

```bash
uv run --script <skill-dir>/scripts/build.py spec.json -o out
uv run --script <skill-dir>/scripts/free.py draft.svg -o out
<skill-dir>/scripts/embed.py article.md --figures out/figures --to wechat -o article_motion.md
```

## 示例请求

```text
用 $zhijian-motion-diagram 处理这篇定稿：挑出需要图解的判断并生成。
把“之前 vs 之后”那段做成一张动态图，再给我一张静态 PNG。
手写一张自由编排草稿，表现排队变成分身并行，改到全部检查通过。
```

## 安全与限制

- 不负责排版、注入和发布；公众号排版与注入配合 `wechat-styler`。
- 已实测公众号编辑器和草稿存储会保留内联 SVG 与白名单内的 SMIL 动画；各机型的正式阅读器没有逐一验证。部分 iOS 阅读器出现过中英混排漏掉英文，首篇发布后请专门检查含英文的图。
- 标签白名单刻意收窄；新增手法前先存一篇草稿、重新加载后回读，确认保留再放开。
- 品牌主题（`zhijian-paper`、`zhijian-ink`）是品牌系统的示范；复制一份主题 JSON 即可做成自己的。

## 许可

MIT，见 [LICENSE](../../../skills/zhijian-motion-diagram/LICENSE)。霞鹜文楷采用 SIL Open Font License 1.1 单独授权，不随本 Skill 分发。
