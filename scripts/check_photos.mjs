#!/usr/bin/env node
import { spawnSync } from 'node:child_process';
import { createHash } from 'node:crypto';
import { readFileSync, readdirSync } from 'node:fs';
import { resolve } from 'node:path';
import { pathToFileURL } from 'node:url';
import { parseArgs } from 'node:util';

const catalogURL = 'https://raw.githubusercontent.com/samuelgursky/openspecs-dot-video/main/cameras.json';
const reviews = JSON.parse(readFileSync(new URL('./photo-backdrop-reviews.json', import.meta.url)));
const idPattern = /^[a-z0-9]+(?:[_-][a-z0-9]+)*$/;
const maxAssetBytes = 8 * 1024 * 1024;
const maxPixels = 4 * 1024 * 1024;

function requireCheck(condition, message) {
  if (!condition) throw new Error(message);
}

function record(value) {
  return value !== null && typeof value === 'object' && !Array.isArray(value);
}

function text(value) {
  return typeof value === 'string' && value.trim().length > 0 && value === value.trim();
}

function httpsURL(value) {
  if (!text(value)) return false;
  try {
    const url = new URL(value);
    return url.protocol === 'https:' && !!url.hostname && !url.username && !url.password;
  } catch {
    return false;
  }
}

export function checkRegistry(catalog, manifest) {
  requireCheck(
    catalog?.format === 1 &&
      Array.isArray(catalog.cameras) &&
      catalog.count > 0 &&
      catalog.count === catalog.cameras.length,
    'Invalid compact camera catalog/count',
  );
  const catalogIds = new Set();
  for (const camera of catalog.cameras) {
    requireCheck(
      typeof camera?.id === 'string' && idPattern.test(camera.id) && !catalogIds.has(camera.id),
      'Invalid or duplicate catalog camera ID',
    );
    catalogIds.add(camera.id);
  }
  requireCheck(manifest?.format === 1 && record(manifest.photos), 'Invalid photo manifest format');
  const entries = Object.entries(manifest.photos);
  requireCheck(entries.length === manifest.count, 'Photo manifest count mismatch');
  const missing = [...catalogIds].filter((id) => !Object.hasOwn(manifest.photos, id));
  requireCheck(!missing.length, `Missing catalog photo(s): ${missing.join(', ')}`);
  const seen = new Map();
  for (const [id, p] of entries) {
    requireCheck(
      idPattern.test(id) && record(p) && p.path === `/camera-photos/${id}.webp`,
      `${id}: invalid photo path`,
    );
    requireCheck(
      text(p.credit) && httpsURL(p.source) && httpsURL(p.src),
      `${id}: missing or invalid source/credit`,
    );
    requireCheck(p.caption === undefined || text(p.caption), `${id}: invalid caption`);
    requireCheck(
      (p.license === undefined && p.licenseUrl === undefined) || (text(p.license) && httpsURL(p.licenseUrl)),
      `${id}: license needs a name and HTTPS link`,
    );
    if (
      [p.source, p.src].some((u) =>
        /(?:^|\.)(?:wikimedia\.org|creativecommons\.org)$/.test(new URL(u).hostname),
      )
    ) {
      requireCheck(text(p.license) && httpsURL(p.licenseUrl), `${id}: missing public-license attribution`);
    }
    requireCheck(['transparent', 'white'].includes(p.background), `${id}: invalid background declaration`);
    requireCheck(
      typeof p.sha256 === 'string' && /^[a-f0-9]{64}$/.test(p.sha256),
      `${id}: invalid photo SHA-256`,
    );
    requireCheck(!seen.has(p.sha256), `${id}: duplicates the file credited to ${seen.get(p.sha256)}`);
    seen.set(p.sha256, id);
  }
  return entries.map(([id]) => id).filter((id) => !catalogIds.has(id));
}

