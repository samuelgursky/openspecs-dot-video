# Fields

Format 1. Units are in the field names or listed here. `null` always means "the manufacturer doesn't publish it" or "not recorded", never zero.

The [parameter glossary](parameters.json) assigns stable identifiers to catalog fields and manufacturer-specific features. The [manufacturer vocabulary](parameter-values.json) maps exact field values to stable terms within the named manufacturer. Identical words in another field or another maker’s records do not inherit the tag. Paths are relative to a camera. `[]` identifies an array element. A tag describes the field or mode where it occurs. Keep any media, firmware, licence and capture conditions with that value. Missing values carry no capability claim.

## Header (every camera file)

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
| `colorScience` | object \| null | Log curve, gamut, selectable gammas and the options per recording codec; see below. Null when the camera has none recorded. |
| `maxFps` | number \| null | The highest `maxFps` across the camera's modes. |
| `slowAndQuick` | array \| null | Slow & Quick formats recorded outside the mode list (Sony): `codec`, `resolution`, `range` (manufacturer's wording), `note`. |
| `netflixApproved` | boolean \| null | On Netflix's approved camera list when last checked. |
| `lastVerified` | date \| null | Last time the record was checked against its sources. |
| `sources` | array | Manufacturer documents first, then Netflix, then other primary sources; at most 12. Each: `title`, `publisher`, `url`, `accessed` (date \| null), `archived` (true when `url` is an archive.org copy). |
| `timecode` | object \| null | `tcIn`, `tcOut`, `genlock` (boolean \| null), `clockDrift` (manufacturer's figure as worded, string \| null). Null when not recorded. Optional `genlockRequirement` names a required accessory or operating condition. |
| `url` | string | The camera's page on openspecs.video. |
| `modes` | array | Recording modes, see below. |

### `sensor`

| Field | Type | Meaning |
|---|---|---|
| `format` | string \| null | The manufacturer's format name ("Full Frame", "Super 35"). |
| `widthMm`, `heightMm`, `diagonalMm` | number \| null | Sensor dimensions in mm. |
| `photosites` | [width, height] \| null | Documented sensor photosite grid. Either axis may be unknown. |
| `stillImagePx`, `videoImagePx` | optional [width, height] | Documented full-size still or maximum recorded video raster, in pixels. Image processing can change these dimensions relative to the sensor grid. |
| `dimensionsCalculated`, `pixelPitchCalculated` | optional boolean | A true value marks dimensions or pitch calculated from documented inputs. |
| `pixelPitchUm` | number \| null | Photosite pitch in µm. |
| `readout` | string \| null | Shutter readout, free text as recorded ("rolling shutter", "Global Shutter", or a note that the manufacturer doesn't publish it). Wording varies between cameras; match on keywords, not exact values. |

### `colorScience`

| Field | Type | Meaning |
|---|---|---|
| `logCurve` | string \| null | The camera's primary log curve ("LogC4", "S-Log3"). |
| `gamut` | string \| null | The gamut paired with the log curve. |
| `nativeColorSpace` | string \| null | Only when the manufacturer names a native or recording colour space; a default menu choice is not one. |
| `pipeline` | string \| null | Named processing pipeline or colour science generation ("ARRI REVEAL", "IPP2"). |
| `encodings` | array | Every selectable gamma × gamut pairing, in the manufacturer's wording. Each: `id`, `label`, `kind` (`raw`, `log`, `sdr`, `hdr_hlg`, `hdr_pq`, `picture_profile`, `look`), `gamma`, `gamut`, `firmware` (version that added it, or null). |
| `byCodec` | array | One entry per recording codec, matching `modes[].codec`: `codec`, `raw` (true when no gamma is baked in and the colour space is chosen at decode), `options` (encoding labels the codec can carry, or null when the manufacturer does not say), `restrictions` (limits as worded, e.g. bit-depth requirements, or null). |
| `luts` | object \| null | `inCameraLooks`, `userImport`, `baked` (a LUT or look can be burned into the recording), `monitoringOnly` (boolean \| null each), `formats` (e.g. ".cube"). |

### `modes[]`

Each row describes an acquisition or camera-output option. Its codec, recorded dimensions, rates and conditions apply together. An external recorder, license or particular medium may be required.

| Field | Type | Meaning |
|---|---|---|
| `mode` | string \| null | The mode's name. |
| `width`, `height` | integer \| null | Recorded resolution in pixels. |
| `areaMm` | [width, height] \| null | Sensor area the mode reads, in mm. |
| `aspect` | string \| null | Aspect ratio as written. |
| `codec` | string \| null | |
| `bitDepth` | integer \| null | |
| `bitDepthByFps` | optional object | Bit depth keyed by the frame rate to which it applies. |
| `codecProfilesByFps` | optional object | Each named codec profile maps to the frame rates documented for it. |
| `firmwareIntroduced` | optional string | Firmware version that introduced this recording option. |
| `captureCondition` | optional string | Operating restrictions, including burst recording, sensor scan, external capture or accessory requirements. |
| `chroma` | string \| null | e.g. "4:2:2". |
| `maxFps` | number \| null | The mode's top capture rate, or null when only playback timing is documented. For ARRI modes with Sensor Overdrive this is the Overdrive ceiling; see `fpsByMedia`. |
| `fpsByMedia` | array \| null | ARRI: top rate without Overdrive per recording medium, `[{media, max}]`. |
| `overdriveFpsByMedia` | array \| null | ARRI: top rate with Sensor Overdrive per medium. |
| `slowQuick` | boolean | A Slow & Quick acquisition mode. The project rate list is present when the source record explicitly specifies playback timebases. |
| `sqMaxFps` | number \| null | Top rate of the mode's own Slow & Quick block (Sony). |
| `rates` | number[] \| null | Selectable project/base frame rates, ascending. |
| `mbps` | [min, max] \| null | Data-rate bounds for this mode and its recorded conditions, in decimal Mb/s. A range can reflect multiple qualities or capture speeds. |
| `mbpsBasisFps` | optional number | Capture speed for the quoted value or range. Use `mbpsByFps` when separate rates are available. |
| `mbpsListedFrameRatesOnly` | optional boolean | When true, throughput is established only at the individual capture speeds in `mbpsByFps`. |
| `mbpsByFps` | object \| null | Data rate in Mb/s keyed by frame rate (`"23.976"`, `"24"`; Canon writes `"23.98"`). A value is an array when the manufacturer offers several bit rates at one frame rate. A key can be a slash list (`"29.97/25/24/23.98"`) that shares one rate. |
| `mediaByFpsMbps` | optional object | Required recording medium, keyed first by frame rate and then by bitrate in Mb/s. |
| `bitrateConditions` | optional array | Manufacturer table entries with a `condition` and `mbps`. A row can also identify a `codec`, exact `frameRate`, `frameRole`, or named `frameGroup`. Read those qualifiers together. A group such as “60p” retains the reference label used in the document. |
| `mbpsScalesWithFps` | boolean \| null | The data rate scales with frame rate. |
| `licensed` | boolean | The mode needs a licence or upgrade at its base rates. |
| `licenses` | string[] \| null | The licences it always needs. |
| `highSpeedLicenseAboveFps` | number \| null | Rates above this need a high-speed licence (ARRI); null when none applies. |

A mode may carry `recordingLabel` when the documented recording configuration has a name and its sensor readout name is unknown. `offSpeed: true` identifies retimed capture. Its selectable playback timebases come from separately documented project rates. Licensed configurations include their licence and operating conditions.

Optional mode fields include `container`, `captureRates` (fps), and `bitrateSettingsMbps` (discrete options). `fpsByMedia` retains each medium’s maximum. The optional camera-level `videoRecording` object lists camera-wide container, codecs and maximum bitrate separately from per-mode claims.
