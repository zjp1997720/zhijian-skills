/**
 * display-glyphs.mjs
 * 开场标题转成字形路径：公众号不能嵌字体，读者手机没有霞鹜文楷，<text> 会退成系统黑体或宋体。
 * 把标题画成 <path> 后，任何手机上都是品牌判断字（霞鹜文楷 Medium）。
 *
 * 找字体：ZHIJIAN_FONT_DIR → 用户/系统字体目录。找不到字体或缺字时返回 null，
 * 调用方退回 <text>（向下兼容：没装字体的机器照样能出图，只是读者端按字体栈降级）。
 */

import fs from 'fs';
import os from 'os';
import path from 'path';
import { createRequire } from 'module';

const require = createRequire(import.meta.url);
const DISPLAY_FONT_FILE = 'LXGWWenKai-Medium.ttf';
const cache = new Map();

function fontDirs() {
  const home = os.homedir();
  return [
    process.env.ZHIJIAN_FONT_DIR,
    path.join(home, 'Library/Fonts'),
    '/Library/Fonts',
    path.join(home, '.local/share/fonts'),
    path.join(home, '.fonts'),
    '/usr/share/fonts',
    'C:\\Windows\\Fonts',
  ].filter(Boolean);
}

function findFile(dir, name, depth = 0) {
  let entries;
  try { entries = fs.readdirSync(dir, { withFileTypes: true }); } catch { return null; }
  for (const e of entries) if (e.isFile() && e.name === name) return path.join(dir, e.name);
  if (depth >= 3) return null;
  for (const e of entries) if (e.isDirectory()) {
    const hit = findFile(path.join(dir, e.name), name, depth + 1);
    if (hit) return hit;
  }
  return null;
}

export function loadDisplayFont(file = DISPLAY_FONT_FILE) {
  if (process.env.WECHAT_STYLER_NO_GLYPHS === '1') return null;
  if (cache.has(file)) return cache.get(file);
  let font = null;
  try {
    const hit = fontDirs().map(dir => findFile(dir, file)).find(Boolean);
    if (hit) font = require('opentype.js').loadSync(hit);
  } catch {
    font = null;
  }
  cache.set(file, font);
  return font;
}

const n = v => {
  const r = Math.round(v * 10) / 10;
  return (Object.is(r, -0) ? 0 : r).toString();
};

// 相对坐标 + 一位小数，比 opentype 默认输出小一半左右。
function relativePath(commands) {
  let out = '';
  let cx = 0, cy = 0, sx = 0, sy = 0;
  for (const c of commands) {
    if (c.type === 'M') { out += `M${n(c.x)} ${n(c.y)}`; cx = sx = Math.round(c.x * 10) / 10; cy = sy = Math.round(c.y * 10) / 10; continue; }
    if (c.type === 'Z') { out += 'z'; cx = sx; cy = sy; continue; }
    const x = Math.round(c.x * 10) / 10, y = Math.round(c.y * 10) / 10;
    if (c.type === 'L') out += `l${n(x - cx)} ${n(y - cy)}`;
    else if (c.type === 'Q') out += `q${n(c.x1 - cx)} ${n(c.y1 - cy)} ${n(x - cx)} ${n(y - cy)}`;
    else if (c.type === 'C') out += `c${n(c.x1 - cx)} ${n(c.y1 - cy)} ${n(c.x2 - cx)} ${n(c.y2 - cy)} ${n(x - cx)} ${n(y - cy)}`;
    cx = x; cy = y;
  }
  return out.replace(/ -/g, '-');
}

export function hasGlyphs(font, text) {
  return [...String(text)].every(ch => /\s/.test(ch) || font.charToGlyphIndex(ch) > 0);
}

export function glyphWidth(font, text, size) {
  return font.getAdvanceWidth(String(text), size, { kerning: true });
}

// 返回一行文字的 path d（基线在 baseline，按 anchor 对齐）和宽度。
export function glyphLine(font, text, size, x, baseline, anchor = 'middle') {
  const width = glyphWidth(font, text, size);
  const left = anchor === 'middle' ? x - width / 2 : anchor === 'end' ? x - width : x;
  const p = font.getPath(String(text), left, baseline, size, { kerning: true });
  return { d: relativePath(p.commands), width };
}