// Limit decoder allocation using the actual encoded frame size, including extended WebP files.
function inspectWebP(bytes) {
  requireCheck(
    bytes.length >= 25 &&
      bytes.length <= maxAssetBytes &&
      bytes.toString('ascii', 0, 4) === 'RIFF' &&
      bytes.toString('ascii', 8, 12) === 'WEBP' &&
      bytes.readUInt32LE(4) === bytes.length - 8,
    'Invalid WebP container size/signature',
  );
  let frame, canvas;
  for (let pos = 12; pos < bytes.length; ) {
    requireCheck(pos + 8 <= bytes.length, 'Truncated WebP chunk');
    const tag = bytes.toString('ascii', pos, pos + 4);
    const size = bytes.readUInt32LE(pos + 4);
    const start = pos + 8;
    pos = start + size + (size & 1);
    requireCheck(pos <= bytes.length, 'Truncated WebP payload');
    requireCheck(tag !== 'ANIM' && tag !== 'ANMF', 'Animated WebP cannot be a camera photograph');
    if (tag === 'VP8X') {
      requireCheck(size === 10 && !canvas, 'Invalid WebP extended header');
      canvas = [bytes.readUIntLE(start + 4, 3) + 1, bytes.readUIntLE(start + 7, 3) + 1];
    }
    if (tag === 'VP8 ' || tag === 'VP8L') {
      requireCheck(!frame, 'Multiple WebP image frames');
      if (tag === 'VP8 ') {
        requireCheck(size >= 10, 'Incomplete VP8 frame');
        frame = [bytes.readUInt16LE(start + 6) & 0x3fff, bytes.readUInt16LE(start + 8) & 0x3fff];
      } else {
        requireCheck(size >= 5 && bytes[start] === 0x2f, 'Invalid lossless WebP frame');
        const dimensions = bytes.readUInt32LE(start + 1);
        frame = [(dimensions & 0x3fff) + 1, ((dimensions >>> 14) & 0x3fff) + 1];
      }
    }
  }
  requireCheck(
    frame &&
      frame[0] >= 32 &&
      frame[1] >= 32 &&
      frame[0] * frame[1] <= maxPixels &&
      (!canvas || (canvas[0] === frame[0] && canvas[1] === frame[1])),
    'Invalid/oversized WebP dimensions',
  );
  return frame;
}

function decode(bytes, width, height) {
  const result = spawnSync('dwebp', ['-quiet', '-pam', '-o', '-', '--', '-'], {
    input: bytes,
    maxBuffer: width * height * 4 + 8192,
    timeout: 10000,
  });
  if (result.error) throw new Error(`dwebp: ${result.error.message} (install libwebp tools)`);
  requireCheck(result.status === 0, `dwebp decode failed: ${result.stderr.toString().trim()}`);
  const end = result.stdout.indexOf('ENDHDR\n');
  const header = result.stdout.toString('ascii', 0, end + 7);
  const depth = Number(/^DEPTH ([34])$/m.exec(header)?.[1]);
  requireCheck(
    end > 0 &&
      header.startsWith('P7\n') &&
      header.includes(`WIDTH ${width}\nHEIGHT ${height}\n`) &&
      header.includes('MAXVAL 255\n') &&
      [3, 4].includes(depth),
    'Unexpected decoder output',
  );
  const pixels = result.stdout.subarray(end + 7);
  return { width, height, depth, pixels };
}

