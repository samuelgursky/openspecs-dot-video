# Fields

Format 1. Units are in the field names or listed here. `null` always means "the manufacturer doesn't publish it" or "not recorded", never zero.

## Header (every file)

| Field | Type | Meaning |
|---|---|---|
| `name` | string | `"OpenSpecs.Video camera dataset"` |
| `format` | integer | Bumped only when a field is renamed or removed. |
| `release` | string | `<exportedAt>-<sourceCommit>`, the release id. |
| `exportedAt` | date | Day the data was exported (YYYY-MM-DD). |
| `sourceCommit` | string | Commit of the source records this release was built from. |
| `license`, `licenseUrl`, `attribution` | string | CC BY 4.0, and the credit line to use. |
| `count`, `cameras` | `cameras.json` only | Number of cameras, and the list. |
| `camera` | `cameras/<id>.json` only | The one camera. |

## Camera

| Field | Type | Meaning |
|---|---|---|
| `id` | string | Stable id, also the page slug. |
| `manufacturer`, `model`, `name` | string | `name` is the full model name. |
| `type` | string \| null | `digital_cinema`, `digital_cinema_ptz`, `mirrorless`, `mirrorless_hybrid`, `immersive_stereoscopic`. |
| `releaseYear` | integer \| null | |
| `status` | string \| null | Product status, free text as recorded ("current", "discontinued", "production ended (Canon Japan)"). Wording varies between cameras; match on keywords, not exact values. |
| `sensor` | object | See below. |
| `maxFps` | number \| null | The highest `maxFps` across the camera's modes. |
| `slowAndQuick` | array \| null | Slow & Quick formats recorded outside the mode list (Sony): `codec`, `resolution`, `range` (manufacturer's wording), `note`. |
| `netflixApproved` | boolean \| null | On Netflix's approved camera list when last checked. |
| `lastVerified` | date \| null | Last time the record was checked against its sources. |
| `sources` | array | Manufacturer documents first, then Netflix, then other primary sources; at most 12. Each: `title`, `publisher`, `url`, `accessed` (date \| null), `archived` (true when `url` is an archive.org copy). |
| `timecode` | object \| null | `tcIn`, `tcOut`, `genlock` (boolean \| null), `clockDrift` (manufacturer's figure as worded, string \| null). Null when not recorded. |
| `url` | string | The camera's page on openspecs.video. |
| `modes` | array | Recording modes, see below. |

### `sensor`

| Field | Type | Meaning |
|---|---|---|
| `format` | string \| null | The manufacturer's format name ("Full Frame", "Super 35"). |
| `widthMm`, `heightMm`, `diagonalMm` | number \| null | Sensor dimensions in mm. |
| `photosites` | [width, height] \| null | Photosite count in pixels; either side may be null. |
| `pixelPitchUm` | number \| null | Photosite pitch in µm. |
| `readout` | string \| null | Shutter readout, free text as recorded ("rolling shutter", "Global Shutter", or a note that the manufacturer doesn't publish it). Wording varies between cameras; match on keywords, not exact values. |

### `modes[]`

One entry per recording mode, as the manufacturer lists it.

| Field | Type | Meaning |
|---|---|---|
| `mode` | string \| null | The mode's name. |
| `width`, `height` | integer \| null | Recorded resolution in pixels. |
| `areaMm` | [width, height] \| null | Sensor area the mode reads, in mm. |
| `aspect` | string \| null | Aspect ratio as written. |
| `codec` | string \| null | |
| `bitDepth` | integer \| null | |
| `chroma` | string \| null | e.g. "4:2:2". |
| `maxFps` | number \| null | The mode's top capture rate. For ARRI modes with Sensor Overdrive this is the Overdrive ceiling; see `fpsByMedia`. |
| `fpsByMedia` | array \| null | ARRI: top rate without Overdrive per recording medium, `[{media, max}]`. |
| `overdriveFpsByMedia` | array \| null | ARRI: top rate with Sensor Overdrive per medium. |
| `slowQuick` | boolean | A Slow & Quick row (Panasonic "S&Q"): its listed rates are capture rates, so `rates` is null. |
| `sqMaxFps` | number \| null | Top rate of the mode's own Slow & Quick block (Sony). |
| `rates` | number[] \| null | Selectable project/base frame rates, ascending. |
| `mbps` | [min, max] \| null | Lowest and highest data rate in Mb/s the manufacturer lists for the mode across quality settings and frame rates. **Not** the rate at any one frame rate. |
| `mbpsByFps` | object \| null | Data rate in Mb/s keyed by frame rate (`"23.976"`, `"24"`; Canon writes `"23.98"`). A value is an array when the manufacturer offers several bit rates at one frame rate. A key can be a slash list (`"29.97/25/24/23.98"`) that shares one rate. |
| `mbpsScalesWithFps` | boolean \| null | The data rate scales with frame rate. |
| `licensed` | boolean | The mode needs a licence or upgrade at its base rates. |
| `licenses` | string[] \| null | The licences it always needs. |
| `highSpeedLicenseAboveFps` | number \| null | Rates above this need a high-speed licence (ARRI); null when none applies. |
