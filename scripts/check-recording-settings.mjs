import assert from 'node:assert/strict';
import { readFileSync, writeFileSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import { parseArgs } from 'node:util';
import { bitrateBounds, recordingCells, recordingSettings } from './recording-settings.mjs';

const empty = { rates: null, mbpsByFps: null, mbps: null, bitDepth: null };
const settings = additions => recordingSettings({ ...empty, ...additions });
const pairs = rows => rows.map(({ frame, bitrate }) => [frame, bitrate]);
assert.deepEqual(pairs(settings({ rates: [23.976, 24, 50], mbpsByFps: { '23.98': [100, 50], '50': 200 } })),
  [['50', 200], ['23.98', 100], ['23.98', 50], ['24', null]]);
assert.deepEqual(pairs(settings({ rates: [25], mbps: [80, 240], mbpsBasisFps: 30 })), [['30', null], ['25', null]]);
assert.equal(settings({ mbps: [80, 240], mbpsBasisFps: 30 })[0].rateLabel, '80–240');
assert.deepEqual(pairs(settings({ rates: [25, 50], bitrateSettingsMbps: [360, 720] })),
  [['25', null], ['50', null], [null, 360], [null, 720]]);
const capture = settings({ offSpeed: true, rates: [25], captureRates: [100, 120], mbpsByFps: { '100': 150 } });
assert.deepEqual(capture.map(r => [r.scope, r.fps, r.bitrate]), [['Capture', 100, 150], ['Capture', 120, null], ['Playback', 25, null]]);
const qualified = settings({ rates: [25, 50], mbpsByFps: { '4:2:2 50/25': 150, '50i': 80, '100-120 slow_fast': [240, 250], 'MP4 (HEVC) YCC420 10 bit': 35 } });
assert.deepEqual(qualified.filter(x => x.chroma === '4:2:2').map(x => x.fps), [50, 25]);
assert.equal(qualified.find(x => x.frame === '50i').scope, 'Interlaced');
assert.deepEqual(pairs(qualified.filter(x => x.frameGroup === '100–120 fps')), [[null, 240], [null, 250]]);
assert.equal(qualified.find(x => x.bitrate === 35).chroma, '4:2:0');
assert.deepEqual(pairs(settings({ rates: [23.976, 25], mbpsByFps: { all_published_progressive_rates: 50 } })),
  [['23.976', 50], ['25', 50]]);
const bands = settings({ maxFps: 40, rates: [25], bitrateConditions: [{ condition: 'high', frameGroup: '30 < FR <= 60', mbps: 230 }] });
assert.ok(bands.some(r => r.frame === null && r.frameGroup === '30 < FR <= 60' && r.bitrate === 230));
assert.deepEqual(pairs(bands.filter(r => r.frame === '25')), [['25', null]]);
const profiles = settings({ rates: [24, 50], codecProfilesByFps: { HQ: [24], LT: [50] }, bitDepthByFps: { '24': 12, '50': 10 } });
assert.deepEqual(profiles.map(r => [r.fps, r.codec, r.depth]), [[24, 'HQ', 12], [50, 'LT', 10]]);
const lapse = settings({ rates: [25, 30], captureCondition: '25 and 30 fps are playback rates. Acquisition timing depends on the interval.' });
assert.ok(lapse.every(r => r.scope === 'Playback'));
assert.deepEqual(recordingCells({ codec: null }, { ...profiles[0] }).codec, 'HQ');
assert.equal(bitrateBounds({ mbps: [null, null] }), null);
assert.equal(bitrateBounds({ mbps: [null, 400] }), 'Up to 400');
assert.equal(bitrateBounds({ mbps: [50, null] }), 'From 50');
assert.deepEqual(pairs(settings({ maxFps: 120, mbps: [50, 400] })), [[null, null]]);

function auditCatalog(catalog, reportPath) {
  assert.equal(catalog.count, catalog.cameras.length, 'Catalog count must agree with its camera list');
  assert.ok(catalog.count > 0 && catalog.release, 'Missing reviewed camera release');
  const flags = [];
  const perCamera = {};
  let modesWithMissingFields = 0;
  const totals = { cameras: catalog.cameras.length, modes: 0, settings: 0, settingsWithExactBitrate: 0, modesWithOnlyModeWideBitrate: 0 };
  const missing = {};
  const settingsWithMissing = {};
  const sourceModesWithAffectedSettings = {};
  for (const camera of catalog.cameras) {
    assert.ok(!Object.hasOwn(perCamera, camera.id), `Duplicate camera ID ${camera.id}`);
    const counts = { modes: camera.modes.length, settings: 0 };
    perCamera[camera.id] = counts;
    for (const [index, mode] of camera.modes.entries()) {
      const where = `${camera.id} mode ${index + 1}`;
      const rows = recordingSettings(mode);
      assert.ok(rows.length, where);
      totals.modes++;
      totals.settings += rows.length;
      counts.settings += rows.length;
      totals.settingsWithExactBitrate += rows.filter(r => r.bitrate != null).length;
      const exact = rows.some(r => r.bitrate != null || r.rateLabel != null);
      if (!exact && bitrateBounds(mode)) totals.modesWithOnlyModeWideBitrate++;
      const represented = new Set(rows.map(r => r.fps));
      for (const fps of [...mode.rates ?? [], ...mode.captureRates ?? []]) {
        assert.ok(represented.has(fps === 23.98 ? 23.976 : fps), `${where} lost ${fps} fps`);
      }
      for (const value of [...Object.values(mode.mbpsByFps ?? {}).flat(), ...mode.bitrateSettingsMbps ?? [], ...(mode.bitrateConditions ?? []).map(x => x.mbps)]) {
        assert.ok(rows.some(r => r.bitrate === value), `${where} lost ${value} Mb/s`);
      }
      for (const option of mode.bitrateConditions ?? []) {
        assert.ok(rows.some(r => r.bitrate === option.mbps && r.qualifier === option.condition &&
          (option.frameRate == null || r.fps === option.frameRate) &&
          (!option.frameGroup || r.frameGroup === option.frameGroup) &&
          (!option.codec || r.codec === option.codec)), `${where} lost qualified bitrate ${option.condition}`);
      }
      for (const [fps, options] of Object.entries(mode.mediaByFpsMbps ?? {})) {
        for (const [bitrate, media] of Object.entries(options)) assert.ok(rows.some(r => r.fps === Number(fps) &&
          r.bitrate === Number(bitrate) && r.qualifier === `${media} required`), `${where} lost a media requirement`);
      }
      const cells = rows.map(row => recordingCells(mode, row));
      const affected = new Set(cells.flatMap(row => row.missing));
      for (const field of affected) sourceModesWithAffectedSettings[field] = (sourceModesWithAffectedSettings[field] ?? 0) + 1;
      for (const row of cells) for (const field of row.missing) settingsWithMissing[field] = (settingsWithMissing[field] ?? 0) + 1;
      // A source-mode gap means no rendered setting contains an explicit value for the field.
      const fields = [...affected].filter(field => field !== 'dataRateAtFrameRate' && cells.every(row => row.missing.includes(field)));
      if (fields.length) modesWithMissingFields++;
      for (const key of fields) missing[key] = (missing[key] ?? 0) + 1;
      if (affected.size) {
        const settingsWithUnlistedFields = Object.fromEntries([...affected].map(field => [field, cells.filter(row => row.missing.includes(field)).length]));
        flags.push({ camera: camera.id, publicModeIndex: index, name: mode.recordingLabel ?? mode.mode, missingThroughoutMode: fields, settingsWithUnlistedFields });
      }
    }
  }
  const summary = { release: catalog.release, ...totals, modesWithMissingFields, missing, settingsWithMissing, sourceModesWithAffectedSettings };
  console.log(JSON.stringify(summary));
  if (reportPath) writeFileSync(reportPath, JSON.stringify({ ...summary, perCamera, flags }, null, 2) + '\n');
}

const { values, positionals } = parseArgs({
  options: { catalog: { type: 'string' }, report: { type: 'string' } }, allowPositionals: true,
});
const catalogPath = values.catalog ?? positionals[0] ?? fileURLToPath(new URL('../cameras.json', import.meta.url));
const catalog = JSON.parse(readFileSync(catalogPath, 'utf8'));
auditCatalog(catalog, values.report ?? positionals[1]);