function pixelEvidence({ width, height, depth, pixels }) {
  const total = width * height;
  const backdrop = new Uint8Array(total);
  const queue = new Int32Array(total);
  let tail = 0,
    clear = 0,
    edge = 0,
    edgeBackdrop = 0,
    subject = 0,
    nonOpaque = 0;
  const corners = [0, 0, 0, 0],
    cornerBackdrop = [0, 0, 0, 0];
  for (let y = 0; y < height; y++) {
    for (let x = 0; x < width; x++) {
      const i = y * width + x,
        offset = i * depth;
      const r = pixels[offset],
        g = pixels[offset + 1],
        b = pixels[offset + 2],
        a = depth === 4 ? pixels[offset + 3] : 255;
      const low = Math.min(r, g, b),
        high = Math.max(r, g, b);
      const isClear = a <= 24;
      const isBackdrop = isClear || (a >= 225 && low >= 232 && high - low <= 18);
      if (isBackdrop) {
        backdrop[i] = isClear ? 2 : 1;
        if (x === 0 || y === 0 || x === width - 1 || y === height - 1) {
          queue[tail++] = i;
          clear += isClear;
          backdrop[i] = 0;
        }
      }
      if (a < 255) nonOpaque++;
      if (a >= 210 && low < 199) subject++;
      const dx = Math.min(x, width - 1 - x) / width,
        dy = Math.min(y, height - 1 - y) / height;
      if (dx < 0.025 || dy < 0.025) {
        edge++;
        if (isBackdrop) edgeBackdrop++;
      }
      if (dx < 0.09 && dy < 0.09) {
        const corner = Number(x > width / 2) + 2 * Number(y > height / 2);
        corners[corner]++;
        if (isBackdrop) cornerBackdrop[corner]++;
      }
    }
  }
  // Only exterior-connected background counts: a hole inside the camera is not a cutout.
  function visit(i) {
    if (!backdrop[i]) return;
    clear += Number(backdrop[i] === 2);
    backdrop[i] = 0;
    queue[tail++] = i;
  }
  for (let head = 0; head < tail; head++) {
    const i = queue[head],
      x = i % width;
    if (i >= width) visit(i - width);
    if (i + width < total) visit(i + width);
    if (x > 0) visit(i - 1);
    if (x + 1 < width) visit(i + 1);
  }
  return {
    exterior: tail / total,
    alpha: clear / total,
    subject: subject / total,
    nonOpaque,
    edge: edgeBackdrop / edge,
    corners: corners.filter((sum, i) => cornerBackdrop[i] / sum > 0.65).length,
  };
}

// A white card reveals an off-white rectangle even when a photo has a neutral studio backdrop.
// Assess complete edges and their ends so a silver camera body or a small contact shadow can
// reach the edge without counting as a continuous studio wall or floor.
export function checkPhotoSurface({ width, height, pixels, depth }) {
  function hasStudioEdge(length, start, stride) {
    const endLength = Math.ceil(length / 8);
    let grey = 0;
    let first = 0;
    let last = 0;
    for (let i = 0; i < length; i++) {
      const offset = depth * (start + i * stride);
      const alpha = depth === 4 ? pixels[offset + 3] / 255 : 1;
      const r = pixels[offset],
        g = pixels[offset + 1],
        b = pixels[offset + 2];
      const low = Math.round(255 + (Math.min(r, g, b) - 255) * alpha);
      const high = Math.round(255 + (Math.max(r, g, b) - 255) * alpha);
      if (low < 180 || low > 251 || high - low > 12) continue;
      grey++;
      if (i < endLength) first++;
      if (i >= length - endLength) last++;
    }
    return grey / length >= 0.5 && Math.max(first, last) / endLength >= 0.7;
  }

  if (
    hasStudioEdge(width, 0, 1) ||
    hasStudioEdge(width, width * (height - 1), 1) ||
    hasStudioEdge(height, 0, width) ||
    hasStudioEdge(height, width - 1, width)
  ) {
    throw new Error('A grey studio backdrop meets the image edge and leaves a seam on white');
  }
}

export function checkPhoto(id, photo, bytes, decodeImage = decode) {
  const hash = createHash('sha256').update(bytes).digest('hex');
  requireCheck(hash === photo.sha256, 'Image bytes differ from the reviewed SHA-256');
  const [width, height] = inspectWebP(bytes);
  const decoded = decodeImage(bytes, width, height);
  requireCheck(
    decoded?.width === width &&
      decoded.height === height &&
      [3, 4].includes(decoded.depth) &&
      ArrayBuffer.isView(decoded.pixels) &&
      decoded.pixels.BYTES_PER_ELEMENT === 1 &&
      decoded.pixels.byteLength === width * height * decoded.depth,
    'Invalid decoded photo dimensions or byte length',
  );
  const e = pixelEvidence(decoded);
  requireCheck(e.subject >= 0.012, 'No substantial visible camera subject');
  if (photo.background === 'transparent') {
    requireCheck(
      e.alpha >= 0.015,
      'Transparent background needs substantive exterior-connected clear pixels',
    );
  } else {
    requireCheck(!e.nonOpaque, 'White-background declaration expects an opaque image');
  }
  if (e.edge < 0.5 || e.corners < 2 || e.exterior < 0.05) {
    const review = reviews[id];
    requireCheck(
      review?.sha256 === hash &&
        review.background === photo.background &&
        review.source === photo.source &&
        review.src === photo.src &&
        review.credit === photo.credit,
      `Backdrop needs visual review (exterior ${(e.exterior * 100).toFixed(1)}%, perimeter ${(e.edge * 100).toFixed(1)}%, ${e.corners}/4 corners)`,
    );
  }
  checkPhotoSurface(decoded);
}

