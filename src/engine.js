/* ===========================================================
   PixelShrink engine — every tool on the site runs on this file.
   100% client-side. Nothing is ever uploaded.

   A page declares what it is with:
     <div id="tool" data-config='{"mode":"convert","from":"png","to":"jpg"}'></div>
   and this engine renders the right controls and does the work.

   Modes: convert | compress | resize | rotate | flip | grayscale | pdf | base64
   =========================================================== */
(function () {
  'use strict';

  const root = document.getElementById('tool');
  if (!root) return;

  let cfg = {};
  try { cfg = JSON.parse(root.getAttribute('data-config') || '{}'); } catch (e) { cfg = {}; }
  cfg.mode = cfg.mode || 'convert';

  /* ---------- format metadata ---------- */
  const FORMATS = {
    png:  { label: 'PNG',  ext: 'png',  mime: 'image/png',  lossy: false, alpha: true,  native: true },
    jpg:  { label: 'JPG',  ext: 'jpg',  mime: 'image/jpeg', lossy: true,  alpha: false, native: true },
    webp: { label: 'WebP', ext: 'webp', mime: 'image/webp', lossy: true,  alpha: true,  native: true },
    bmp:  { label: 'BMP',  ext: 'bmp',  mime: 'image/bmp',  lossy: false, alpha: false, native: false },
    ico:  { label: 'ICO',  ext: 'ico',  mime: 'image/x-icon', lossy: false, alpha: true, native: false },
  };
  const OUTPUT_ORDER = ['png', 'jpg', 'webp', 'bmp', 'ico'];

  /* ---------- small helpers ---------- */
  const $ = (sel, el) => (el || root).querySelector(sel);
  const el = (tag, attrs, children) => {
    const n = document.createElement(tag);
    if (attrs) for (const k in attrs) {
      if (attrs[k] == null) continue;
      if (k === 'class') n.className = attrs[k];
      else if (k === 'html') n.innerHTML = attrs[k];
      else if (k === 'text') n.textContent = attrs[k];
      else if (k.startsWith('on')) n.addEventListener(k.slice(2), attrs[k]);
      else n.setAttribute(k, attrs[k]);
    }
    (children || []).forEach((c) => c && n.appendChild(typeof c === 'string' ? document.createTextNode(c) : c));
    return n;
  };
  const humanSize = (b) => b < 1024 ? b + ' B' : b < 1048576 ? (b / 1024).toFixed(1) + ' KB' : (b / 1048576).toFixed(2) + ' MB';
  const baseName = (name) => name.replace(/\.[^.]+$/, '');
  const clamp = (v, a, b) => Math.min(b, Math.max(a, v));

  /* ---------- CRC32 (PNG + ZIP) ---------- */
  const CRC_TABLE = (() => {
    const t = new Uint32Array(256);
    for (let n = 0; n < 256; n++) { let c = n; for (let k = 0; k < 8; k++) c = c & 1 ? 0xEDB88320 ^ (c >>> 1) : c >>> 1; t[n] = c >>> 0; }
    return t;
  })();
  function crc32(bytes) {
    let c = 0xFFFFFFFF;
    for (let i = 0; i < bytes.length; i++) c = CRC_TABLE[(c ^ bytes[i]) & 0xFF] ^ (c >>> 8);
    return (c ^ 0xFFFFFFFF) >>> 0;
  }

  /* ---------- image loading (handles SVG without intrinsic size) ---------- */
  function readAsText(file) {
    return new Promise((res, rej) => { const r = new FileReader(); r.onload = () => res(r.result); r.onerror = () => rej(new Error('Could not read file')); r.readAsText(file); });
  }
  async function loadImage(file) {
    const isSvg = /svg/i.test(file.type) || /\.svg$/i.test(file.name);
    let blob = file;
    if (isSvg) {
      // Browsers give an SVG without explicit width/height a default 300×150 box.
      // If the file lacks a real pixel size, render it 1024px wide at its viewBox aspect ratio.
      const text = await readAsText(file);
      const open = /<svg\b[^>]*>/i.exec(text);
      const tag = open ? open[0] : '';
      const px = (attr) => { const m = new RegExp(attr + '\\s*=\\s*["\']\\s*([\\d.]+)\\s*(px)?\\s*["\']', 'i').exec(tag); return m ? parseFloat(m[1]) : 0; };
      const hasSize = px('width') > 0 && px('height') > 0;
      if (!hasSize) {
        const vb = /viewBox\s*=\s*["']\s*([\d.\-]+)[\s,]+([\d.\-]+)[\s,]+([\d.\-]+)[\s,]+([\d.\-]+)/i.exec(tag);
        let w = 1024, h = 1024;
        if (vb) { const vw = parseFloat(vb[3]), vh = parseFloat(vb[4]); if (vw > 0 && vh > 0) { w = 1024; h = Math.round(1024 * vh / vw); } }
        const cleaned = tag.replace(/\s(width|height)\s*=\s*["'][^"']*["']/gi, '');
        const patched = text.replace(tag, cleaned.replace(/<svg\b/i, '<svg width="' + w + '" height="' + h + '"'));
        blob = new Blob([patched], { type: 'image/svg+xml' });
      }
    }
    const url = URL.createObjectURL(blob);
    const img = await new Promise((resolve, reject) => {
      const i = new Image();
      i.onload = () => resolve(i);
      i.onerror = () => reject(new Error(isSvg ? 'This SVG could not be rendered' : 'This file could not be decoded as an image by your browser'));
      i.src = url;
    });
    return { img, url, width: img.naturalWidth || img.width, height: img.naturalHeight || img.height };
  }

  /* ---------- canvas building (resize / rotate / flip / grayscale / flatten) ---------- */
  function buildCanvas(src, opts) {
    const angle = ((opts.rotate || 0) % 360 + 360) % 360;
    let w = opts.width || src.width, h = opts.height || src.height;
    const swap = !opts.crop && (angle === 90 || angle === 270);
    const canvas = document.createElement('canvas');
    canvas.width = swap ? h : w;
    canvas.height = swap ? w : h;
    const ctx = canvas.getContext('2d');
    if (opts.background) { ctx.fillStyle = opts.background; ctx.fillRect(0, 0, canvas.width, canvas.height); }
    ctx.save();
    ctx.translate(canvas.width / 2, canvas.height / 2);
    if (!opts.crop) ctx.rotate(angle * Math.PI / 180);
    ctx.scale(opts.flipH ? -1 : 1, opts.flipV ? -1 : 1);
    if (opts.grayscale) ctx.filter = 'grayscale(100%)';
    ctx.imageSmoothingEnabled = true;
    ctx.imageSmoothingQuality = 'high';
    if (opts.crop) ctx.drawImage(src.img, opts.crop.x, opts.crop.y, opts.crop.w, opts.crop.h, -w / 2, -h / 2, w, h);
    else ctx.drawImage(src.img, -w / 2, -h / 2, w, h);
    ctx.restore();
    return canvas;
  }

  function encodeNative(canvas, mime, quality) {
    return new Promise((resolve, reject) => {
      canvas.toBlob((blob) => {
        if (blob && blob.type === mime) resolve(blob);
        else reject(new Error("Your browser can't export " + mime.replace('image/', '').toUpperCase() + ' — try the latest Chrome, Firefox, or Edge'));
      }, mime, quality);
    });
  }

  /* Write a print resolution into a JPEG's JFIF header, so photo apps print it at the intended physical size. */
  async function setJpegDpi(blob, dpi) {
    const b = new Uint8Array(await blob.arrayBuffer());
    if (b[0] !== 0xFF || b[1] !== 0xD8) return blob;
    const jfif = b[2] === 0xFF && b[3] === 0xE0 && b[6] === 0x4A && b[7] === 0x46 && b[8] === 0x49 && b[9] === 0x46 && b[10] === 0;
    if (jfif) {
      b[13] = 1; b[14] = dpi >> 8; b[15] = dpi & 255; b[16] = dpi >> 8; b[17] = dpi & 255;
      return new Blob([b], { type: 'image/jpeg' });
    }
    const app0 = new Uint8Array([0xFF, 0xE0, 0, 16, 0x4A, 0x46, 0x49, 0x46, 0, 1, 1, 1, dpi >> 8, dpi & 255, dpi >> 8, dpi & 255, 0, 0]);
    return new Blob([b.subarray(0, 2), app0, b.subarray(2)], { type: 'image/jpeg' });
  }

  /* ---------- noise reduction (edge-preserving bilateral filter) ---------- */
  // Each pixel becomes a weighted average of its neighbours. A neighbour counts less the further away it is
  // AND the more different its colour is, so flat areas (where grain lives) are smoothed while edges stay put.
  const DENOISE = {
    light:  { radius: 2, sigmaS: 1.5, sigmaR: 25 },
    medium: { radius: 3, sigmaS: 2,   sigmaR: 45 },
    strong: { radius: 4, sigmaS: 2.6, sigmaR: 70 },
  };
  const tick = () => new Promise((r) => setTimeout(r, 0));
  async function denoiseImageData(img, opt, isStale) {
    const w = img.width, h = img.height, data = img.data, out = new Uint8ClampedArray(data.length);
    const radius = opt.radius, side = 2 * radius + 1, ws = new Float32Array(side * side), lut = new Float32Array(766);
    for (let dy = -radius; dy <= radius; dy++) for (let dx = -radius; dx <= radius; dx++) ws[(dy + radius) * side + dx + radius] = Math.exp(-(dx * dx + dy * dy) / (2 * opt.sigmaS * opt.sigmaS));
    for (let d = 0; d < 766; d++) lut[d] = Math.exp(-(d * d) / (2 * opt.sigmaR * opt.sigmaR));
    let last = performance.now();
    for (let y = 0; y < h; y++) {
      const y0 = Math.max(0, y - radius), y1 = Math.min(h - 1, y + radius);
      for (let x = 0; x < w; x++) {
        const i = (y * w + x) * 4, r0 = data[i], g0 = data[i + 1], b0 = data[i + 2];
        const x0 = Math.max(0, x - radius), x1 = Math.min(w - 1, x + radius);
        let sr = 0, sg = 0, sb = 0, sw = 0;
        for (let yy = y0; yy <= y1; yy++) {
          let j = (yy * w + x0) * 4, k = (yy - y + radius) * side + (x0 - x + radius);
          for (let xx = x0; xx <= x1; xx++, j += 4, k++) {
            const r = data[j], g = data[j + 1], b = data[j + 2];
            const wt = ws[k] * lut[Math.abs(r - r0) + Math.abs(g - g0) + Math.abs(b - b0)];
            sr += r * wt; sg += g * wt; sb += b * wt; sw += wt;
          }
        }
        out[i] = sr / sw; out[i + 1] = sg / sw; out[i + 2] = sb / sw; out[i + 3] = data[i + 3];
      }
      if (performance.now() - last > 40) {   // keep the page responsive on big photos
        await tick(); last = performance.now();
        if (isStale && isStale()) throw new Error('superseded');
      }
    }
    return new ImageData(out, w, h);
  }

  /* ---------- compress to a target file size ---------- */
  // Finds the highest JPEG quality (50-95%) that fits under the target. Only if even 50% is too big
  // does it shrink the pixel dimensions, in as small a step as possible.
  async function encodeToTarget(src, opts, targetBytes) {
    const MINQ = 0.5, MAXQ = 0.95;
    const baseW = opts.width || src.width, baseH = opts.height || src.height;
    const at = (scale) => buildCanvas(src, Object.assign({}, opts, { width: Math.max(1, Math.round(baseW * scale)), height: Math.max(1, Math.round(baseH * scale)) }));
    let scale = 1, canvas = at(scale), blob = await encodeNative(canvas, 'image/jpeg', MINQ);
    for (let i = 0; i < 14 && blob.size > targetBytes && Math.min(canvas.width, canvas.height) > 24; i++) {
      scale *= Math.max(0.5, Math.min(0.93, Math.sqrt(targetBytes / blob.size) * 0.97));
      canvas = at(scale); blob = await encodeNative(canvas, 'image/jpeg', MINQ);
    }
    if (blob.size > targetBytes) {           // cannot reach it: return the smallest sensible attempt
      blob = await encodeNative(canvas, 'image/jpeg', 0.3);
      return { blob, canvas, quality: 30, met: blob.size <= targetBytes, scaled: scale < 1 };
    }
    let lo = MINQ, hi = MAXQ, best = { blob, q: MINQ };
    const top = await encodeNative(canvas, 'image/jpeg', MAXQ);
    if (top.size <= targetBytes) best = { blob: top, q: MAXQ };
    else for (let i = 0; i < 7; i++) {
      const mid = (lo + hi) / 2, b = await encodeNative(canvas, 'image/jpeg', mid);
      if (b.size <= targetBytes) { best = { blob: b, q: mid }; lo = mid; } else hi = mid;
    }
    return { blob: best.blob, canvas, quality: Math.round(best.q * 100), met: true, scaled: scale < 1 };
  }

  /* ---------- WebP via libwebp (WebAssembly), for lossless output and as a fallback ----------
     The browser's own WebP export is lossy-only in some browsers and, in the ones that can do lossless, a fast
     low-effort encoder. libwebp at full effort is much smaller for graphics. Runs in a worker, loaded on demand. */
  let webpWorker = null, webpSeq = 0;
  const webpPending = new Map();
  function getWebpWorker() {
    if (webpWorker) return webpWorker;
    const w = new Worker('/vendor/webp/webp-worker.js', { type: 'module' });
    w.onmessage = (e) => {
      const p = webpPending.get(e.data.id); if (!p) return;
      webpPending.delete(e.data.id);
      if (e.data.ok) p.res(new Blob([e.data.buf], { type: 'image/webp' })); else p.rej(new Error(e.data.error));
    };
    w.onerror = () => { webpPending.forEach((p) => p.rej(new Error('The WebP encoder could not be loaded'))); webpPending.clear(); try { w.terminate(); } catch (_) {} webpWorker = null; };
    return (webpWorker = w);
  }
  function encodeWebpWasm(canvas, quality, lossless) {
    return new Promise((res, rej) => {
      let worker;
      try { worker = getWebpWorker(); } catch (err) { return rej(err); }
      const img = canvas.getContext('2d').getImageData(0, 0, canvas.width, canvas.height);
      const px = canvas.width * canvas.height;
      // effort 4: under about a second on typical images. Effort 6 saves a further 0-14% but is 6-10x slower on photos and screenshots.
      const options = lossless ? { lossless: 1, quality: 100, method: px <= 8e6 ? 4 : 2 } : { lossless: 0, quality: Math.round(quality * 100), method: 4 };
      const id = ++webpSeq;
      webpPending.set(id, { res, rej });
      worker.postMessage({ id, buf: img.data.buffer, width: canvas.width, height: canvas.height, options }, [img.data.buffer]);
    });
  }
  // WebP encoder choice: quality 100% means lossless (libwebp); otherwise the browser's own encoder, with libwebp as the fallback.
  async function encodeWebp(canvas, quality) {
    if (quality >= 1) {
      try { return await encodeWebpWasm(canvas, quality, true); } catch (_) { /* fall back to the browser's encoder */ }
      return encodeNative(canvas, 'image/webp', 1);
    }
    try { return await encodeNative(canvas, 'image/webp', quality); }
    catch (err) { try { return await encodeWebpWasm(canvas, quality, false); } catch (_) { throw err; } }
  }
  const blobBytes = async (blob) => new Uint8Array(await blob.arrayBuffer());

  /* ---------- BMP encoder (24-bit, uncompressed) ---------- */
  function encodeBmp(canvas) {
    const w = canvas.width, h = canvas.height;
    const data = canvas.getContext('2d').getImageData(0, 0, w, h).data;
    const rowSize = Math.floor((24 * w + 31) / 32) * 4;
    const pixelArraySize = rowSize * h;
    const buf = new ArrayBuffer(54 + pixelArraySize);
    const v = new DataView(buf);
    v.setUint8(0, 0x42); v.setUint8(1, 0x4D);
    v.setUint32(2, 54 + pixelArraySize, true);
    v.setUint32(10, 54, true);
    v.setUint32(14, 40, true);
    v.setInt32(18, w, true); v.setInt32(22, h, true);
    v.setUint16(26, 1, true); v.setUint16(28, 24, true);
    v.setUint32(34, pixelArraySize, true);
    v.setInt32(38, 2835, true); v.setInt32(42, 2835, true);
    let o = 54;
    for (let y = h - 1; y >= 0; y--) {
      for (let x = 0; x < w; x++) {
        const i = (y * w + x) * 4;
        v.setUint8(o++, data[i + 2]); v.setUint8(o++, data[i + 1]); v.setUint8(o++, data[i]);
      }
      o += rowSize - w * 3;
    }
    return new Blob([buf], { type: 'image/bmp' });
  }

  /* ---------- ICO encoder (PNG-compressed, multi-size) ---------- */
  async function encodeIco(src, sizes) {
    const images = [];
    for (const size of sizes) {
      // fit the image inside a square, centered, transparent padding (no stretching)
      const c = document.createElement('canvas'); c.width = c.height = size;
      const ctx = c.getContext('2d');
      ctx.imageSmoothingEnabled = true; ctx.imageSmoothingQuality = 'high';
      const s = Math.min(size / src.width, size / src.height);
      const dw = src.width * s, dh = src.height * s;
      ctx.drawImage(src.img, (size - dw) / 2, (size - dh) / 2, dw, dh);
      images.push({ size, bytes: await blobBytes(await encodeNative(c, 'image/png')) });
    }
    let offset = 6 + images.length * 16;
    const header = new Uint8Array(6); const hv = new DataView(header.buffer);
    hv.setUint16(2, 1, true); hv.setUint16(4, images.length, true);
    const dir = new Uint8Array(images.length * 16); const dv = new DataView(dir.buffer);
    images.forEach((im, i) => {
      const b = i * 16;
      dv.setUint8(b, im.size >= 256 ? 0 : im.size); dv.setUint8(b + 1, im.size >= 256 ? 0 : im.size);
      dv.setUint16(b + 4, 1, true); dv.setUint16(b + 6, 32, true);
      dv.setUint32(b + 8, im.bytes.length, true); dv.setUint32(b + 12, offset, true);
      offset += im.bytes.length;
    });
    return new Blob([header, dir, ...images.map((i) => i.bytes)], { type: 'image/x-icon' });
  }

  /* ---------- Real PNG compression: palette quantization + indexed PNG encoder ---------- */
  function quantize(rgba, count, maxColors, dither, width) {
    // 1. collect samples (transparent pixels handled separately)
    const step = Math.max(1, Math.floor(count / 150000));
    const samples = [];
    let hasTransparent = false;
    for (let i = 0; i < count; i += step) {
      const o = i * 4;
      if (rgba[o + 3] === 0) { hasTransparent = true; continue; }
      samples.push([rgba[o], rgba[o + 1], rgba[o + 2], rgba[o + 3]]);
    }
    if (!hasTransparent) for (let i = 0; i < count; i++) if (rgba[i * 4 + 3] === 0) { hasTransparent = true; break; }
    const target = Math.max(2, maxColors - (hasTransparent ? 1 : 0));

    // 2. median cut
    const stats = (box) => {
      const mn = [255, 255, 255, 255], mx = [0, 0, 0, 0];
      for (const p of box.pix) for (let c = 0; c < 4; c++) { if (p[c] < mn[c]) mn[c] = p[c]; if (p[c] > mx[c]) mx[c] = p[c]; }
      let axis = 0, range = -1;
      for (let c = 0; c < 4; c++) { const r = mx[c] - mn[c]; if (r > range) { range = r; axis = c; } }
      box.axis = axis; box.range = range;
    };
    let boxes = [{ pix: samples.length ? samples : [[0, 0, 0, 255]] }];
    stats(boxes[0]);
    while (boxes.length < target) {
      let bi = -1, br = 0;
      for (let i = 0; i < boxes.length; i++) if (boxes[i].pix.length > 1 && boxes[i].range > br) { br = boxes[i].range; bi = i; }
      if (bi < 0) break;
      const box = boxes[bi], ax = box.axis;
      box.pix.sort((a, b) => a[ax] - b[ax]);
      const mid = box.pix.length >> 1;
      const b1 = { pix: box.pix.slice(0, mid) }, b2 = { pix: box.pix.slice(mid) };
      stats(b1); stats(b2);
      boxes.splice(bi, 1, b1, b2);
    }
    const palette = boxes.map((b) => {
      let r = 0, g = 0, bl = 0, a = 0;
      for (const p of b.pix) { r += p[0]; g += p[1]; bl += p[2]; a += p[3]; }
      const k = b.pix.length;
      return [Math.round(r / k), Math.round(g / k), Math.round(bl / k), Math.round(a / k)];
    });
    let transparentIndex = -1;
    if (hasTransparent) { transparentIndex = palette.length; palette.push([0, 0, 0, 0]); }

    // 3. map every pixel to nearest palette entry (with cache + optional dithering)
    const cache = new Map();
    const nearest = (r, g, b, a) => {
      const key = ((r >> 2) << 18) | ((g >> 2) << 12) | ((b >> 2) << 6) | (a >> 2);
      let idx = cache.get(key);
      if (idx !== undefined) return idx;
      let best = 0, bd = Infinity;
      for (let i = 0; i < palette.length; i++) {
        if (i === transparentIndex) continue;
        const p = palette[i];
        const dr = p[0] - r, dg = p[1] - g, db = p[2] - b, da = p[3] - a;
        const d = dr * dr + dg * dg + db * db + da * da * 2;
        if (d < bd) { bd = d; best = i; }
      }
      cache.set(key, best);
      return best;
    };
    const indices = new Uint8Array(count);
    if (!dither) {
      for (let i = 0; i < count; i++) {
        const o = i * 4;
        indices[i] = rgba[o + 3] === 0 && transparentIndex >= 0 ? transparentIndex : nearest(rgba[o], rgba[o + 1], rgba[o + 2], rgba[o + 3]);
      }
    } else {
      const height = count / width;
      let errCur = new Float32Array((width + 2) * 3), errNext = new Float32Array((width + 2) * 3);
      for (let y = 0; y < height; y++) {
        errNext.fill(0);
        for (let x = 0; x < width; x++) {
          const i = y * width + x, o = i * 4, e = (x + 1) * 3;
          const a = rgba[o + 3];
          if (a === 0 && transparentIndex >= 0) { indices[i] = transparentIndex; continue; }
          const r = clamp(Math.round(rgba[o] + errCur[e]), 0, 255);
          const g = clamp(Math.round(rgba[o + 1] + errCur[e + 1]), 0, 255);
          const b = clamp(Math.round(rgba[o + 2] + errCur[e + 2]), 0, 255);
          const idx = nearest(r, g, b, a);
          indices[i] = idx;
          const p = palette[idx];
          const er = r - p[0], eg = g - p[1], eb = b - p[2];
          errCur[e + 3] += er * 7 / 16; errCur[e + 4] += eg * 7 / 16; errCur[e + 5] += eb * 7 / 16;
          errNext[e - 3] += er * 3 / 16; errNext[e - 2] += eg * 3 / 16; errNext[e - 1] += eb * 3 / 16;
          errNext[e] += er * 5 / 16; errNext[e + 1] += eg * 5 / 16; errNext[e + 2] += eb * 5 / 16;
          errNext[e + 3] += er / 16; errNext[e + 4] += eg / 16; errNext[e + 5] += eb / 16;
        }
        const t = errCur; errCur = errNext; errNext = t;
      }
    }
    return { palette, indices };
  }

  async function zlibDeflate(bytes) {
    if (typeof CompressionStream === 'undefined') throw new Error('PNG compression needs a newer browser (Chrome 80+, Firefox 113+, Safari 16.4+)');
    const cs = new CompressionStream('deflate');
    const writer = cs.writable.getWriter();
    writer.write(bytes); writer.close();
    return new Uint8Array(await new Response(cs.readable).arrayBuffer());
  }

  function pngChunk(type, data) {
    const out = new Uint8Array(12 + data.length);
    const v = new DataView(out.buffer);
    v.setUint32(0, data.length);
    for (let i = 0; i < 4; i++) out[4 + i] = type.charCodeAt(i);
    out.set(data, 8);
    const crcBody = out.subarray(4, 8 + data.length);
    v.setUint32(8 + data.length, crc32(crcBody));
    return out;
  }

  async function encodeIndexedPng(canvas, maxColors, dither) {
    const w = canvas.width, h = canvas.height;
    const rgba = canvas.getContext('2d').getImageData(0, 0, w, h).data;
    const { palette, indices } = quantize(rgba, w * h, maxColors, dither, w);
    const bitDepth = palette.length <= 2 ? 1 : palette.length <= 4 ? 2 : palette.length <= 16 ? 4 : 8;
    const rowBytes = Math.ceil(w * bitDepth / 8);
    const raw = new Uint8Array((rowBytes + 1) * h);
    for (let y = 0; y < h; y++) {
      const rowStart = y * (rowBytes + 1);
      raw[rowStart] = 0; // filter: none
      if (bitDepth === 8) {
        raw.set(indices.subarray(y * w, y * w + w), rowStart + 1);
      } else {
        for (let x = 0; x < w; x++) {
          const bit = x * bitDepth;
          raw[rowStart + 1 + (bit >> 3)] |= indices[y * w + x] << (8 - bitDepth - (bit & 7));
        }
      }
    }
    const ihdr = new Uint8Array(13); const iv = new DataView(ihdr.buffer);
    iv.setUint32(0, w); iv.setUint32(4, h); ihdr[8] = bitDepth; ihdr[9] = 3; ihdr[10] = 0; ihdr[11] = 0; ihdr[12] = 0;
    const plte = new Uint8Array(palette.length * 3);
    palette.forEach((p, i) => { plte[i * 3] = p[0]; plte[i * 3 + 1] = p[1]; plte[i * 3 + 2] = p[2]; });
    let trnsLen = palette.length;
    while (trnsLen > 0 && palette[trnsLen - 1][3] === 255) trnsLen--;
    const trns = new Uint8Array(trnsLen);
    for (let i = 0; i < trnsLen; i++) trns[i] = palette[i][3];
    const idat = await zlibDeflate(raw);
    const parts = [new Uint8Array([0x89, 0x50, 0x4E, 0x47, 0x0D, 0x0A, 0x1A, 0x0A]), pngChunk('IHDR', ihdr), pngChunk('PLTE', plte)];
    if (trnsLen > 0) parts.push(pngChunk('tRNS', trns));
    parts.push(pngChunk('IDAT', idat), pngChunk('IEND', new Uint8Array(0)));
    return new Blob(parts, { type: 'image/png' });
  }

  /* ---------- PDF writer (images embedded as JPEG) ---------- */
  const PAGE_SIZES = { a4: [595.28, 841.89], letter: [612, 792] };
  async function buildPdf(pages, opts) {
    // pages: [{ canvas }]  opts: { pageSize, orientation, margin, quality, background }
    const enc = new TextEncoder();
    const parts = []; let offset = 0; const offsets = [];
    const push = (x) => { const b = typeof x === 'string' ? enc.encode(x) : x; parts.push(b); offset += b.length; };
    push('%PDF-1.4\n'); push(new Uint8Array([0x25, 0xE2, 0xE3, 0xCF, 0xD3, 0x0A]));
    const n = pages.length;
    const ids = pages.map((_, i) => ({ img: 3 + i * 3, content: 4 + i * 3, page: 5 + i * 3 }));
    const addObj = (id, body) => { offsets[id] = offset; push(id + ' 0 obj\n'); push(body); push('\nendobj\n'); };
    addObj(1, '<< /Type /Catalog /Pages 2 0 R >>');
    addObj(2, '<< /Type /Pages /Kids [' + ids.map((x) => x.page + ' 0 R').join(' ') + '] /Count ' + n + ' >>');
    for (let i = 0; i < n; i++) {
      const c = pages[i].canvas;
      const jpg = await blobBytes(await encodeNative(c, 'image/jpeg', opts.quality));
      const iw = c.width, ih = c.height;
      let pw, ph;
      if (opts.pageSize === 'fit') { pw = iw * 0.75; ph = ih * 0.75; }
      else {
        const [a, b] = PAGE_SIZES[opts.pageSize] || PAGE_SIZES.a4;
        const landscape = opts.orientation === 'landscape' || (opts.orientation === 'auto' && iw > ih);
        pw = landscape ? b : a; ph = landscape ? a : b;
      }
      const m = opts.pageSize === 'fit' ? 0 : (opts.margin || 0);
      const scale = Math.min((pw - 2 * m) / iw, (ph - 2 * m) / ih);
      const dw = iw * scale, dh = ih * scale, dx = (pw - dw) / 2, dy = (ph - dh) / 2;
      const f = (v) => v.toFixed(2);
      offsets[ids[i].img] = offset;
      push(ids[i].img + ' 0 obj\n<< /Type /XObject /Subtype /Image /Width ' + iw + ' /Height ' + ih + ' /ColorSpace /DeviceRGB /BitsPerComponent 8 /Filter /DCTDecode /Length ' + jpg.length + ' >>\nstream\n');
      push(jpg); push('\nendstream\nendobj\n');
      const content = 'q ' + f(dw) + ' 0 0 ' + f(dh) + ' ' + f(dx) + ' ' + f(dy) + ' cm /Im' + i + ' Do Q';
      addObj(ids[i].content, '<< /Length ' + enc.encode(content).length + ' >>\nstream\n' + content + '\nendstream');
      addObj(ids[i].page, '<< /Type /Page /Parent 2 0 R /MediaBox [0 0 ' + f(pw) + ' ' + f(ph) + '] /Resources << /XObject << /Im' + i + ' ' + ids[i].img + ' 0 R >> >> /Contents ' + ids[i].content + ' 0 R >>');
    }
    const total = 3 + n * 3;
    const xref = offset;
    let x = 'xref\n0 ' + total + '\n0000000000 65535 f \n';
    for (let i = 1; i < total; i++) x += String(offsets[i]).padStart(10, '0') + ' 00000 n \n';
    push(x);
    push('trailer\n<< /Size ' + total + ' /Root 1 0 R >>\nstartxref\n' + xref + '\n%%EOF\n');
    return new Blob(parts, { type: 'application/pdf' });
  }

  /* ---------- ZIP writer (store, no compression — images are already compressed) ---------- */
  function buildZip(entries) {
    const enc = new TextEncoder();
    const parts = []; let offset = 0; const central = [];
    const d = new Date();
    const dosTime = ((d.getHours() << 11) | (d.getMinutes() << 5) | (d.getSeconds() >> 1)) & 0xFFFF;
    const dosDate = (((d.getFullYear() - 1980) << 9) | ((d.getMonth() + 1) << 5) | d.getDate()) & 0xFFFF;
    for (const e of entries) {
      const name = enc.encode(e.name), crc = crc32(e.bytes), size = e.bytes.length;
      const lh = new Uint8Array(30 + name.length); const v = new DataView(lh.buffer);
      v.setUint32(0, 0x04034b50, true); v.setUint16(4, 20, true); v.setUint16(6, 0x0800, true); v.setUint16(8, 0, true);
      v.setUint16(10, dosTime, true); v.setUint16(12, dosDate, true); v.setUint32(14, crc, true);
      v.setUint32(18, size, true); v.setUint32(22, size, true); v.setUint16(26, name.length, true); v.setUint16(28, 0, true);
      lh.set(name, 30);
      const ch = new Uint8Array(46 + name.length); const cv = new DataView(ch.buffer);
      cv.setUint32(0, 0x02014b50, true); cv.setUint16(4, 20, true); cv.setUint16(6, 20, true); cv.setUint16(8, 0x0800, true); cv.setUint16(10, 0, true);
      cv.setUint16(12, dosTime, true); cv.setUint16(14, dosDate, true); cv.setUint32(16, crc, true);
      cv.setUint32(20, size, true); cv.setUint32(24, size, true); cv.setUint16(28, name.length, true);
      cv.setUint32(42, offset, true); ch.set(name, 46);
      central.push(ch);
      parts.push(lh, e.bytes); offset += lh.length + size;
    }
    const cdStart = offset; let cdSize = 0;
    for (const c of central) { parts.push(c); cdSize += c.length; }
    const end = new Uint8Array(22); const ev = new DataView(end.buffer);
    ev.setUint32(0, 0x06054b50, true); ev.setUint16(8, entries.length, true); ev.setUint16(10, entries.length, true);
    ev.setUint32(12, cdSize, true); ev.setUint32(16, cdStart, true);
    parts.push(end);
    return new Blob(parts, { type: 'application/zip' });
  }

  /* ===========================================================
     UI
     =========================================================== */
  const state = {
    to: cfg.to || (cfg.mode === 'compress' ? cfg.format : 'webp'),
    quality: cfg.quality || (cfg.mode === 'compress' ? 70 : 85),
    colors: 256, dither: true,
    background: '#ffffff',
    icoSizes: [16, 32, 48],
    width: '', height: '', lockAspect: true,
    rotate: cfg.rotate || 0, flipH: !!cfg.flipH, flipV: !!cfg.flipV,
    pageSize: 'a4', orientation: 'auto', margin: 20, combine: true,
    results: [],
  };
  if (cfg.mode === 'compress' && cfg.format === 'png') state.quality = 100;
  if (cfg.mode === 'pdf') state.quality = 90;
  if (cfg.mode === 'denoise') state.quality = 90;
  if (cfg.mode === 'crop') state.quality = cfg.quality || 92;
  state.strength = 'medium';
  /* Crop tool. Sizes are in millimetres and become pixels at 300 DPI. Only sizes that agreed across sources are listed. */
  const mmPx = (mm) => Math.round(mm * 300 / 25.4);
  const ID = (id, label, wmm, hmm, px) => ({ id, label: label + ', ' + wmm + '×' + hmm + ' mm', w: wmm, h: hmm, px: px || [mmPx(wmm), mmPx(hmm)] });
  const PR = (id, label, win, hin) => ({ id, label, inch: true, w: win, h: hin, px: [Math.round(win * 300), Math.round(hin * 300)] });
  const CROP_GROUPS = [
    ['Free', [{ id: 'free', label: 'Free: any shape' }]],
    ['Common shapes', [
      { id: '1:1', label: 'Square (1:1)', r: 1 }, { id: '4:3', label: 'Landscape 4:3', r: 4 / 3 }, { id: '3:2', label: 'Landscape 3:2', r: 3 / 2 },
      { id: '16:9', label: 'Widescreen 16:9', r: 16 / 9 }, { id: '3:4', label: 'Portrait 3:4', r: 3 / 4 }, { id: '4:5', label: 'Portrait 4:5 (Instagram)', r: 4 / 5 },
      { id: '2:3', label: 'Portrait 2:3', r: 2 / 3 }, { id: '9:16', label: 'Story 9:16', r: 9 / 16 }]],
    ['Passport and ID photos (300 DPI)', [
      ID('uk', 'United Kingdom', 35, 45), ID('eu', 'Schengen / EU (most countries)', 35, 45), ID('pk', 'Pakistan', 35, 45),
      ID('us', 'United States (2×2 in)', 51, 51, [600, 600]), ID('ca', 'Canada', 50, 70), ID('cn', 'China', 33, 48),
      ID('jp', 'Japan', 35, 45), ID('au', 'Australia', 35, 45), ID('sa', 'Saudi Arabia', 40, 60), ID('kr', 'South Korea', 35, 45)]],
    ['India passport (pixels)', [{ id: 'in', label: 'India passport upload, 630×810 px (Passport Seva)', px: [630, 810], note: '630×810 pixels, the size Passport Seva asks for', dpi: 0 }]],
    ['Visa photo uploads (pixels)', [
      { id: 'vn', label: 'Vietnam e-visa portrait, 4×6 cm (472×709 px)', px: [472, 709], note: '472×709 pixels, which is 4×6 cm at 300 DPI', dpi: 300 },
      { id: 'cnv', label: 'China visa online form, 354×472 px', px: [354, 472], note: '354×472 pixels, the size the Chinese visa centres ask for', dpi: 0 }]],
    ['Print sizes (inches, 300 DPI)', [
      PR('p2x3', '2×3 in', 2, 3), PR('p25x35', 'Wallet 2.5×3.5 in', 2.5, 3.5), PR('p4x6', '4×6 in', 4, 6), PR('p5x7', '5×7 in', 5, 7),
      PR('p8x10', '8×10 in', 8, 10), PR('p11x14', '11×14 in', 11, 14)]],
    ['Your own size', [{ id: 'custom', label: 'Custom size…' }]],
  ];
  const CROP_ALL = {}; CROP_GROUPS.forEach((g) => g[1].forEach((p) => { CROP_ALL[p.id] = p; }));
  state.crop = { swap: false, preset: (cfg.cropPreset && CROP_ALL[cfg.cropPreset]) ? cfg.cropPreset : 'free', box: null, src: null, file: null, url: null, cw: '', ch: '', unit: 'mm', maxKb: cfg.cropMaxKb ? String(cfg.cropMaxKb) : '', face: false };
  /* What the current choice means: a locked shape (ratio) and, for ID and custom sizes, an exact output size in pixels. */
  function cropSpec() {
    const c = state.crop, p = CROP_ALL[c.preset] || CROP_ALL.free;
    if (c.preset === 'custom') {
      const w = Number(c.cw), h = Number(c.ch);
      if (!(w > 0 && h > 0)) return { ratio: null, out: null, note: '' };
      const out = c.unit === 'mm' ? [mmPx(w), mmPx(h)] : [Math.round(w), Math.round(h)];
      return { ratio: out[0] / out[1], out, note: c.unit === 'mm' ? w + '×' + h + ' mm at 300 DPI' : '', dpi: c.unit === 'mm' ? 300 : 0 };
    }
    if (p.inch) {
      const o = c.swap ? [p.px[1], p.px[0]] : p.px, a = c.swap ? [p.h, p.w] : [p.w, p.h];
      return { ratio: o[0] / o[1], out: o, note: a[0] + '×' + a[1] + ' in at 300 DPI', dpi: 300 };
    }
    if (p.px && p.note) return { ratio: p.px[0] / p.px[1], out: p.px, note: p.note, dpi: p.dpi || 0 };
    if (p.px) return { ratio: p.px[0] / p.px[1], out: p.px, note: p.w + '×' + p.h + ' mm at 300 DPI', dpi: 300 };
    if (p.r) return { ratio: p.r, out: null, note: '' };
    return { ratio: null, out: null, note: '' };
  }
  state.pages = [];          // 'combine images into one PDF': the pages, in the order they will appear
  state.targetKb = cfg.targetKb || 0;   // 'compress to N KB' pages: quality and size are searched automatically

  const NOTES = {
    ico: 'ICO bundles several sizes into one favicon file — transparency is preserved.',
    webp: 'At 100% quality WebP is lossless: opaque pixels are identical to the original, and for screenshots, charts and logos the file is usually much smaller than PNG.',
    bmp: 'BMP is uncompressed: files will be much larger than PNG or JPG. Use it only when a program specifically needs BMP.',
  };

  /* Live settings: any control change re-processes every file already in the list. */
  let reprocessTimer = null;
  function scheduleReprocess(delay) {
    clearTimeout(reprocessTimer);
    reprocessTimer = setTimeout(reprocessAll, delay == null ? 220 : delay);
  }
  async function reprocessAll() {
    for (const r of state.results.slice()) {
      if (r.src || r.srcs) await processResult(r);
    }
  }
  function allSourceFiles() {
    const out = [];
    state.results.forEach((r) => { if (r.files) out.push(...r.files); else if (r.file) out.push(r.file); });
    return out;
  }

  // Keep the dropzone headline and the preset chips in step with the Target size field.
  function syncTarget() {
    if (cfg.mode !== 'compress' || !state.targetKb) return;
    const title = root.querySelector('.dz-title');
    if (title && /^Drop an image to get it under/.test(cfg.dropTitle || '')) title.textContent = 'Drop an image to get it under ' + state.targetKb + ' KB';
    root.querySelectorAll('.chips-inline .chip').forEach((c) => c.classList.toggle('active', Number(c.getAttribute('data-kb')) === Number(state.targetKb)));
  }
  function render() {
    root.innerHTML = '';
    root.appendChild(el('div', { class: 'dropzone', id: 'dropZone', tabindex: '0', role: 'button', 'aria-label': 'Upload images' }, [
      el('div', { class: 'dz-icon', html: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"><path d="M12 3v12"/><path d="m7 8 5-5 5 5"/><path d="M5 21h14a2 2 0 0 0 2-2v-5a2 2 0 0 0-2-2h-1.26a8 8 0 1 0-15.48 0H5a2 2 0 0 0-2 2v5a2 2 0 0 0 2 2Z"/></svg>' }),
      el('div', { class: 'dz-title', text: cfg.dropTitle || 'Drop images here or click to upload' }),
      el('div', { class: 'dz-sub', text: cfg.dropSub || 'PNG, JPG, WebP, GIF, BMP, AVIF, SVG — processed entirely in your browser' }),
      el('input', { type: 'file', id: 'fileInput', accept: 'image/*,.svg,.avif,.ico,.bmp', multiple: '', hidden: '' }),
    ]));

    if (cfg.reorder) root.appendChild(el('div', { class: 'pages-panel', id: 'pagesPanel', hidden: '' }));
    if (cfg.mode === 'crop') root.appendChild(el('div', { class: 'crop-panel', id: 'cropPanel', hidden: '' }));

    const controls = el('div', { class: 'controls' });
    const mode = cfg.mode;
    const showFormatPicker = mode === 'convert' || mode === 'resize' || mode === 'rotate' || mode === 'flip' || mode === 'grayscale' || mode === 'denoise' || mode === 'crop';

    if (mode === 'crop') {
      const c = state.crop;
      const sel = el('select', { class: 'select', id: 'cropPreset', 'aria-label': 'Crop shape or ID photo size', onchange: (e) => { c.preset = e.target.value; cropControlsChanged(true); } });
      CROP_GROUPS.forEach(([g, items]) => { const og = el('optgroup', { label: g }); items.forEach((it) => { const o = el('option', { value: it.id, text: it.label }); if (c.preset === it.id) o.selected = true; og.appendChild(o); }); sel.appendChild(og); });
      controls.appendChild(el('div', { class: 'control-group' }, [el('label', { text: 'Crop to', for: 'cropPreset' }), sel, el('span', { class: 'hint', text: 'Pick a shape or an ID photo size, then drag the box over your picture.' })]));
      const cw = el('input', { type: 'number', min: '1', class: 'num', id: 'cropW', 'aria-label': 'Custom width', value: c.cw, oninput: (e) => { c.cw = e.target.value; cropControlsChanged(false); } });
      const ch = el('input', { type: 'number', min: '1', class: 'num', id: 'cropH', 'aria-label': 'Custom height', value: c.ch, oninput: (e) => { c.ch = e.target.value; cropControlsChanged(false); } });
      const un = el('select', { class: 'select', id: 'cropUnit', 'aria-label': 'Unit', onchange: (e) => { c.unit = e.target.value; cropControlsChanged(false); } });
      [['mm', 'mm (at 300 DPI)'], ['px', 'pixels']].forEach(([v, t]) => { const o = el('option', { value: v, text: t }); if (c.unit === v) o.selected = true; un.appendChild(o); });
      const custom = el('div', { class: 'control-group', id: 'cropCustom' }, [el('label', { text: 'Size' }), cw, el('span', { class: 'x', text: '×' }), ch, un]);
      custom.hidden = c.preset !== 'custom';
      controls.appendChild(custom);
      const swapChk = el('input', { type: 'checkbox', id: 'cropSwap', onchange: (e) => { c.swap = e.target.checked; cropControlsChanged(false); } });
      swapChk.checked = !!c.swap;
      const swapGroup = el('div', { class: 'control-group', id: 'cropSwapGroup' }, [el('label', { class: 'check', for: 'cropSwap' }, [swapChk, ' Landscape (turn the print sideways)'])]);
      swapGroup.hidden = !(CROP_ALL[c.preset] && CROP_ALL[c.preset].inch);
      controls.appendChild(swapGroup);
      const kb = el('input', { type: 'number', min: '1', max: '20000', class: 'num', id: 'cropMaxKb', placeholder: 'optional', 'aria-label': 'Largest file size in KB', value: c.maxKb, oninput: (e) => { c.maxKb = e.target.value; scheduleReprocess(400); } });
      controls.appendChild(el('div', { class: 'control-group' }, [el('label', { text: 'Keep under', for: 'cropMaxKb' }), kb, el('span', { class: 'unit', text: 'KB' }), el('span', { class: 'hint', text: 'For upload forms with a size limit. JPG only. Leave empty for no limit.' })]));
    }

    if (mode === 'denoise') {
      const sg = el('div', { class: 'format-picker', role: 'group', 'aria-label': 'Noise reduction strength' });
      [['light', 'Light'], ['medium', 'Medium'], ['strong', 'Strong']].forEach(([k, t]) => sg.appendChild(el('button', { type: 'button', class: 'format-btn' + (state.strength === k ? ' active' : ''), 'data-strength': k, text: t, onclick: () => { state.strength = k; sg.querySelectorAll('.format-btn').forEach((b) => b.classList.toggle('active', b.dataset.strength === k)); scheduleReprocess(0); } })));
      controls.appendChild(el('div', { class: 'control-group' }, [el('label', { text: 'Strength' }), sg, el('span', { class: 'hint', text: 'Start with Medium. Strong removes more grain but softens fine detail.' })]));
    }

    if (showFormatPicker) {
      const picker = el('div', { class: 'format-picker', role: 'group', 'aria-label': 'Output format' });
      OUTPUT_ORDER.filter((k) => (mode !== 'denoise' && mode !== 'crop') || ['png', 'jpg', 'webp'].includes(k)).forEach((k) => picker.appendChild(el('button', {
        type: 'button', class: 'format-btn' + (state.to === k ? ' active' : ''), 'data-format': k, text: FORMATS[k].label,
        onclick: () => { state.to = k; render(); scheduleReprocess(0); },
      })));
      controls.appendChild(el('div', { class: 'control-group' }, [el('label', { text: mode === 'denoise' || mode === 'crop' ? 'Save as' : 'Convert to' }), picker]));
    }

    if (mode === 'resize') {
      const wIn = el('input', { type: 'number', min: '1', placeholder: 'auto', value: state.width, class: 'num', 'aria-label': 'Width', oninput: (e) => { state.width = e.target.value; scheduleReprocess(350); } });
      const hIn = el('input', { type: 'number', min: '1', placeholder: 'auto', value: state.height, class: 'num', 'aria-label': 'Height', oninput: (e) => { state.height = e.target.value; scheduleReprocess(350); } });
      const lock = el('input', { type: 'checkbox', id: 'lockAspect', onchange: (e) => { state.lockAspect = e.target.checked; scheduleReprocess(0); } });
      lock.checked = state.lockAspect;
      controls.appendChild(el('div', { class: 'control-group' }, [
        el('label', { text: 'Size' }), wIn, el('span', { class: 'x', text: '×' }), hIn, el('span', { class: 'unit', text: 'px' }),
        el('label', { class: 'check', for: 'lockAspect' }, [lock, ' Keep aspect ratio']),
      ]));
      const presets = el('div', { class: 'preset-row' });
      [25, 50, 75].forEach((p) => presets.appendChild(el('button', { type: 'button', class: 'chip' + (state.percent === p ? ' active' : ''), text: p + '%', onclick: (ev) => { state.width = ''; state.height = ''; state.percent = p; wIn.value = ''; hIn.value = ''; presets.querySelectorAll('.chip').forEach((c) => c.classList.remove('active')); ev.currentTarget.classList.add('active'); scheduleReprocess(0); } })));
      presets.appendChild(el('span', { class: 'hint', text: 'Leave a field blank to scale it automatically.' }));
      controls.appendChild(el('div', { class: 'control-group' }, [el('label', { text: 'Or scale' }), presets]));
      wIn.addEventListener('input', () => { state.percent = null; presets.querySelectorAll('.chip').forEach((c) => c.classList.remove('active')); });
      hIn.addEventListener('input', () => { state.percent = null; presets.querySelectorAll('.chip').forEach((c) => c.classList.remove('active')); });
    }

    if (mode === 'rotate' || mode === 'flip') {
      const group = el('div', { class: 'format-picker' });
      [0, 90, 180, 270].forEach((a) => group.appendChild(el('button', { type: 'button', class: 'format-btn' + (state.rotate === a ? ' active' : ''), text: a + '°', onclick: () => { state.rotate = a; render(); scheduleReprocess(0); } })));
      controls.appendChild(el('div', { class: 'control-group' }, [el('label', { text: 'Rotate' }), group]));
      const fh = el('input', { type: 'checkbox', id: 'flipH', onchange: (e) => { state.flipH = e.target.checked; scheduleReprocess(0); } }); fh.checked = state.flipH;
      const fv = el('input', { type: 'checkbox', id: 'flipV', onchange: (e) => { state.flipV = e.target.checked; scheduleReprocess(0); } }); fv.checked = state.flipV;
      controls.appendChild(el('div', { class: 'control-group' }, [
        el('label', { text: 'Flip' }),
        el('label', { class: 'check', for: 'flipH' }, [fh, ' Horizontal']),
        el('label', { class: 'check', for: 'flipV' }, [fv, ' Vertical']),
      ]));
    }

    if (mode === 'pdf') {
      const sel = el('select', { class: 'select', onchange: (e) => { state.pageSize = e.target.value; render(); scheduleReprocess(0); } });
      [['a4', 'A4'], ['letter', 'US Letter'], ['fit', 'Fit to image']].forEach(([v, t]) => { const o = el('option', { value: v, text: t }); if (state.pageSize === v) o.selected = true; sel.appendChild(o); });
      controls.appendChild(el('div', { class: 'control-group' }, [el('label', { text: 'Page' }), sel]));
      if (state.pageSize !== 'fit') {
        const orient = el('select', { class: 'select', onchange: (e) => { state.orientation = e.target.value; scheduleReprocess(0); } });
        [['auto', 'Auto orientation'], ['portrait', 'Portrait'], ['landscape', 'Landscape']].forEach(([v, t]) => { const o = el('option', { value: v, text: t }); if (state.orientation === v) o.selected = true; orient.appendChild(o); });
        const margin = el('input', { type: 'number', min: '0', max: '100', value: state.margin, class: 'num', 'aria-label': 'Margin', oninput: (e) => { state.margin = Number(e.target.value) || 0; scheduleReprocess(350); } });
        controls.appendChild(el('div', { class: 'control-group' }, [el('label', { text: 'Layout' }), orient, el('span', { class: 'unit', text: 'margin' }), margin, el('span', { class: 'unit', text: 'pt' })]));
      }
      const combine = el('input', { type: 'checkbox', id: 'combine', onchange: (e) => { state.combine = e.target.checked; const files = allSourceFiles(); clearResults(); if (files.length) handleFiles(files); } }); combine.checked = state.combine;
      if (!cfg.reorder) controls.appendChild(el('div', { class: 'control-group' }, [el('label', { class: 'check', for: 'combine' }, [combine, ' Combine all images into one PDF'])]));
    }

    // quality / colors
    const effectiveTarget = mode === 'compress' ? cfg.format : mode === 'pdf' ? 'jpg' : state.to;
    const isPngCompress = mode === 'compress' && cfg.format === 'png';
    if (isPngCompress) {
      const colors = el('input', { type: 'range', min: '2', max: '256', value: state.colors, oninput: (e) => { state.colors = Number(e.target.value); $('#colorsValue').textContent = state.colors + ' colors'; scheduleReprocess(300); } });
      const dither = el('input', { type: 'checkbox', id: 'dither', onchange: (e) => { state.dither = e.target.checked; scheduleReprocess(0); } }); dither.checked = state.dither;
      controls.appendChild(el('div', { class: 'control-group' }, [el('label', { text: 'Palette' }), colors, el('span', { id: 'colorsValue', class: 'val', text: state.colors + ' colors' })]));
      controls.appendChild(el('div', { class: 'control-group' }, [el('label', { class: 'check', for: 'dither' }, [dither, ' Dithering (smoother gradients)'])]));
    } else if (mode === 'compress' && state.targetKb) {
      const t = el('input', { type: 'number', min: '1', max: '20000', value: state.targetKb, id: 'targetKb', class: 'num', 'aria-label': 'Target size in KB', oninput: (e) => { state.targetKb = Math.max(1, Number(e.target.value) || 0) || state.targetKb; syncTarget(); scheduleReprocess(450); } });
      const presets = el('div', { class: 'chips-inline' });
      [20, 50, 100, 200, 500].forEach((n) => presets.appendChild(el('button', { type: 'button', class: 'chip', 'data-kb': String(n), text: n + ' KB', onclick: () => { state.targetKb = n; t.value = n; syncTarget(); scheduleReprocess(0); } })));
      queueMicrotask(syncTarget);
      controls.appendChild(el('div', { class: 'control-group' }, [el('label', { text: 'Target size' }), t, el('span', { class: 'unit', text: 'KB or less' }), presets]));
    } else if (effectiveTarget && FORMATS[effectiveTarget] && FORMATS[effectiveTarget].lossy) {
      const q = el('input', { type: 'range', min: '10', max: '100', value: state.quality, oninput: (e) => { state.quality = Number(e.target.value); $('#qualityValue').textContent = state.quality + '%'; scheduleReprocess(); } });
      controls.appendChild(el('div', { class: 'control-group' }, [el('label', { text: 'Quality' }), q, el('span', { id: 'qualityValue', class: 'val', text: state.quality + '%' })]));
    }

    // background for formats without alpha
    if (effectiveTarget && FORMATS[effectiveTarget] && !FORMATS[effectiveTarget].alpha) {
      const bg = el('input', { type: 'color', value: state.background, 'aria-label': 'Background color', oninput: (e) => { state.background = e.target.value; scheduleReprocess(300); } });
      controls.appendChild(el('div', { class: 'control-group' }, [el('label', { text: 'Transparent areas' }), bg, el('span', { class: 'hint', text: FORMATS[effectiveTarget].label + ' has no transparency — this color fills them.' })]));
    }

    // ico sizes
    if (effectiveTarget === 'ico') {
      const wrap = el('div', { class: 'preset-row' });
      [16, 32, 48, 64, 128, 256].forEach((s) => {
        const cb = el('input', { type: 'checkbox', id: 'ico' + s, onchange: (e) => { if (e.target.checked) state.icoSizes.push(s); else state.icoSizes = state.icoSizes.filter((x) => x !== s); state.icoSizes.sort((a, b) => a - b); scheduleReprocess(0); } });
        cb.checked = state.icoSizes.includes(s);
        wrap.appendChild(el('label', { class: 'check', for: 'ico' + s }, [cb, ' ' + s + '×' + s]));
      });
      controls.appendChild(el('div', { class: 'control-group' }, [el('label', { text: 'Icon sizes' }), wrap]));
    }

    if (mode !== 'base64') root.appendChild(controls);
    if (effectiveTarget && NOTES[effectiveTarget] && mode !== 'pdf') root.appendChild(el('div', { class: 'note', text: NOTES[effectiveTarget] }));
    if (cfg.note) root.appendChild(el('div', { class: 'note', text: cfg.note }));

    root.appendChild(el('div', { class: 'results-head', id: 'resultsHead', hidden: '' }, [
      el('span', { id: 'resultsSummary', class: 'summary' }),
      el('div', { class: 'actions' }, [
        el('button', { type: 'button', class: 'btn btn-secondary', id: 'clearBtn', text: 'Clear', onclick: clearResults }),
        el('button', { type: 'button', class: 'btn btn-primary', id: 'zipBtn', text: 'Download all (.zip)', onclick: downloadZip }),
      ]),
    ]));
    root.appendChild(el('div', { id: 'emptyState', class: 'empty', text: 'No files yet — drop an image above to get started.' }));
    root.appendChild(el('div', { id: 'resultsList', class: 'results' }));

    wireDropzone();
    if (state.results.length) state.results.forEach((r) => $('#resultsList').appendChild(r.row));
    renderPages();
    if (mode === 'crop') mountCrop();
    refreshHead();
  }

  function wireDropzone() {
    const dz = $('#dropZone'), input = $('#fileInput');
    ['dragenter', 'dragover'].forEach((e) => dz.addEventListener(e, (ev) => { ev.preventDefault(); dz.classList.add('dragover'); }));
    ['dragleave', 'drop'].forEach((e) => dz.addEventListener(e, (ev) => { ev.preventDefault(); dz.classList.remove('dragover'); }));
    dz.addEventListener('drop', (ev) => handleFiles(ev.dataTransfer.files));
    dz.addEventListener('click', () => input.click());
    dz.addEventListener('keydown', (ev) => { if (ev.key === 'Enter' || ev.key === ' ') { ev.preventDefault(); input.click(); } });
    input.addEventListener('change', () => { handleFiles(input.files); input.value = ''; });
    document.addEventListener('paste', (ev) => {
      const items = ev.clipboardData && ev.clipboardData.files;
      if (items && items.length) handleFiles(items);
    });
  }

  function refreshHead() {
    const head = $('#resultsHead'), empty = $('#emptyState');
    const done = state.results.filter((r) => r.blob);
    head.hidden = state.results.length === 0;
    empty.hidden = state.results.length > 0;
    const zip = $('#zipBtn'); if (zip) zip.hidden = done.length < 2;
    if (done.length) {
      const inSize = done.reduce((a, r) => a + r.inSize, 0), outSize = done.reduce((a, r) => a + r.blob.size, 0);
      const pct = inSize ? Math.round((1 - outSize / inSize) * 100) : 0;
      $('#resultsSummary').textContent = done.length + ' file' + (done.length > 1 ? 's' : '') + ' · ' + humanSize(inSize) + ' → ' + humanSize(outSize) + (pct > 0 ? ' · saved ' + pct + '%' : '');
    } else $('#resultsSummary').textContent = '';
  }

  function releaseResult(r) {
    if (r.url) URL.revokeObjectURL(r.url);
    if (r.thumb) URL.revokeObjectURL(r.thumb);
    if (r.src && r.src.url) URL.revokeObjectURL(r.src.url);
    if (r.srcs) r.srcs.forEach((s) => s.url && URL.revokeObjectURL(s.url));
  }
  function removeResult(r) {
    if (cfg.reorder || cfg.mode === 'crop') { clearResults(); return; }
    releaseResult(r);
    state.results = state.results.filter((x) => x !== r);
    r.row.remove();
    refreshHead();
  }
  function clearResults() {
    state.results.forEach(releaseResult);
    state.results = [];
    if (cfg.reorder) { state.pages = []; renderPages(); }
    if (cfg.mode === 'crop') { state.crop.src = null; state.crop.box = null; mountCrop(); }
    $('#resultsList').innerHTML = '';
    refreshHead();
  }

  async function downloadZip() {
    const done = state.results.filter((r) => r.blob);
    const entries = [];
    for (const r of done) entries.push({ name: r.name, bytes: await blobBytes(r.blob) });
    const zip = buildZip(entries);
    const a = el('a', { href: URL.createObjectURL(zip), download: (cfg.zipName || 'pixelshrink') + '.zip' });
    document.body.appendChild(a); a.click(); a.remove();
  }

  function makeRow(label) {
    const row = el('div', { class: 'result-row pending' }, [
      el('div', { class: 'thumb' }),
      el('div', { class: 'result-info' }, [el('div', { class: 'result-name', text: label }), el('div', { class: 'result-status', text: 'Working…' })]),
    ]);
    return row;
  }
  function finishRow(r) {
    const pct = r.inSize ? Math.round((1 - r.blob.size / r.inSize) * 100) : 0;
    const badge = pct > 0 ? '<span class="pill pill-good">−' + pct + '%</span>' : pct < 0 ? '<span class="pill pill-bad">+' + Math.abs(pct) + '%</span>' : '';
    r.url = URL.createObjectURL(r.blob);
    r.row.className = 'result-row done';
    r.row.innerHTML = '';
    const thumb = el('div', { class: 'thumb' });
    if (r.thumb) thumb.appendChild(el('img', { src: r.thumb, alt: '' })); else thumb.appendChild(el('span', { class: 'thumb-ext', text: r.name.split('.').pop().toUpperCase() }));
    r.row.appendChild(thumb);
    r.row.appendChild(el('div', { class: 'result-info' }, [
      el('div', { class: 'result-name', text: r.name }),
      el('div', { class: 'result-size', html: (r.meta ? r.meta + ' · ' : '') + humanSize(r.inSize) + ' → <strong>' + humanSize(r.blob.size) + '</strong> ' + badge }),
    ]));
    r.row.appendChild(el('a', { class: 'btn btn-primary', href: r.url, download: r.name, text: 'Download' }));
    r.row.appendChild(el('button', { type: 'button', class: 'row-remove', title: 'Remove', 'aria-label': 'Remove ' + r.name, html: '&times;', onclick: () => removeResult(r) }));
  }
  function failRow(row, err) {
    row.className = 'result-row error';
    const status = row.querySelector('.result-status');
    if (status) status.textContent = err.message || 'Something went wrong';
    else {
      const name = row.querySelector('.result-name');
      row.innerHTML = '';
      row.appendChild(el('div', { class: 'result-info' }, [el('div', { class: 'result-name', text: name ? name.textContent : 'File' }), el('div', { class: 'result-status', text: err.message || 'Something went wrong' })]));
    }
  }
  function markUpdating(r) {
    if (!r.row.classList.contains('done')) return;
    r.row.classList.add('updating');
    const size = r.row.querySelector('.result-size');
    if (size) size.innerHTML = '<span class="updating-text">Updating…</span>';
  }

  const targetFormat = () => (cfg.mode === 'compress' ? cfg.format : cfg.mode === 'pdf' ? 'pdf' : state.to);

  async function processResult(r) {
    const gen = (r.gen = (r.gen || 0) + 1);
    markUpdating(r);
    try {
      let out;
      if (cfg.mode === 'pdf') {
        const pages = r.srcs.map((s) => ({ canvas: buildCanvas(s, { background: state.background }) }));
        const blob = await buildPdf(pages, { pageSize: state.pageSize, orientation: state.orientation, margin: state.margin, quality: state.quality / 100 });
        out = { blob, name: (r.files.length === 1 ? baseName(r.files[0].name) : 'images') + '.pdf', meta: pages.length + ' page' + (pages.length > 1 ? 's' : '') };
      } else {
        out = await processImage(r.file, r.src);
      }
      if (gen !== r.gen) return;            // a newer setting change superseded this run
      if (r.url) URL.revokeObjectURL(r.url);
      if (r.thumb) URL.revokeObjectURL(r.thumb);
      r.blob = out.blob; r.name = out.name; r.meta = out.meta;
      r.thumb = ['png', 'jpg', 'webp'].includes(targetFormat()) ? URL.createObjectURL(r.blob) : null;
      finishRow(r);
    } catch (err) {
      if (gen === r.gen) failRow(r.row, err);
    }
    refreshHead();
  }

  function outputOptions(src) {
    const o = { rotate: state.rotate, flipH: state.flipH, flipV: state.flipV, grayscale: cfg.mode === 'grayscale' };
    if (cfg.mode === 'resize') {
      let w = parseInt(state.width, 10), h = parseInt(state.height, 10);
      if (state.percent) { w = Math.max(1, Math.round(src.width * state.percent / 100)); h = Math.max(1, Math.round(src.height * state.percent / 100)); }
      else if (w && h && state.lockAspect) { const s = Math.min(w / src.width, h / src.height); w = Math.max(1, Math.round(src.width * s)); h = Math.max(1, Math.round(src.height * s)); }
      else if (w && !h) h = Math.max(1, Math.round(src.height * w / src.width));
      else if (h && !w) w = Math.max(1, Math.round(src.width * h / src.height));
      else if (!w && !h) { w = src.width; h = src.height; }
      o.width = w; o.height = h;
    }
    if (cfg.mode === 'crop' && state.crop.box) {
      const b = state.crop.box, sp = cropSpec();
      const x = Math.max(0, Math.min(src.width - 1, Math.round(b.x))), y = Math.max(0, Math.min(src.height - 1, Math.round(b.y)));
      o.crop = { x, y, w: Math.max(1, Math.min(src.width - x, Math.round(b.w))), h: Math.max(1, Math.min(src.height - y, Math.round(b.h))) };
      o.width = sp.out ? sp.out[0] : o.crop.w; o.height = sp.out ? sp.out[1] : o.crop.h;
    }
    return o;
  }

  async function processImage(file, src) {
    const mode = cfg.mode;
    const target = mode === 'compress' ? cfg.format : state.to;
    const fmt = FORMATS[target];
    const opts = outputOptions(src);
    if (!fmt.alpha) opts.background = state.background;
    let blob, meta = '';
    if (target === 'ico') {
      const sizes = state.icoSizes.length ? state.icoSizes : [16, 32, 48];
      blob = await encodeIco(src, sizes);
      meta = sizes.map((s) => s + 'px').join(', ');
    } else {
      if (mode === 'crop' && target === 'jpg' && Number(state.crop.maxKb) > 0) {
        const kbLimit = Number(state.crop.maxKb), res = await encodeToTarget(src, opts, kbLimit * 1024);
        meta = cropMeta(res.canvas) + ' · quality ' + res.quality + '%' + (res.met ? (res.scaled ? ' · scaled down to fit ' + kbLimit + ' KB' : '') : ' · could not reach ' + kbLimit + ' KB, this is the smallest it can go');
        const sp1 = cropSpec();
        return { blob: sp1.dpi ? await setJpegDpi(res.blob, sp1.dpi) : res.blob, name: baseName(file.name) + '-cropped.jpg', meta };
      }
      if (mode === 'compress' && state.targetKb && target === 'jpg') {
        const limit = state.targetKb * 1024;
        if (file.size <= limit && /jpe?g/i.test(file.type || file.name)) {
          return { blob: file, name: baseName(file.name) + '.jpg', meta: src.width + '×' + src.height + ' · already under ' + state.targetKb + ' KB, left unchanged' };
        }
        const res = await encodeToTarget(src, opts, limit);
        meta = res.canvas.width + '×' + res.canvas.height + ' · quality ' + res.quality + '%' + (res.met ? (res.scaled ? ' · scaled down to fit' : '') : ' · could not reach ' + state.targetKb + ' KB, this is the smallest it can go');
        return { blob: res.blob, name: baseName(file.name) + '.jpg', meta };
      }
      const canvas = buildCanvas(src, opts);
      meta = mode === 'crop' ? cropMeta(canvas) : canvas.width + '×' + canvas.height;
      if (mode === 'denoise') {
        const token = (file.__dn = (file.__dn || 0) + 1);
        const ctx = canvas.getContext('2d');
        const cleaned = await denoiseImageData(ctx.getImageData(0, 0, canvas.width, canvas.height), DENOISE[state.strength] || DENOISE.medium, () => file.__dn !== token);
        ctx.putImageData(cleaned, 0, 0);
        meta += ' · ' + state.strength + ' noise reduction';
      }
      if (mode === 'compress' && target === 'png') blob = await encodeIndexedPng(canvas, state.colors, state.dither);
      else if (target === 'bmp') blob = encodeBmp(canvas);
      else if (target === 'webp') blob = await encodeWebp(canvas, state.quality / 100);
      else blob = await encodeNative(canvas, fmt.mime, fmt.lossy ? state.quality / 100 : undefined);
      if (mode === 'crop' && target === 'jpg' && cropSpec().dpi) blob = await setJpegDpi(blob, cropSpec().dpi);
    }
    return { blob, name: baseName(file.name) + (mode === 'crop' ? '-cropped' : '') + '.' + fmt.ext, meta };
  }

  /* ---------- crop: preset shapes and ID photo sizes, drag to place ---------- */
  function cropMeta(canvas) { const sp = cropSpec(); return canvas.width + '×' + canvas.height + ' px' + (sp.note ? ' · ' + sp.note : ''); }
  function fitBox(src) {
    const W = src.width, H = src.height, ratio = cropSpec().ratio;
    let w = W * 0.9, h = H * 0.9;
    if (ratio) { if (w / h > ratio) w = h * ratio; else h = w / ratio; }
    return { x: (W - w) / 2, y: (H - h) / 2, w, h };
  }
  function cropScale() { const img = $('.crop-img'); return img && state.crop.src && img.clientWidth ? img.clientWidth / state.crop.src.width : 1; }
  function positionCrop() {
    const c = state.crop, box = $('#cropBox');
    if (!box || !c.box || !c.src) return;
    const k = cropScale(), sp = cropSpec();
    box.style.left = (c.box.x * k) + 'px'; box.style.top = (c.box.y * k) + 'px';
    box.style.width = (c.box.w * k) + 'px'; box.style.height = (c.box.h * k) + 'px';
    const face = $('#cropFace'); if (face) face.hidden = !c.face;
    const info = $('#cropInfo');
    if (info) info.textContent = Math.round(c.box.w) + '×' + Math.round(c.box.h) + ' px selected' + (sp.out ? ' → saved as ' + sp.out[0] + '×' + sp.out[1] + ' px' + (sp.note ? ' (' + sp.note + ')' : '') : '');
  }
  function refitCrop() {
    const c = state.crop;
    if (!c.src) return;
    c.box = fitBox(c.src);
    positionCrop();
    scheduleReprocess(0);
  }
  // The dropdown or the custom-size fields changed: lock the new shape and redraw the box.
  function cropControlsChanged(fromSelect) {
    const custom = $('#cropCustom'); if (custom) custom.hidden = state.crop.preset !== 'custom';
    const sg = $('#cropSwapGroup'); if (sg) sg.hidden = !(CROP_ALL[state.crop.preset] && CROP_ALL[state.crop.preset].inch);
    if (state.crop.preset === 'custom' && !cropSpec().ratio) { positionCrop(); return; }
    refitCrop();
  }
  function mountCrop() {
    const panel = $('#cropPanel'), c = state.crop;
    if (!panel) return;
    if (!c.src) { panel.hidden = true; return; }
    panel.hidden = false; panel.innerHTML = '';
    const img = el('img', { class: 'crop-img', src: c.url, alt: 'Your image. Drag the box to choose what to keep.', draggable: 'false' });
    const box = el('div', { class: 'crop-box', id: 'cropBox', tabindex: '0', role: 'group', 'aria-label': 'Crop area. Drag to move it, drag a corner to resize, or use the arrow keys to nudge.' });
    ['nw', 'ne', 'sw', 'se'].forEach((h) => box.appendChild(el('span', { class: 'crop-h crop-h-' + h, 'data-h': h })));
    box.appendChild(el('div', { class: 'crop-face', id: 'cropFace', hidden: '' }));
    panel.appendChild(el('div', { class: 'crop-stage' }, [el('div', { class: 'crop-wrap', id: 'cropWrap' }, [img, box])]));
    const face = el('input', { type: 'checkbox', id: 'cropFaceChk', onchange: (e) => { c.face = e.target.checked; positionCrop(); } });
    face.checked = !!c.face;
    panel.appendChild(el('div', { class: 'crop-bar' }, [
      el('span', { class: 'crop-info', id: 'cropInfo' }),
      el('label', { class: 'check', for: 'cropFaceChk' }, [face, ' Show face guide']),
      el('button', { type: 'button', class: 'chip', id: 'cropReset', text: 'Reset crop', onclick: refitCrop }),
    ]));
    img.addEventListener('load', positionCrop);
    if (img.complete) positionCrop();

    let drag = null;
    box.addEventListener('pointerdown', (e) => {
      const h = e.target.getAttribute ? e.target.getAttribute('data-h') : null;
      drag = { mode: h || 'move', sx: e.clientX, sy: e.clientY, b: Object.assign({}, c.box), k: cropScale() };
      try { box.setPointerCapture(e.pointerId); } catch (err) { /* older browsers */ }
      e.preventDefault();
    });
    box.addEventListener('pointermove', (e) => {
      if (!drag) return;
      const W = c.src.width, H = c.src.height, b = drag.b, dx = (e.clientX - drag.sx) / drag.k, dy = (e.clientY - drag.sy) / drag.k;
      if (drag.mode === 'move') {
        c.box = { x: Math.max(0, Math.min(W - b.w, b.x + dx)), y: Math.max(0, Math.min(H - b.h, b.y + dy)), w: b.w, h: b.h };
      } else {
        const sx = drag.mode.includes('e') ? 1 : -1, sy = drag.mode.includes('s') ? 1 : -1;
        const ax = sx > 0 ? b.x : b.x + b.w, ay = sy > 0 ? b.y : b.y + b.h;       // the corner that stays put
        const px = (sx > 0 ? b.x + b.w : b.x) + dx, py = (sy > 0 ? b.y + b.h : b.y) + dy;
        const ddx = (px - ax) * sx, ddy = (py - ay) * sy;
        const roomX = sx > 0 ? W - ax : ax, roomY = sy > 0 ? H - ay : ay, MIN = Math.max(16, Math.min(W, H) * 0.03);
        const ratio = cropSpec().ratio;
        let nw, nh;
        if (ratio) {
          nw = Math.max(ddx, ddy * ratio);
          nw = Math.max(Math.min(MIN * ratio, roomX, roomY * ratio), Math.min(nw, roomX, roomY * ratio));
          nh = nw / ratio;
        } else {
          nw = Math.max(Math.min(MIN, roomX), Math.min(ddx, roomX)); nh = Math.max(Math.min(MIN, roomY), Math.min(ddy, roomY));
        }
        c.box = { x: sx > 0 ? ax : ax - nw, y: sy > 0 ? ay : ay - nh, w: nw, h: nh };
      }
      positionCrop();
      scheduleReprocess(160);
    });
    const end = () => { if (drag) { drag = null; scheduleReprocess(0); } };
    box.addEventListener('pointerup', end); box.addEventListener('pointercancel', end);
    box.addEventListener('keydown', (e) => {
      const step = (e.shiftKey ? 0.05 : 0.01), W = c.src.width, H = c.src.height;
      const d = { ArrowLeft: [-1, 0], ArrowRight: [1, 0], ArrowUp: [0, -1], ArrowDown: [0, 1] }[e.key];
      if (!d) return;
      e.preventDefault();
      c.box.x = Math.max(0, Math.min(W - c.box.w, c.box.x + d[0] * step * W));
      c.box.y = Math.max(0, Math.min(H - c.box.h, c.box.y + d[1] * step * H));
      positionCrop(); scheduleReprocess(200);
    });
  }
  window.addEventListener('resize', () => positionCrop());
  async function loadCropFile(file) {
    clearResults();
    const r = { row: makeRow(file.name), inSize: file.size, file: file, files: [file] };
    state.results.push(r); $('#resultsList').prepend(r.row); refreshHead();
    try {
      const src = await loadImage(file), c = state.crop;
      if (c.url) URL.revokeObjectURL(c.url);
      c.url = URL.createObjectURL(file); c.src = src; c.file = file;
      c.box = fitBox(src);
      r.src = src;
      mountCrop();
      await processResult(r);
    } catch (err) { failRow(r.row, err); refreshHead(); }
  }

  /* ---------- combine images into one PDF: an ordered page list ---------- */
  function renderPages() {
    const panel = $('#pagesPanel');
    if (!panel) return;
    panel.innerHTML = '';
    panel.hidden = state.pages.length === 0;
    if (!state.pages.length) return;
    const n = state.pages.length;
    panel.appendChild(el('div', { class: 'pages-head' }, [
      el('strong', { text: n + (n === 1 ? ' page' : ' pages') }),
      el('span', { class: 'hint', text: 'Use the arrows to change the order. Drop more images to add pages.' }),
      el('div', { class: 'pages-tools' }, [
        el('button', { type: 'button', class: 'chip', id: 'sortNameBtn', text: 'Sort by name', onclick: () => { state.pages.sort((a, b) => a.file.name.localeCompare(b.file.name, undefined, { numeric: true })); changedPages(); } }),
        el('button', { type: 'button', class: 'chip', id: 'reverseBtn', text: 'Reverse', onclick: () => { state.pages.reverse(); changedPages(); } }),
      ]),
    ]));
    const list = el('ol', { class: 'pages-list' });
    state.pages.forEach((pg, i) => {
      list.appendChild(el('li', { class: 'page-item', 'data-index': String(i) }, [
        el('span', { class: 'page-no', text: String(i + 1) }),
        el('img', { class: 'page-thumb', src: pg.src.url, alt: '' }),
        el('span', { class: 'page-name', text: pg.file.name }),
        el('button', { type: 'button', class: 'page-btn', 'data-act': 'up', title: 'Move up', 'aria-label': 'Move ' + pg.file.name + ' up', html: '&uarr;', disabled: i === 0 ? '' : null, onclick: () => movePage(i, -1) }),
        el('button', { type: 'button', class: 'page-btn', 'data-act': 'down', title: 'Move down', 'aria-label': 'Move ' + pg.file.name + ' down', html: '&darr;', disabled: i === n - 1 ? '' : null, onclick: () => movePage(i, 1) }),
        el('button', { type: 'button', class: 'page-btn', 'data-act': 'remove', title: 'Remove page', 'aria-label': 'Remove ' + pg.file.name, html: '&times;', onclick: () => removePage(i) }),
      ]));
    });
    panel.appendChild(list);
  }
  function movePage(i, d) {
    const j = i + d;
    if (j < 0 || j >= state.pages.length) return;
    const t = state.pages[i]; state.pages[i] = state.pages[j]; state.pages[j] = t;
    changedPages();
  }
  function removePage(i) {
    const [gone] = state.pages.splice(i, 1);
    if (gone && gone.src && gone.src.url) URL.revokeObjectURL(gone.src.url);
    changedPages();
  }
  function resetPages() {
    state.pages.forEach((pg) => pg.src && pg.src.url && URL.revokeObjectURL(pg.src.url));
    state.pages = [];
  }
  // Keeps the single PDF result in step with the page list.
  function changedPages() {
    renderPages();
    let r = state.results[0];
    if (!state.pages.length) {
      if (r) { r.srcs = []; releaseResult(r); r.row.remove(); state.results = []; }
      refreshHead();
      return;
    }
    if (!r) {
      r = { row: makeRow('Building PDF…'), inSize: 0, files: [], srcs: [] };
      state.results = [r];
      $('#resultsList').prepend(r.row);
    }
    r.files = state.pages.map((pg) => pg.file);
    r.srcs = state.pages.map((pg) => pg.src);
    r.inSize = r.files.reduce((a, f) => a + f.size, 0);
    scheduleReprocess(150);
    refreshHead();
  }
  async function addPages(files) {
    for (const f of files) {
      try { state.pages.push({ file: f, src: await loadImage(f) }); }
      catch (err) { /* skip a file the browser cannot read */ }
    }
    changedPages();
  }

  async function handleFiles(fileList) {
    const files = Array.from(fileList).filter((f) => f.type.startsWith('image/') || /\.(png|jpe?g|webp|gif|bmp|avif|svg|ico)$/i.test(f.name));
    if (!files.length) return;
    refreshHead();

    if (cfg.mode === 'base64') { for (const f of files) await doBase64(f); return; }

    if (cfg.mode === 'crop') { await loadCropFile(files[0]); return; }

    if (cfg.reorder) { await addPages(files); return; }

    if (cfg.mode === 'pdf' && state.combine) {
      const r = { row: makeRow(files.length + ' image' + (files.length > 1 ? 's' : '') + ' → PDF'), inSize: files.reduce((a, f) => a + f.size, 0), files: files };
      state.results.push(r); $('#resultsList').prepend(r.row); refreshHead();
      try {
        r.srcs = [];
        for (const f of files) r.srcs.push(await loadImage(f));
        await processResult(r);
      } catch (err) { failRow(r.row, err); refreshHead(); }
      return;
    }

    for (const file of files) {
      const r = { row: makeRow(file.name), inSize: file.size, file: file, files: [file] };
      state.results.push(r); $('#resultsList').prepend(r.row); refreshHead();
      try {
        const src = await loadImage(file);
        if (cfg.mode === 'pdf') r.srcs = [src]; else r.src = src;
        await processResult(r);
      } catch (err) { failRow(r.row, err); refreshHead(); }
    }
  }

  async function doBase64(file) {
    const r = { row: makeRow(file.name), inSize: file.size };
    state.results.push(r); $('#resultsList').prepend(r.row); refreshHead();
    try {
      const dataUrl = await new Promise((res, rej) => { const fr = new FileReader(); fr.onload = () => res(fr.result); fr.onerror = () => rej(new Error('Could not read file')); fr.readAsDataURL(file); });
      r.row.className = 'result-row done b64';
      r.row.innerHTML = '';
      const ta = el('textarea', { class: 'b64', readonly: '', rows: '4' }); ta.value = dataUrl;
      const copy = (text, btn) => () => { navigator.clipboard.writeText(text).then(() => { const t = btn.textContent; btn.textContent = 'Copied!'; setTimeout(() => (btn.textContent = t), 1200); }); };
      const b1 = el('button', { type: 'button', class: 'btn btn-primary', text: 'Copy data URI' }); b1.addEventListener('click', copy(dataUrl, b1));
      const b2 = el('button', { type: 'button', class: 'btn btn-secondary', text: 'Copy <img> tag' }); b2.addEventListener('click', copy('<img src="' + dataUrl + '" alt="">', b2));
      const b3 = el('button', { type: 'button', class: 'btn btn-secondary', text: 'Copy CSS' }); b3.addEventListener('click', copy('background-image: url("' + dataUrl + '");', b3));
      const b4 = el('button', { type: 'button', class: 'btn btn-secondary', text: 'Copy raw Base64' }); b4.addEventListener('click', copy(dataUrl.split(',')[1], b4));
      r.row.appendChild(el('div', { class: 'result-info wide' }, [
        el('div', { class: 'result-name', text: file.name }),
        el('div', { class: 'result-size', text: humanSize(file.size) + ' → ' + humanSize(dataUrl.length) + ' as text (' + Math.round((dataUrl.length / file.size - 1) * 100) + '% larger, as Base64 always is)' }),
        ta,
        el('div', { class: 'btn-row' }, [b1, b2, b3, b4]),
      ]));
      r.blob = new Blob([dataUrl], { type: 'text/plain' }); r.name = baseName(file.name) + '.base64.txt';
    } catch (err) { failRow(r.row, err); }
    refreshHead();
  }

  render();
})();
