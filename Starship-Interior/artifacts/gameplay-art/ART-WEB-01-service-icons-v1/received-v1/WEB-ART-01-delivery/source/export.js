#!/usr/bin/env node
/*
 * WEB-ART-01 PNG 导出（可复现）
 *
 * 依赖：Node.js 18+；sharp 0.33+（内置 libvips + librsvg 渲染 SVG，无需另装系统库）
 *   安装：npm install sharp
 * 运行（在成果根目录 WEB-ART-01-delivery/ 下）：
 *   node source/export.js            # 重建全部 textures/<size>/<id>.png
 *   node source/export.js svc_market # 只导出指定 id
 *
 * 做法：每个尺寸直接从 64 网格 SVG 按目标像素渲染（不是从大图缩小），
 * 只取渲染得到的 alpha 覆盖率；RGB 全部写 255（直通 alpha、运行时着色）。
 * 不经过黑底合成。若存在 source/svg/small/<id>.<size>.svg，则该尺寸改用简化稿（本批未使用）。
 */
const fs = require('fs');
const path = require('path');
const sharp = require('sharp');

const ROOT = path.resolve(__dirname, '..');
const SIZES = [16, 24, 32, 48, 64];
const SVG_DIR = path.join(ROOT, 'source', 'svg');

async function exportOne(id, size) {
  const small = path.join(SVG_DIR, 'small', `${id}.${size}.svg`);
  const src = fs.existsSync(small) ? small : path.join(SVG_DIR, `${id}.svg`);
  const svg = fs.readFileSync(src);
  // 64 用户单位 → size 像素：density = 72 * size / 64
  const { data, info } = await sharp(svg, { density: (72 * size) / 64 })
    .resize(size, size, { fit: 'fill' })
    .ensureAlpha()
    .raw()
    .toBuffer({ resolveWithObject: true });
  if (info.width !== size || info.height !== size || info.channels !== 4) {
    throw new Error(`${id}@${size}: unexpected raster ${info.width}x${info.height}x${info.channels}`);
  }
  const out = Buffer.alloc(size * size * 4);
  for (let i = 0; i < size * size; i++) {
    out[i * 4] = 255; out[i * 4 + 1] = 255; out[i * 4 + 2] = 255;
    out[i * 4 + 3] = data[i * 4 + 3];
  }
  const dst = path.join(ROOT, 'textures', String(size), `${id}.png`);
  fs.mkdirSync(path.dirname(dst), { recursive: true });
  await sharp(out, { raw: { width: size, height: size, channels: 4 } })
    .png({ compressionLevel: 9, palette: false })
    .toFile(dst);
  return path.relative(ROOT, src);
}

(async () => {
  const only = process.argv.slice(2);
  const ids = fs.readdirSync(SVG_DIR).filter(f => f.endsWith('.svg')).map(f => f.slice(0, -4))
    .filter(id => !only.length || only.includes(id)).sort();
  if (!ids.length) throw new Error('no SVG sources found');
  for (const id of ids) {
    const used = [];
    for (const s of SIZES) used.push(`${s}:${await exportOne(id, s)}`);
    console.log(id, used.join('  '));
  }
  console.log(`exported ${ids.length} icons x ${SIZES.length} sizes`);
})().catch(e => { console.error(e); process.exit(1); });
