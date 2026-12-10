/**
 * cover-showpiece.mjs
 * 重型开场动画：粒子聚字（particle-forge）、重锤定论（impact）、信号网络（signal-net）。
 *
 * 和 generate-cover-animation.mjs 里的 6 个稳重模板共用排版函数（由调用方注入，避免循环依赖），
 * 输入同样只有标题、副标题、标签，弱模型不用写任何坐标。
 *
 * 微信安全合同（比旧模板更保守，沿用 zhijian-motion-diagram 草稿回读过的集合）：
 * - 只动画 opacity 和 transform；不用 id、class、style、defs、渐变、clipPath、mask。
 * - 标题、副标题、标签是基态可见的 <text>；揭示靠基态透明的纸色遮罩。
 * - 开场只播一次（fill="freeze"），之后只剩无限循环的环境动效；读者读标题时标题不会消失。
 * - 删除全部动画后就是终态画面。
 */

const EASE_OUT = '0.22 1 0.36 1';
const EASE_IN_OUT = '0.45 0 0.55 1';
const EASE_IN = '0.55 0 1 0.45';

const r1 = v => Number(Number(v).toFixed(1));
const r2 = v => Number(Number(v).toFixed(2));

function rng(seedText) {
  let h = 2166136261;
  for (const ch of String(seedText)) h = Math.imul(h ^ ch.codePointAt(0), 16777619);
  let a = h >>> 0;
  return () => {
    a = (a + 0x6D2B79F5) >>> 0;
    let t = a;
    t = Math.imul(t ^ (t >>> 15), t | 1);
    t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

function splines(count, ease) {
  return Array.from({ length: count }, () => ease).join(';');
}

// 一次性动画：begin=t0，dur=t1-t0，冻结在终值。kt 省略时均分。
function once(attr, values, t0, t1, { kt, ease = EASE_OUT } = {}) {
  const times = kt || values.map((_, i) => r2(i / (values.length - 1)));
  const curve = ease ? ` calcMode="spline" keySplines="${splines(values.length - 1, ease)}"` : '';
  return `<animate attributeName="${attr}" values="${values.join(';')}" keyTimes="${times.join(';')}" dur="${r2(t1 - t0)}s" begin="${r2(t0)}s" fill="freeze"${curve}/>`;
}

function onceT(type, values, t0, t1, { kt, ease = EASE_OUT } = {}) {
  const times = kt || values.map((_, i) => r2(i / (values.length - 1)));
  const curve = ease ? ` calcMode="spline" keySplines="${splines(values.length - 1, ease)}"` : '';
  return `<animateTransform attributeName="transform" type="${type}" values="${values.join(';')}" keyTimes="${times.join(';')}" dur="${r2(t1 - t0)}s" begin="${r2(t0)}s" fill="freeze"${curve}/>`;
}

// 无限循环：从 begin 开始，每 dur 秒一轮。
function loop(attr, values, begin, dur, { kt, ease } = {}) {
  const times = kt || values.map((_, i) => r2(i / (values.length - 1)));
  const curve = ease ? ` calcMode="spline" keySplines="${splines(values.length - 1, ease)}"` : '';
  return `<animate attributeName="${attr}" values="${values.join(';')}" keyTimes="${times.join(';')}" dur="${r2(dur)}s" begin="${r2(begin)}s" repeatCount="indefinite"${curve}/>`;
}

function loopT(type, values, begin, dur, { kt, ease } = {}) {
  const times = kt || values.map((_, i) => r2(i / (values.length - 1)));
  const curve = ease ? ` calcMode="spline" keySplines="${splines(values.length - 1, ease)}"` : '';
  return `<animateTransform attributeName="transform" type="${type}" values="${values.join(';')}" keyTimes="${times.join(';')}" dur="${r2(dur)}s" begin="${r2(begin)}s" repeatCount="indefinite"${curve}/>`;
}

const esc = v => String(v).replaceAll('&', '&amp;').replaceAll('"', '&quot;').replaceAll('<', '&lt;').replaceAll('>', '&gt;');

// 椭圆用 path 画（微信回读过的标签集合里没有 ellipse）。
const ring = (rx, ry, attrs, anims) => `<path d="M${r1(-rx)} 0A${r1(rx)} ${r1(ry)} 0 1 0 ${r1(rx)} 0A${r1(rx)} ${r1(ry)} 0 1 0 ${r1(-rx)} 0Z" fill="none" ${attrs}>${anims}</path>`;

const isCjk = ch => /[⺀-鿿豈-﫿　-〿＀-￯“”‘’—…]/.test(ch);

// ─── 共用排版：品牌标签 → 标题 → 短线 → 副标题 → 标签 → 下滑提示 ─────────
function stack(C, opts, L, cfg = {}) {
  const W = L.W, cx = W / 2;
  const top = cfg.top ?? 34;
  let cursor = top;
  const out = { W, cx };

  // 不画品牌标签：zhijian 主题左上角已有角标，重复会显得啰嗦（同 typewriter）。
  if (cfg.label && C.topLabel) {
    out.label = { baseline: cursor + 11, text: C.topLabel };
    cursor += 11 + (cfg.labelGap ?? 26);
  }

  const title = L.layoutTitle(opts.title, { fontSize: cfg.titleSize ?? 30, minFontSize: 24, maxWidth: L.CONTENT_W });
  const titleLH = title.fontSize * 1.32;
  const titleBox = L.textBlockMetrics(title, cursor, titleLH);
  out.title = { layout: title, lh: titleLH, baseline: titleBox.baseline, top: cursor, bottom: titleBox.bottom };
  // 每行每个字的格子：中文 1em，等宽字体回退时也准；拉丁字母按估宽。
  out.cells = [];
  out.lineBoxes = [];
  title.lines.forEach((line, li) => {
    const base = titleBox.baseline + li * titleLH;
    const w = title.measure(line, title.fontSize);
    let x = cx - w / 2;
    out.lineBoxes.push({ x: x - 6, y: base - title.fontSize * 0.98, w: w + 12, h: title.fontSize * 1.26 });
    for (const ch of [...line]) {
      const cw = title.measure(ch, title.fontSize);
      out.cells.push({ ch, x, y: base - title.fontSize * 0.88, w: cw, h: title.fontSize, cjk: isCjk(ch) });
      x += cw;
    }
  });
  out.titleCy = (out.title.top + out.title.bottom) / 2;
  out.titleW = Math.max(...out.lineBoxes.map(box => box.w), 40);
  cursor = titleBox.bottom;

  out.barY = cursor + 14;
  cursor = out.barY + 3;

  const subtitle = L.layoutLines(opts.subtitle, { fontSize: 15, minFontSize: 14, maxWidth: L.CONTENT_W, prefer: 'shrink' });
  const subLH = subtitle.fontSize * 1.5;
  const subBox = L.textBlockMetrics(subtitle, cursor + 16, subLH);
  out.subtitle = { layout: subtitle, lh: subLH, baseline: subBox.baseline, top: cursor + 16, bottom: subBox.bottom };
  out.subLines = subtitle.lines.map((line, li) => {
    const w = L.measure(line, subtitle.fontSize);
    const base = subBox.baseline + li * subLH;
    return { x: cx - w / 2 - 4, y: base - subtitle.fontSize * 0.98, w: w + 8, h: subtitle.fontSize * 1.3 };
  });
  if (subtitle.lines.length) cursor = subBox.bottom;

  const tagList = (opts.tags ? String(opts.tags).split(',') : []).map(t => t.trim()).filter(Boolean).slice(0, 3);
  out.tags = [];
  if (tagList.length) {
    const tagH = 26, gap = 10, font = 12;
    const widths = tagList.map(tag => Math.max(64, L.measure(tag, font) + 24));
    const total = widths.reduce((s, w) => s + w, 0) + gap * (tagList.length - 1);
    let x = cx - total / 2;
    const y = cursor + 20;
    tagList.forEach((text, i) => { out.tags.push({ text, x, y, w: widths[i], h: tagH, font }); x += widths[i] + gap; });
    cursor = y + tagH;
  }

  out.hintBase = cursor + (cfg.hintGap ?? 38);
  out.arrowBase = out.hintBase + 20;
  out.H = out.arrowBase + 14;
  return out;
}

function labelSvg(C, S, L, extra = '') {
  if (!S.label) return '';
  return `<text x="${S.cx}" y="${r1(S.label.baseline)}" text-anchor="middle" font-size="12" font-weight="600" fill="${C.accent}" letter-spacing="4" font-family="${C.uiFont}"><tspan leaf="">${S.label.text}</tspan>${extra}</text>`;
}

function titleSvg(C, S, L, fill = C.text) {
  return L.titleText(S.title.layout, { x: S.cx, y: S.title.baseline, lineHeight: S.title.lh, weight: C.headingWeight, fill, font: C.headingFont });
}

function subtitleSvg(C, S, L) {
  return L.coverText(S.subtitle.layout, { x: S.cx, y: S.subtitle.baseline, lineHeight: S.subtitle.lh, fill: C.tertiary, font: C.serifFont });
}

function tagChip(C, tag, color, filled = false) {
  const fill = filled ? color : 'none';
  const ink = filled ? C.bg : color;
  return `<rect x="${r1(tag.x)}" y="${r1(tag.y)}" width="${r1(tag.w)}" height="${tag.h}" rx="13" fill="${fill}" stroke="${color}" stroke-width="1.2"/><text x="${r1(tag.x + tag.w / 2)}" y="${r1(tag.y + 17.5)}" text-anchor="middle" font-size="${tag.font}"${filled ? ' font-weight="600"' : ''} fill="${ink}" font-family="${C.uiFont}"><tspan leaf="">${esc(tag.text)}</tspan></text>`;
}

function hintSvg(C, S, L, text, t0) {
  return `<g opacity="1">${once('opacity', [0, 0, 1], 0, t0 + 0.5, { kt: [0, r2(t0 / (t0 + 0.5)), 1], ease: null })}<text x="${S.cx}" y="${r1(S.hintBase)}" text-anchor="middle" font-size="12" fill="${C.hint}" font-family="${C.uiFont}" letter-spacing="2"><tspan leaf="">${text}</tspan></text></g>${L.scrollArrow(S.cx, S.arrowBase, 14, C.hint, `${r2(t0 + 0.4)}s`)}`;
}

// 纸色遮罩：基态透明；开场时盖住文字，到 t 时淡出。
function paperCover(C, boxes, t, fade = 0.45) {
  const end = t + fade;
  return boxes.map(box => `<rect x="${r1(box.x)}" y="${r1(box.y)}" width="${r1(box.w)}" height="${r1(box.h)}" fill="${C.bg}" opacity="0">${once('opacity', [1, 1, 0], 0, end, { kt: [0, r2(t / end), 1], ease: null })}</rect>`).join('');
}

// 纸色遮罩从左往右收：右端固定，向右缩到 0。
function paperWipe(C, box, t0, t1) {
  return `<g transform="translate(${r1(box.x + box.w)},${r1(box.y)})"><rect x="${r1(-box.w)}" y="0" width="${r1(box.w)}" height="${r1(box.h)}" fill="${C.bg}" opacity="0">${once('opacity', [1, 1, 0], 0, t1, { kt: [0, r2((t1 - 0.01) / t1), 1], ease: null })}${onceT('scale', ['1 1', '1 1', '0 1'], 0, t1, { kt: [0, r2(t0 / t1), 1], ease: EASE_IN_OUT })}</rect></g>`;
}

// 短线从中间向两侧长出。
function growBar(C, S, t0, t1, color = C.accent, width = 56, h = 3) {
  return `<g transform="translate(${S.cx},${r1(S.barY)})"><rect x="${-width / 2}" y="0" width="${width}" height="${h}" rx="${h / 2}" fill="${color}">${onceT('scale', ['0 1', '0 1', '1 1'], 0, t1, { kt: [0, r2(t0 / t1), 1], ease: EASE_OUT })}</rect></g>`;
}

// 标签弹出：外层定位到标签中心，内层缩放。
function popTag(inner, tag, t0, { from = 0.4, overshoot = 1.08, rotate = 0 } = {}) {
  const cx = tag.x + tag.w / 2, cy = tag.y + tag.h / 2;
  const end = t0 + 0.45;
  const k = r2(t0 / end), k2 = r2((t0 + 0.28) / end);
  return `<g transform="translate(${r1(cx)},${r1(cy)})${rotate ? ` rotate(${rotate})` : ''}"><g>${onceT('scale', [from, from, overshoot, 1], 0, end, { kt: [0, k, k2, 1], ease: EASE_OUT })}${once('opacity', [0, 0, 1, 1], 0, end, { kt: [0, k, k2, 1], ease: null })}<g transform="translate(${r1(-cx)},${r1(-cy)})">${inner}</g></g></g>`;
}

function tagsSvg(C, S, t0, step = 0.14, opts = {}) {
  const colors = [C.accent, C.secondary, C.tertiary];
  return S.tags.map((tag, i) => popTag(tagChip(C, tag, colors[i % 3], opts.fillFirst && i === 0), tag, t0 + i * step, { ...opts, rotate: opts.fillFirst && i === 0 ? opts.rotate || 0 : 0 })).join('');
}

// ─── 模板 A：粒子聚字 particle-forge ────────────────────────────
// 一百多颗粒子从画面外旋进来，落到标题每个字的格子里，标题被“点燃”成赭石色再冷却成墨色；
// 落定后冲击环扩散、火花迸开，副标题被擦出、标签弹出；之后尘粒一直在标题周围浮动。
export function templateParticleForge(C, opts, L) {
  const S = stack(C, opts, L, { top: 46, hintGap: 40 });
  const rand = rng(`forge:${opts.title}`);
  const REVEAL = 2.35;
  const { cx } = S, cy = S.titleCy;
  let back = '', mid = '', front = '';

  // 落点：每个中文字格一个抖动点阵（总数不超过 200 颗，按字数分），拉丁字母和标点 1–2 个点。
  const glyphCells = S.cells.filter(c => c.cjk && !/[，。、：；！？“”‘’]/.test(c.ch));
  // 总粒子数封顶 200（长标题按字形体积再降）：字少用 4×4，字多降到 3×3、2×2，体积不随标题变长而涨。
  // 标题字形路径要画两份（墨色 + 点燃的赭石），标题越长越大；超出部分从粒子预算里扣，单张守住 140KB。
  const titleBytes = titleSvg(C, S, L).length;
  const cap = Math.max(24, Math.min(200, 200 - Math.max(0, titleBytes * 2 - 26000) / 400));
  const grid = Math.max(2, Math.min(4, Math.floor(Math.sqrt(cap / Math.max(1, glyphCells.length)))));
  const groups = [];
  for (const cell of S.cells) {
    const pts = [];
    if (glyphCells.includes(cell)) {
      for (let gy = 0; gy < grid; gy++) for (let gx = 0; gx < grid; gx++) {
        pts.push({ x: cell.x + cell.w * (0.12 + 0.76 * (gx + 0.5 + (rand() - 0.5) * 0.5) / grid), y: cell.y + cell.h * (0.08 + 0.84 * (gy + 0.5 + (rand() - 0.5) * 0.5) / grid) });
      }
    } else if (/\S/.test(cell.ch)) {
      const n = /[，。、,.]/.test(cell.ch) ? 1 : 2;
      for (let i = 0; i < n; i++) pts.push({ x: cell.x + cell.w * (0.3 + rand() * 0.4), y: cell.y + cell.h * (n === 1 ? 0.8 : 0.25 + 0.5 * i + rand() * 0.15) });
    }
    if (pts.length) groups.push(pts);
  }
  const palette = [C.accent, C.accent, C.accent, C.secondary, C.secondary, C.text];
  const LAND = REVEAL - 0.5;   // 粒子先落成点阵，停半秒让读者看出“字形”，再点燃
  const END = REVEAL + 0.75;

  groups.forEach(pts => {
    // 同一个字的粒子共用一个淡出（省体积），各自旋入、点燃时向外迸散。
    let inner = '';
    pts.forEach(p => {
      const a0 = rand() * Math.PI * 2;
      const R0 = 230 + rand() * 120;
      const spin = 1.6 + rand() * 0.8;
      const pts3 = [[R0, a0], [R0 * 0.5, a0 + spin * 0.55], [R0 * 0.18, a0 + spin * 0.85]].map(([R, a]) => `${r1(cx + Math.cos(a) * R - p.x)} ${r1(cy + Math.sin(a) * R * 0.75 - p.y)}`);
      const b = 0.05 + rand() * 0.45;
      const land = LAND - rand() * 0.25;
      const ba = Math.atan2(p.y - cy, p.x - cx);
      const burst = `${r1(Math.cos(ba) * (14 + rand() * 22))} ${r1(Math.sin(ba) * (10 + rand() * 14) - 6)}`;
      const k = t => r2((t - b) / (END - b));
      const travel = onceT('translate', [...pts3, '0 0', '0 0', burst], b, END, { kt: [0, k(b + (land - b) * 0.42), k(b + (land - b) * 0.74), k(land), k(REVEAL), 1], ease: EASE_IN_OUT });
      inner += `<circle cx="${r1(p.x)}" cy="${r1(p.y)}" r="${r2(1.1 + rand() * 0.9)}" fill="${palette[Math.floor(rand() * palette.length)]}">${travel}</circle>`;
    });
    mid += `<g opacity="0">${once('opacity', [0, 1, 1, 0], 0, END, { kt: [0, r2(0.35 / END), r2(REVEAL / END), 1], ease: null })}${inner}</g>`;
  });

  // 冲击环：两圈椭圆，从标题中心放大淡出。
  [[C.accent, 0, 1.6]].forEach(([color, delay, sw]) => {
    const t0 = REVEAL + delay, t1 = t0 + 0.9;
    back += `<g transform="translate(${cx},${r1(cy)})">${ring(r1(S.titleW / 2 + 26), r1((S.title.bottom - S.title.top) / 2 + 30), `stroke="${color}" stroke-width="${sw}" opacity="0"`, `${onceT('scale', ['0.3', '0.3', '1.12'], 0, t1, { kt: [0, r2(t0 / t1), 1], ease: EASE_OUT })}${once('opacity', [0, 0, 0.7, 0], 0, t1, { kt: [0, r2(t0 / t1), r2((t0 + 0.08) / t1), 1], ease: null })}`)}</g>`;
  });

  // 火花：从标题四周迸开。
  for (let i = 0; i < 26; i++) {
    const a = (i / 26) * Math.PI * 2 + rand() * 0.2;
    const sx = cx + Math.cos(a) * S.titleW * 0.35, sy = cy + Math.sin(a) * 16;
    const d = 40 + rand() * 70;
    const t0 = REVEAL + rand() * 0.12, t1 = t0 + 0.7 + rand() * 0.3;
    back += `<circle cx="${r1(sx)}" cy="${r1(sy)}" r="${r2(1 + rand() * 1.2)}" fill="${i % 3 ? C.accent : C.secondary}" opacity="0">${onceT('translate', ['0 0', '0 0', `${r1(Math.cos(a) * d)} ${r1(Math.sin(a) * d * 0.7)}`], 0, t1, { kt: [0, r2(t0 / t1), 1], ease: EASE_OUT })}${once('opacity', [0, 0, 0.9, 0], 0, t1, { kt: [0, r2(t0 / t1), r2((t0 + 0.05) / t1), 1], ease: null })}</circle>`;
  }

  // 环境尘粒：开场结束后在标题周围一直浮动、明灭。
  for (let i = 0; i < 22; i++) {
    const x = 20 + rand() * (S.W - 40);
    const band = rand() < 0.7;
    const y = band ? S.title.top - 18 + rand() * (S.title.bottom - S.title.top + 36) : 14 + rand() * (S.H - 28);
    const dur = 5 + rand() * 4;
    const begin = REVEAL + 0.6 + rand() * 2.5;
    back += `<circle cx="${r1(x)}" cy="${r1(y)}" r="${r2(0.9 + rand() * 1.1)}" fill="${rand() < 0.65 ? C.accent : C.secondary}" opacity="0">${loopT('translate', ['0 0', `${r1((rand() - 0.5) * 18)} ${r1(-10 - rand() * 16)}`], begin, dur)}${loop('opacity', [0, 0.55, 0], begin, dur)}</circle>`;
  }

  // 标题：墨色基态 + 纸色遮罩；揭开时叠一层赭石“炽热”标题，0.8 秒冷却。
  const title = titleSvg(C, S, L);
  const cover = paperCover(C, S.lineBoxes, REVEAL, 0.3);
  // 超长标题（字形路径过大）不叠赭石副本，只靠遮罩淡出揭开。
  const glow = titleBytes > 22000 ? '' : `<g opacity="0">${once('opacity', [0, 0, 1, 0], 0, REVEAL + 1.1, { kt: [0, r2((REVEAL - 0.05) / (REVEAL + 1.1)), r2((REVEAL + 0.12) / (REVEAL + 1.1)), 1], ease: null })}${titleSvg(C, S, L, C.accent)}</g>`;
  // 扫光：一道赭石竖线在揭开瞬间横扫标题。
  const sweepX0 = S.cx - S.titleW / 2 - 10, sweepX1 = S.cx + S.titleW / 2 + 10;
  const sweep = `<rect x="${r1(sweepX0)}" y="${r1(S.title.top - 8)}" width="2" height="${r1(S.title.bottom - S.title.top + 16)}" fill="${C.accent}" opacity="0">${onceT('translate', ['0 0', '0 0', `${r1(sweepX1 - sweepX0)} 0`], 0, REVEAL + 0.5, { kt: [0, r2((REVEAL - 0.1) / (REVEAL + 0.5)), 1], ease: EASE_IN_OUT })}${once('opacity', [0, 0, 0.9, 0], 0, REVEAL + 0.5, { kt: [0, r2((REVEAL - 0.1) / (REVEAL + 0.5)), r2(REVEAL / (REVEAL + 0.5)), 1], ease: null })}</rect>`;

  front += labelSvg(C, S, L);
  const subtitle = subtitleSvg(C, S, L) + S.subLines.map((box, i) => paperWipe(C, box, REVEAL + 0.45 + i * 0.2, REVEAL + 1.05 + i * 0.2)).join('');
  front += growBar(C, S, REVEAL + 0.3, REVEAL + 0.75);
  front += tagsSvg(C, S, REVEAL + 1.15);
  front += hintSvg(C, S, L, '向下滑动开始阅读', REVEAL + 1.6);

  return `${L.coverSvgOpen(S.W, S.H, C.bg, ' data-template="particle-forge"')}${back}${title}${cover}${glow}${sweep}${mid}${subtitle}${front}</svg>`;
}

// ─── 模板 B：重锤定论 impact ────────────────────────────────────
// 标题从 2.6 倍砸下来，画面震动，冲击环和放射线炸开，碎屑飞散，第一个标签像印章一样盖上；
// 之后每隔几秒从标题后方荡开一圈余波。
export function templateImpact(C, opts, L) {
  const S = stack(C, opts, L, { top: 46, titleSize: 32, hintGap: 40 });
  const rand = rng(`impact:${opts.title}`);
  const HIT = 0.75;
  const { cx } = S, cy = S.titleCy;
  let back = '', fx = '';

  // 闪白：整幅赭石薄层一闪。
  back += `<rect x="0" y="0" width="${S.W}" height="${r1(S.H)}" fill="${C.accent}" opacity="0">${once('opacity', [0, 0, 0.16, 0], 0, HIT + 0.45, { kt: [0, r2(HIT / (HIT + 0.45)), r2((HIT + 0.04) / (HIT + 0.45)), 1], ease: null })}</rect>`;

  // 冲击环 ×3。
  [0, 0.12, 0.26].forEach((delay, i) => {
    const t0 = HIT + delay, t1 = t0 + 1.1;
    const color = i === 1 ? C.secondary : C.accent;
    back += `<g transform="translate(${cx},${r1(cy)})">${ring(r1(S.titleW / 2 + 20), r1((S.title.bottom - S.title.top) / 2 + 22), `stroke="${color}" stroke-width="${2.2 - i * 0.5}" opacity="0"`, `${onceT('scale', ['0.5', '0.5', `${1.5 + i * 0.25}`], 0, t1, { kt: [0, r2(t0 / t1), 1], ease: EASE_OUT })}${once('opacity', [0, 0, 0.8, 0], 0, t1, { kt: [0, r2(t0 / t1), r2((t0 + 0.05) / t1), 1], ease: null })}`)}</g>`;
  });

  // 放射线：从标题外沿向外射出。
  const rayCount = 28;
  for (let i = 0; i < rayCount; i++) {
    const a = (i / rayCount) * 360 + rand() * 6;
    const rad = a * Math.PI / 180;
    const ex = (S.titleW / 2 + 8) * Math.abs(Math.cos(rad)), ey = ((S.title.bottom - S.title.top) / 2 + 10) * Math.abs(Math.sin(rad));
    const r0 = Math.min(Math.hypot(ex, ey), 200);
    const len = 26 + rand() * 40;
    const t0 = HIT + rand() * 0.06, t1 = t0 + 0.55 + rand() * 0.2;
    back += `<g transform="translate(${cx},${r1(cy)}) rotate(${r1(a)})"><rect x="${r1(r0)}" y="-0.8" width="${r1(len)}" height="1.6" rx="0.8" fill="${i % 4 === 0 ? C.secondary : C.accent}" opacity="0">${onceT('translate', ['0 0', '0 0', `${r1(30 + rand() * 30)} 0`], 0, t1, { kt: [0, r2(t0 / t1), 1], ease: EASE_OUT })}${once('opacity', [0, 0, 0.9, 0], 0, t1, { kt: [0, r2(t0 / t1), r2((t0 + 0.04) / t1), 1], ease: null })}</rect></g>`;
  }

  // 碎屑：小方块旋转飞散、下坠。
  for (let i = 0; i < 30; i++) {
    const a = rand() * Math.PI * 2;
    const sx = cx + Math.cos(a) * S.titleW * 0.3, sy = cy + Math.sin(a) * 12;
    const d = 60 + rand() * 110;
    const dx = Math.cos(a) * d, dy = Math.sin(a) * d * 0.6 + 30 + rand() * 30;
    const s = 2 + rand() * 3.5;
    const t0 = HIT + rand() * 0.08, t1 = t0 + 0.9 + rand() * 0.5;
    fx += `<g transform="translate(${r1(sx)},${r1(sy)})"><g opacity="0">${onceT('translate', ['0 0', '0 0', `${r1(dx * 0.7)} ${r1(dy * 0.3 - 18)}`, `${r1(dx)} ${r1(dy)}`], 0, t1, { kt: [0, r2(t0 / t1), r2((t0 + (t1 - t0) * 0.45) / t1), 1], ease: EASE_OUT })}${once('opacity', [0, 0, 1, 0], 0, t1, { kt: [0, r2(t0 / t1), r2((t0 + 0.03) / t1), 1], ease: null })}<rect x="${r1(-s / 2)}" y="${r1(-s / 2)}" width="${r1(s)}" height="${r1(s)}" fill="${i % 3 === 0 ? C.text : C.accent}">${onceT('rotate', ['0', '0', `${Math.round((rand() - 0.5) * 720)}`], 0, t1, { kt: [0, r2(t0 / t1), 1], ease: EASE_OUT })}</rect></g></g>`;
  }

  // 余波：开场之后每 3.6 秒从标题后方荡开一圈。
  const echo = `<g transform="translate(${cx},${r1(cy)})">${ring(r1(S.titleW / 2 + 18), r1((S.title.bottom - S.title.top) / 2 + 20), `stroke="${C.accent}" stroke-width="1" opacity="0"`, `${loopT('scale', ['0.9', '1.45'], HIT + 2.2, 3.6, { kt: [0, 1], ease: EASE_OUT })}${loop('opacity', [0, 0.45, 0, 0], HIT + 2.2, 3.6, { kt: [0, 0.05, 0.55, 1] })}`)}</g>`;

  // 标题：外层定位，内层从 2.6 倍砸下，带回弹；整幅内容在撞击时震动。
  const tY = cy;
  const titleLocal = L.titleText(S.title.layout, { x: 0, y: S.title.baseline - tY, lineHeight: S.title.lh, weight: C.headingWeight, fill: C.text, font: C.headingFont });
  const k = t => r2(t / (HIT + 0.42));
  const slam = `<g transform="translate(${cx},${r1(tY)})"><g>${onceT('scale', ['2.6', '2.6', '0.92', '1.03', '1'], 0, HIT + 0.42, { kt: [0, k(0.35), k(HIT), k(HIT + 0.16), 1], ease: EASE_IN })}${once('opacity', [0, 0, 1, 1], 0, HIT + 0.42, { kt: [0, k(0.35), k(0.55), 1], ease: null })}${titleLocal}</g></g>`;

  const shakeEnd = HIT + 0.42;
  const ks = t => r2(t / shakeEnd);
  const shake = onceT('translate', ['0 0', '0 0', '-7 4', '6 -3', '-4 2', '2 -1', '0 0'], 0, shakeEnd, { kt: [0, ks(HIT), ks(HIT + 0.05), ks(HIT + 0.12), ks(HIT + 0.2), ks(HIT + 0.3), 1], ease: null });

  let front = labelSvg(C, S, L);
  front += growBar(C, S, HIT + 0.25, HIT + 0.55, C.accent, 72, 4);
  const subT = HIT + 0.55, subEnd = subT + 0.5;
  front += `<g>${onceT('translate', ['0 14', '0 14', '0 0'], 0, subEnd, { kt: [0, r2(subT / subEnd), 1], ease: EASE_OUT })}<g>${once('opacity', [0, 0, 1], 0, subEnd, { kt: [0, r2(subT / subEnd), 1], ease: null })}${subtitleSvg(C, S, L)}</g></g>`;
  front += tagsSvg(C, S, HIT + 0.95, 0.16, { fillFirst: true, from: 1.9, overshoot: 0.92, rotate: -4 });
  front += hintSvg(C, S, L, '向下滑动查看判断', HIT + 1.6);

  return `${L.coverSvgOpen(S.W, S.H, C.bg, ' data-template="impact"')}${back}${echo}<g>${shake}${slam}${front}</g>${fx}</svg>`;
}

// ─── 模板 C：信号网络 signal-net ────────────────────────────────
// 节点在标题四周亮起、连线长出，信号脉冲沿线流向中心；标题被点亮后，信号一直在网络里流动。
export function templateSignalNet(C, opts, L) {
  const S = stack(C, opts, L, { top: 60, hintGap: 52 });
  const rand = rng(`net:${opts.title}`);
  const LIGHT = 2.1;
  const { cx } = S, cy = S.titleCy;
  const W = S.W, H = S.H;

  // 文字禁区：节点不落在文字上。
  const pad = 8;
  const keepOut = [...S.lineBoxes, ...S.subLines, ...S.tags.map(t => ({ x: t.x, y: t.y, w: t.w, h: t.h }))]
    .map(b => ({ x: b.x - pad, y: b.y - pad, w: b.w + pad * 2, h: b.h + pad * 2 }));
  keepOut.push({ x: cx - 40, y: S.barY - 8, w: 80, h: 19 });
  if (S.label) keepOut.push({ x: cx - 60, y: S.label.baseline - 16, w: 120, h: 24 });
  keepOut.push({ x: cx - 80, y: S.hintBase - 16, w: 160, h: 50 });
  const free = (x, y) => !keepOut.some(b => x > b.x && x < b.x + b.w && y > b.y && y < b.y + b.h);

  const nodes = [];
  for (let tries = 0; nodes.length < 26 && tries < 2000; tries++) {
    const x = 14 + rand() * (W - 28), y = 12 + rand() * (H - 24);
    if (!free(x, y) || nodes.some(n => Math.hypot(n.x - x, n.y - y) < 40)) continue;
    nodes.push({ x, y, d: Math.hypot((x - cx) / 1.4, y - cy) });
  }
  nodes.sort((a, b) => b.d - a.d);

  // 连线：每个节点连最近的 2 个邻居 + 外圈节点连向标题框边缘（“入口”）。
  const edges = [];
  const seen = new Set();
  nodes.forEach((n, i) => {
    nodes.map((m, j) => ({ j, d: Math.hypot(m.x - n.x, m.y - n.y) })).filter(e => e.j !== i).sort((a, b) => a.d - b.d).slice(0, 2).forEach(({ j, d }) => {
      const key = i < j ? `${i}-${j}` : `${j}-${i}`;
      if (seen.has(key) || d > 120) return;
      seen.add(key);
      // 方向朝中心：脉冲从离中心远的一端流向近的一端。
      const [a, b] = nodes[i].d > nodes[j].d ? [nodes[i], nodes[j]] : [nodes[j], nodes[i]];
      edges.push({ a, b, hub: false });
    });
  });
  // 入口线：离标题最近的 8 个节点连到标题框上的最近点。
  const tb = { x: cx - S.titleW / 2 - 6, y: S.title.top - 6, w: S.titleW + 12, h: S.title.bottom - S.title.top + 12 };
  nodes.slice().sort((a, b) => a.d - b.d).slice(0, 8).forEach(n => {
    const px = Math.min(Math.max(n.x, tb.x), tb.x + tb.w), py = Math.min(Math.max(n.y, tb.y), tb.y + tb.h);
    const len = Math.hypot(px - n.x, py - n.y);
    if (len < 10 || len > 130) return;
    // 线若穿过副标题或标签就不要。
    let crosses = false;
    for (let s = 0.1; s < 0.95; s += 0.1) if (!free(n.x + (px - n.x) * s, n.y + (py - n.y) * s) && !(n.x + (px - n.x) * s > tb.x && n.x + (px - n.x) * s < tb.x + tb.w && n.y + (py - n.y) * s > tb.y - pad && n.y + (py - n.y) * s < tb.y + tb.h + pad)) crosses = true;
    if (!crosses) edges.push({ a: n, b: { x: px, y: py, d: 0 }, hub: true });
  });
  // 普通边若穿过文字禁区就去掉。
  const clean = edges.filter(e => e.hub || Array.from({ length: 11 }, (_, i) => 0.04 + i * 0.092).every(s => free(e.a.x + (e.b.x - e.a.x) * s, e.a.y + (e.b.y - e.a.y) * s)));

  let lines = '', pulses = '', dots = '';
  clean.forEach((e, i) => {
    const dx = e.b.x - e.a.x, dy = e.b.y - e.a.y;
    const len = Math.hypot(dx, dy), ang = Math.atan2(dy, dx) * 180 / Math.PI;
    const t0 = 0.35 + (1 - Math.min(e.a.d / 220, 1)) * 0.2 + rand() * 0.5, t1 = t0 + 0.55;
    const color = e.hub ? C.accent : C.secondary;
    lines += `<g transform="translate(${r1(e.a.x)},${r1(e.a.y)}) rotate(${r1(ang)})"><rect x="0" y="-0.5" width="${r1(len)}" height="1" fill="${color}" opacity="${e.hub ? 0.55 : 0.28}">${onceT('scale', ['0 1', '0 1', '1 1'], 0, t1, { kt: [0, r2(t0 / t1), 1], ease: EASE_OUT })}</rect>`;
    // 开场脉冲：连线长好后，一颗亮点沿线冲向中心。
    const p0 = t1 - 0.1, p1 = Math.min(p0 + 0.6, LIGHT);
    lines += `<circle cx="0" cy="0" r="2" fill="${C.accent}" opacity="0">${onceT('translate', ['0 0', '0 0', `${r1(len)} 0`], 0, p1, { kt: [0, r2(p0 / p1), 1], ease: EASE_IN })}${once('opacity', [0, 0, 1, 0], 0, p1, { kt: [0, r2(p0 / p1), r2((p0 + 0.05) / p1), 1], ease: null })}</circle>`;
    // 循环脉冲：开场后一直流。
    const dur = 1.6 + len / 70 + rand() * 1.2;
    const begin = LIGHT + 0.4 + rand() * 2.4;
    const hot = e.hub || rand() < 0.5;
    if (hot) pulses += `<g transform="translate(${r1(e.a.x)},${r1(e.a.y)}) rotate(${r1(ang)})"><circle cx="0" cy="0" r="${e.hub ? 2.2 : 1.6}" fill="${e.hub ? C.accent : C.secondary}" opacity="0">${loopT('translate', ['0 0', `${r1(len)} 0`, `${r1(len)} 0`], begin, dur, { kt: [0, 0.6, 1], ease: null })}${loop('opacity', [0, 1, 1, 0, 0], begin, dur, { kt: [0, 0.08, 0.52, 0.6, 1] })}</circle></g>`;
    lines += '</g>';
  });

  nodes.forEach(n => {
    const t0 = 0.05 + (1 - Math.min(n.d / 220, 1)) * 0.15 + rand() * 0.45, t1 = t0 + 0.35;
    const big = rand() < 0.3;
    const rr = big ? 3.4 : 2.2;
    const color = big ? C.accent : C.secondary;
    const tw = 2.4 + rand() * 2.6, tb0 = LIGHT + rand() * 3;
    dots += `<g transform="translate(${r1(n.x)},${r1(n.y)})"><g>${onceT('scale', ['0', '0', '1.6', '1'], 0, t1, { kt: [0, r2(t0 / t1), r2((t0 + 0.2) / t1), 1], ease: EASE_OUT })}<circle cx="0" cy="0" r="${rr}" fill="${C.bg}" stroke="${color}" stroke-width="1.4"/><circle cx="0" cy="0" r="${r2(rr * 0.45)}" fill="${color}">${loop('opacity', [1, 0.25, 1], tb0, tw)}</circle></g></g>`;
  });

  // 中心点亮：标题框四角的取景框收拢 + 赭石“通电”标题冷却。
  const corner = (x, y, sx, sy) => `<g transform="translate(${r1(x)},${r1(y)})"><g>${onceT('translate', [`${-sx * 18} ${-sy * 18}`, `${-sx * 18} ${-sy * 18}`, '0 0'], 0, LIGHT + 0.3, { kt: [0, r2((LIGHT - 0.3) / (LIGHT + 0.3)), 1], ease: EASE_OUT })}<rect x="${sx < 0 ? 0 : -12}" y="${sy < 0 ? 0 : -1.5}" width="12" height="1.5" fill="${C.accent}"/><rect x="${sx < 0 ? 0 : -1.5}" y="${sy < 0 ? 0 : -12}" width="1.5" height="12" fill="${C.accent}"/></g></g>`;
  const frame = corner(tb.x - 6, tb.y - 4, -1, -1) + corner(tb.x + tb.w + 6, tb.y - 4, 1, -1) + corner(tb.x - 6, tb.y + tb.h + 4, -1, 1) + corner(tb.x + tb.w + 6, tb.y + tb.h + 4, 1, 1);
  const frameFade = `<g>${once('opacity', [0, 0, 1], 0, LIGHT + 0.3, { kt: [0, r2((LIGHT - 0.3) / (LIGHT + 0.3)), 1], ease: null })}${frame}</g>`;

  const title = titleSvg(C, S, L);
  const cover = paperCover(C, S.lineBoxes, LIGHT, 0.35);
  const glow = `<g opacity="0">${once('opacity', [0, 0, 1, 0], 0, LIGHT + 1, { kt: [0, r2((LIGHT - 0.05) / (LIGHT + 1)), r2((LIGHT + 0.1) / (LIGHT + 1)), 1], ease: null })}${titleSvg(C, S, L, C.accent)}</g>`;

  // 标题框里的中心脉冲：揭开时一圈。
  const hubRing = `<g transform="translate(${cx},${r1(cy)})">${ring(r1(S.titleW / 2 + 14), r1((S.title.bottom - S.title.top) / 2 + 16), `stroke="${C.accent}" stroke-width="1.4" opacity="0"`, `${onceT('scale', ['0.6', '0.6', '1.35'], 0, LIGHT + 0.8, { kt: [0, r2(LIGHT / (LIGHT + 0.8)), 1], ease: EASE_OUT })}${once('opacity', [0, 0, 0.7, 0], 0, LIGHT + 0.8, { kt: [0, r2(LIGHT / (LIGHT + 0.8)), r2((LIGHT + 0.06) / (LIGHT + 0.8)), 1], ease: null })}`)}</g>`;

  let front = labelSvg(C, S, L);
  front += subtitleSvg(C, S, L) + S.subLines.map((box, i) => paperWipe(C, box, LIGHT + 0.35 + i * 0.2, LIGHT + 0.95 + i * 0.2)).join('');
  front += growBar(C, S, LIGHT + 0.2, LIGHT + 0.6);
  front += tagsSvg(C, S, LIGHT + 1.0);
  front += hintSvg(C, S, L, '向下滑动开始阅读', LIGHT + 1.5);

  return `${L.coverSvgOpen(W, H, C.bg, ' data-template="signal-net"')}${lines}${pulses}${dots}${hubRing}${title}${cover}${glow}${frameFade}${front}</svg>`;
}

export const SHOWPIECES = {
  'particle-forge': templateParticleForge,
  'impact': templateImpact,
  'signal-net': templateSignalNet,
};