async function download(url, limit, expectedType) {
  const response = await fetch(url, { signal: AbortSignal.timeout(25000) });
  requireCheck(response.ok, `HTTP ${response.status} at ${url}`);
  if (expectedType) {
    requireCheck(
      response.headers.get('content-type')?.split(';')[0].trim() === expectedType,
      `Wrong content type at ${url}`,
    );
  }
  const chunks = [];
  let size = 0;
  for await (const chunk of response.body) {
    size += chunk.length;
    requireCheck(size <= limit, `File too large: ${url}`);
    chunks.push(chunk);
  }
  return Buffer.concat(chunks);
}

export async function run({ catalog, workspace, site, decodeImage }) {
  requireCheck(Boolean(site) !== Boolean(workspace), 'Select one of --site URL or --workspace PATH');
  const data = JSON.parse(
    /^https?:\/\//.test(catalog) ? await download(catalog, 32 * 1024 * 1024) : readFileSync(catalog),
  );
  let manifest;
  if (site) {
    const base = new URL(site);
    requireCheck(
      base.protocol === 'https:' ||
        (base.protocol === 'http:' && ['localhost', '127.0.0.1', '[::1]'].includes(base.hostname)),
      'Remote site requires HTTPS',
    );
    manifest = JSON.parse(
      await download(new URL('/api/camera-photos', base), 1024 * 1024, 'application/json'),
    );
  } else {
    const raw = JSON.parse(readFileSync(resolve(workspace, 'src/data/camera-photos.json')));
    const photos = Object.fromEntries(
      Object.entries(raw).map(([id, v]) => [id, { ...v, path: `/camera-photos/${id}.webp` }]),
    );
    manifest = { format: 1, count: Object.keys(photos).length, photos };
    const files = readdirSync(resolve(workspace, 'public/camera-photos'), { withFileTypes: true });
    for (const f of files)
      requireCheck(
        f.isFile() && f.name.endsWith('.webp') && Object.hasOwn(photos, f.name.slice(0, -5)),
        `Unregistered asset: ${f.name}`,
      );
  }
  const extra = checkRegistry(data, manifest);
  const entries = Object.entries(manifest.photos);
  const failures = [];
  async function verify([id, p]) {
    try {
      const bytes = site
        ? await download(new URL(p.path, site), maxAssetBytes, 'image/webp')
        : readFileSync(resolve(workspace, 'public', p.path.slice(1)));
      checkPhoto(id, p, bytes, decodeImage);
    } catch (error) {
      failures.push(`${id}: ${error.message}`);
    }
  }
  for (let i = 0; i < entries.length; i += 6) await Promise.all(entries.slice(i, i + 6).map(verify));
  requireCheck(!failures.length, failures.sort().join('\n'));
  if (extra.length)
    console.log(`Also verified ${extra.length} prepared camera photo(s): ${extra.join(', ')}`);
  console.log(`Verified ${entries.length} decoded, attributed photos for ${data.count} reviewed cameras`);
}

if (process.argv[1] && import.meta.url === pathToFileURL(resolve(process.argv[1])).href) {
  try {
    const { values } = parseArgs({
      options: {
        catalog: { type: 'string', default: catalogURL },
        workspace: { type: 'string' },
        site: { type: 'string' },
      },
    });
    await run(values);
  } catch (error) {
    console.error(error.message);
    process.exitCode = 1;
  }
}
