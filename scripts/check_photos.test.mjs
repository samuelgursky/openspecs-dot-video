import assert from 'node:assert/strict';
import { spawnSync } from 'node:child_process';
import { createHash } from 'node:crypto';
import { mkdtempSync, mkdirSync, rmSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import test from 'node:test';
import { checkPhoto, checkRegistry, run } from './check_photos.mjs';

function fixture(rgba) {
  const width = 64,
    height = 64;
  const header = Buffer.from(
    `P7\nWIDTH ${width}\nHEIGHT ${height}\nDEPTH 4\nMAXVAL 255\nTUPLTYPE RGB_ALPHA\nENDHDR\n`,
  );
  const pixels = Buffer.alloc(width * height * 4);
  for (let y = 0; y < height; y++)
    for (let x = 0; x < width; x++) {
      pixels.set(rgba(x, y), 4 * (y * width + x));
    }
  const result = spawnSync('cwebp', ['-quiet', '-lossless', '-o', '-', '--', '-'], {
    input: Buffer.concat([header, pixels]),
  });
  assert.ifError(result.error);
  assert.equal(result.status, 0, result.stderr.toString());
  return result.stdout;
}

const subject = [30, 30, 34, 255],
  white = [255, 255, 255, 255],
  clear = [0, 0, 0, 0];
const inside = (x, y) => x >= 15 && x < 49 && y >= 16 && y < 48;
const digest = (bytes) => createHash('sha256').update(bytes).digest('hex');
const whitePhoto = fixture((x, y) => (inside(x, y) ? subject : white));
const cutout = fixture((x, y) => (inside(x, y) ? subject : clear));
const id = 'canon_sample';
const credit = {
  credit: 'Canon',
  source: 'https://example.com/camera',
  src: 'https://example.com/photo.png',
};
const photo = (bytes, background) => ({
  ...credit,
  background,
  sha256: digest(bytes),
  path: `/camera-photos/${id}.webp`,
});
const catalog = { format: 1, count: 1, cameras: [{ id }] };
const manifest = (p) => ({ format: 1, count: 1, photos: { [id]: p } });

test('decodes isolated transparent and white photos', () => {
  checkPhoto(id, photo(whitePhoto, 'white'), whitePhoto);
  checkPhoto(id, photo(cutout, 'transparent'), cutout);
});

test('rejects a dark or colored backdrop, fake alpha, internal clear holes and blank photos', () => {
  const scene = fixture((x, y) => (inside(x, y) ? subject : [42, 65, 90, 255]));
  assert.throws(() => checkPhoto(id, photo(scene, 'white'), scene), /Backdrop needs visual review/);
  for (const fake of [
    fixture((x, y) => (x === 0 && y === 0 ? clear : subject)),
    fixture((x, y) => (inside(x, y) ? clear : subject)),
    fixture((x, y) => (inside(x, y) ? subject : [200, 200, 200, 254])),
  ])
    assert.throws(() => checkPhoto(id, photo(fake, 'transparent'), fake), /substantive exterior-connected/);
  const empty = fixture(() => white);
  assert.throws(() => checkPhoto(id, photo(empty, 'white'), empty), /No substantial visible camera/);
  assert.throws(() => checkPhoto(id, photo(cutout, 'white'), cutout), /opaque image/);
});

test('rejects a neutral studio floor and a uniform off-white matte on a white card', () => {
  for (const backdrop of [(_x, y) => 255 - Math.floor(y / 3), () => 250]) {
    const bytes = fixture((x, y) => {
      const grey = backdrop(x, y);
      return inside(x, y) ? subject : [grey, grey, grey, 255];
    });
    assert.throws(() => checkPhoto(id, photo(bytes, 'white'), bytes), /seam on white/);
  }
});

test('allows a bounded contact shadow, a silver subject at the edge and neutral transparent pixels', () => {
  for (const region of [(x, y) => x > 16 && x < 48 && y > 54, (x) => x > 12 && x < 51]) {
    const bytes = fixture((x, y) => {
      if (inside(x, y)) return subject;
      return region(x, y) ? [235, 235, 235, 255] : white;
    });
    checkPhoto(id, photo(bytes, 'white'), bytes);
  }
  const bytes = fixture((x, y) => (inside(x, y) ? subject : [230, 230, 230, 4]));
  checkPhoto(id, photo(bytes, 'transparent'), bytes);
});

test('detects incomplete or substituted bytes and binds tight crops to reviewed bytes', () => {
  const truncated = cutout.subarray(0, -8);
  assert.throws(() => checkPhoto(id, photo(cutout, 'transparent'), truncated), /SHA-256/);
  assert.throws(() => checkPhoto(id, photo(truncated, 'transparent'), truncated), /WebP container/);
  const changed = fixture((x, y) => (x < 3 && y < 30 ? clear : subject));
  assert.throws(
    () => checkPhoto('panasonic_lumix_bs1h', photo(changed, 'transparent'), changed),
    /needs visual review/,
  );
});

test('requires complete catalog coverage, credits, exact paths, and licenses for licensed photos', () => {
  const p = photo(whitePhoto, 'white');
  assert.deepEqual(checkRegistry(catalog, manifest(p)), []);
  assert.throws(() => checkRegistry(catalog, { format: 1, count: 0, photos: {} }), /Missing catalog/);
  assert.throws(
    () => checkRegistry({ ...catalog, count: 2, cameras: [{ id }, { id }] }, manifest(p)),
    /duplicate/,
  );
  for (const bad of [
    { credit: '  ' },
    { source: 'javascript:void(0)' },
    { license: 'CC BY 4.0' },
    { source: 'https://commons.wikimedia.org/wiki/File:Sample' },
    { path: '/camera-photos/../other.webp' },
  ]) {
    assert.throws(() => checkRegistry(catalog, manifest({ ...p, ...bad })));
  }
  const extra = { ...photo(cutout, 'transparent'), path: '/camera-photos/upcoming.webp' };
  assert.deepEqual(checkRegistry(catalog, { format: 1, count: 2, photos: { [id]: p, upcoming: extra } }), [
    'upcoming',
  ]);
  assert.throws(
    () =>
      checkRegistry(catalog, {
        format: 1,
        count: 2,
        photos: { [id]: p, upcoming: { ...extra, sha256: p.sha256 } },
      }),
    /duplicates/,
  );
});

test('checks the local release directory for stale unregistered and missing assets', async () => {
  const dir = mkdtempSync(join(tmpdir(), 'openspecs-photo-test-'));
  try {
    mkdirSync(join(dir, 'src/data'), { recursive: true });
    const assetDir = join(dir, 'public/camera-photos');
    mkdirSync(assetDir, { recursive: true });
    const file = join(dir, 'catalog.json');
    writeFileSync(file, JSON.stringify(catalog));
    writeFileSync(
      join(dir, 'src/data/camera-photos.json'),
      JSON.stringify({ [id]: photo(whitePhoto, 'white') }),
    );
    await assert.rejects(run({ workspace: dir, catalog: file }), /ENOENT/);
    writeFileSync(join(assetDir, id + '.webp'), whitePhoto);
    await run({ workspace: dir, catalog: file });
    writeFileSync(join(assetDir, 'typo.webp'), cutout);
    await assert.rejects(run({ workspace: dir, catalog: file }), /Unregistered asset/);
  } finally {
    rmSync(dir, { recursive: true, force: true });
  }
});

test('checks the remote manifest, MIME type and each served image against its digest', async (t) => {
  const root = 'https://openspecs.example';
  const file = mkdtempSync(join(tmpdir(), 'openspecs-photo-live-'));
  const catalogPath = join(file, 'catalog.json');
  writeFileSync(catalogPath, JSON.stringify(catalog));
  const p = photo(whitePhoto, 'white');
  const assets = new Map([
    [root + '/api/camera-photos', () => Response.json(manifest(p))],
    [root + p.path, () => new Response(whitePhoto, { headers: { 'Content-Type': 'image/webp' } })],
  ]);
  t.mock.method(globalThis, 'fetch', async (input) => {
    const responder = assets.get(String(input));
    return responder ? responder() : new Response(null, { status: 404 });
  });
  try {
    await run({ site: root, catalog: catalogPath });
    assets.set(root + p.path, () => new Response(cutout, { headers: { 'Content-Type': 'image/webp' } }));
    await assert.rejects(run({ site: root, catalog: catalogPath }), /SHA-256/);
    assets.set(root + p.path, () => Response.json({ error: 'not a camera' }));
    await assert.rejects(run({ site: root, catalog: catalogPath }), /Wrong content type/);
    assets.delete(root + p.path);
    await assert.rejects(run({ site: root, catalog: catalogPath }), /HTTP 404/);
  } finally {
    rmSync(file, { recursive: true, force: true });
  }
});

test('expects the same frame geometry, complete byte buffer and visible subject from alternative decoders', () => {
  const pixels = new Uint8ClampedArray(64 * 64 * 4);
  const p = photo(whitePhoto, 'white');
  assert.throws(
    () => checkPhoto(id, p, whitePhoto, () => ({ width: 12, height: 12, depth: 4, pixels })),
    /decoded photo/,
  );
  assert.throws(
    () =>
      checkPhoto(id, p, whitePhoto, () => ({
        width: 64,
        height: 64,
        depth: 4,
        pixels: pixels.subarray(0, 30),
      })),
    /decoded photo/,
  );
  assert.throws(
    () => checkPhoto(id, p, whitePhoto, () => ({ width: 64, height: 64, depth: 4, pixels })),
    /No substantial visible/,
  );
});
