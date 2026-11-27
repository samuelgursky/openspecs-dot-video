# Manufacturer citation review

OpenSpecs release `2026-11-27-fcb41a1e` includes the results of a field-level review covering 548 previously flagged fields across 34 cameras. Counts cover the full camera records. The compact public catalog includes a selection of those fields.

| Outcome | Fields |
| --- | ---: |
| Verified at the cited location | 456 |
| Corrected from manufacturer evidence | 31 |
| Value withdrawn | 3 |
| Evidence still incomplete | 58 |

## Notes for catalog users

| Camera | Topic | Review outcome | Manufacturer reference |
| --- | --- | --- | --- |
| Blackmagic Pocket Cinema Camera 4K | Apple ProRes RAW. The listed codec alone does not establish its file wrapper or the camera’s sensor mosaic. | Evidence still incomplete | [Manufacturer document](<https://www.blackmagicdesign.com/products/blackmagicpocketcinemacamera/techspecs/W-CIN-12>) · [Manufacturer document](<https://www.blackmagicdesign.com/media/release/20250910-02>) |
| Blackmagic Pocket Cinema Camera 4K | Blackmagic RAW. Blackmagic describes partial in-camera demosaicing in its RAW encoding process. | Corrected from manufacturer evidence | [Manufacturer document](<https://www.blackmagicdesign.com/products/blackmagicraw>) |
| Blackmagic URSA Mini Pro 12K | Timecode signal or transport. The manual covers wired timecode and Bluetooth camera control. Wireless timecode synchronization remains unverified. | Evidence still incomplete | [Manufacturer document, pp. 59, 128–133](<https://documents.blackmagicdesign.com/UserManuals/BlackmagicURSAMiniManual.pdf>) |
| Kinefinity MAVO Edge 8K | Recording codec and wrapper. The original MAVO Edge KineOS 7.1 announcement identifies a test recording mode. Current firmware availability and the wrapper require separate evidence. | Corrected from manufacturer evidence, Evidence still incomplete | [Manufacturer document](<https://web.archive.org/web/20221129002729/https://www.kinefinity.com/en/firmware-kineos7-1/>) |
| Panasonic LUMIX DC-GH5 | Recording gamut. The name of a log curve alone does not establish the recording gamut. | Value withdrawn | [Manufacturer document](<https://help.na.panasonic.com/answers/how-to-activate-v-log-l-dmw-sfu1gu-dc-gh5/>) |
| Panasonic LUMIX DC-GH5 | Sensor readout time. A documented shutter type or capture frame rate does not specify sensor scan time in milliseconds. | Evidence still incomplete | [Manufacturer document](<https://news.panasonic.com/jp/press/jn170125-4>) |
| Panasonic LUMIX DC-GH5 | Variable frame rate audio. On the GH5, Panasonic documents silent recording when capture and recording-quality rates differ. | Value withdrawn | [Manufacturer document, pp. 177](<https://eww.pavc.panasonic.co.jp/dscoi/DC-GH5/EG_EC_EF_EB/DC-GH5_DVQP1121ZD_full_eng.pdf>) |
| Panasonic LUMIX DC-GH5S | Physical photosite pitch. A pitch estimated from image dimensions alone needs a documented mapping between output pixels and photosites. | Value withdrawn | [Manufacturer document](<https://help.na.panasonic.com/answers/features-and-specifications-lumix-g-series-dc-gh5s/>) |
| Panasonic LUMIX DC-GH5S | Total sensor raster. A published still-image resolution does not establish the full photosite array. | Evidence still incomplete | [Manufacturer document](<https://help.na.panasonic.com/answers/features-and-specifications-lumix-g-series-dc-gh5s/>) |
| Sony BURANO (MPC-2610) | Timecode signal or transport. Sony documents separate timecode and reference connections. The connector descriptions leave the timecode encoding open. | Evidence still incomplete | [Manufacturer document, pp. 7, 116](<https://www.sony.jp/ls-camera/reference/pdf/MPC-2610_OM_5056098061.pdf>) |
| Sony FX6 (ILME-FX6V) | Timecode signal or transport. Sony documents external timecode lock over BNC. The cited section leaves the specific electrical encoding open. | Evidence still incomplete | [Manufacturer document, pp. 135](<https://www.sony.com/electronics/support/res/manuals/5024/c3bfbc891ee0f149e46d142754fd6aa7/50244581M.pdf>) |

The GH6 and GH7 also withdraw physical pixel pitch and native photosite dimensions. Both still list 5776 × 4336 as a large 4:3 still image. Those companion changes are outside the 548-field totals. [GH6 technical specifications](https://panasonic.jp/dc/products/DC-GH6/spec.html) · [GH7 technical specifications](https://help.na.panasonic.com/answers/features-and-specifications-lumix-g-series-model-dc-gh7/)

## Results by camera

| Camera | Verified | Corrected | Withdrawn | Unresolved |
| --- | ---: | ---: | ---: | ---: |
| ARRI ALEXA 35 | 2 | 0 | 0 | 0 |
| ARRI ALEXA Mini | 1 | 0 | 0 | 0 |
| ARRI ALEXA SXT | 1 | 0 | 0 | 0 |
| Blackmagic Pocket Cinema Camera 4K | 5 | 1 | 0 | 6 |
| Blackmagic Pocket Cinema Camera 6K | 2 | 0 | 0 | 0 |
| Blackmagic Pocket Cinema Camera 6K G2 | 8 | 0 | 0 | 3 |
| Blackmagic Pocket Cinema Camera 6K Pro | 2 | 0 | 0 | 3 |
| Blackmagic URSA Broadcast G2 | 9 | 0 | 0 | 0 |
| Blackmagic URSA Cine 12K LF | 1 | 0 | 0 | 0 |
| Blackmagic URSA Cine Immersive | 2 | 0 | 0 | 1 |
| Blackmagic URSA Mini Pro 12K | 4 | 1 | 0 | 8 |
| Canon EOS C100 Mark II | 1 | 0 | 0 | 2 |
| Canon EOS C300 | 5 | 0 | 0 | 0 |
| Canon EOS C300 Mark III | 1 | 0 | 0 | 0 |
| Canon EOS C400 | 0 | 1 | 0 | 0 |
| Canon EOS C500 | 1 | 0 | 0 | 0 |
| Canon EOS C70 4K Digital Cinema Camera | 1 | 0 | 0 | 0 |
| Canon EOS C700 FF | 1 | 0 | 0 | 0 |
| Canon EOS C700 GS PL | 0 | 0 | 0 | 1 |
| Canon EOS C80 | 2 | 0 | 0 | 0 |
| FUJIFILM GFX100 II | 1 | 1 | 0 | 1 |
| Kinefinity MAVO (6K S35) | 0 | 0 | 0 | 1 |
| Kinefinity MAVO Edge 8K | 4 | 2 | 0 | 1 |
| Kinefinity TERRA 6K | 2 | 0 | 0 | 0 |
| Panasonic LUMIX DC-GH5 | 102 | 10 | 2 | 17 |
| Panasonic LUMIX DC-GH5M2 | 121 | 9 | 0 | 1 |
| Panasonic LUMIX DC-GH5S | 115 | 2 | 1 | 7 |
| Panasonic LUMIX DC-GH6 | 56 | 2 | 0 | 2 |
| Panasonic LUMIX DC-GH7 | 0 | 1 | 0 | 0 |
| Sony BURANO (MPC-2610) | 0 | 0 | 0 | 1 |
| Sony F65 CineAlta | 0 | 1 | 0 | 0 |
| Sony FX3 | 4 | 0 | 0 | 0 |
| Sony FX6 (ILME-FX6V) | 1 | 0 | 0 | 3 |
| Sony FX9 | 1 | 0 | 0 | 0 |

## Manufacturer locations for public catalog values

These rows link reviewed values in the compact catalog to a manufacturer table, manual page or named section.

| Camera | Parameter | Catalog value | Manufacturer location |
| --- | --- | --- | --- |
| Canon EOS C300 | Effective photosite height (px) | 2160 | [PDF p. 10, EOS C300 Specifications, Imaging Sensor table, Effective Pixels / Total Pixels / Sensor Size rows](<https://downloads.canon.com/cinemaeos/eos-c300-brochure-011113.pdf>) · [PDF p. 3, §2 The Photosite Sampling Lattice, Figure 2](<https://downloads.canon.com/CDLC/EOS_C300_RGB_Resolution_Considerations_in_New_CMOS_Sensor_12-19-2011.pdf>) |
| Canon EOS C300 | Effective photosite width (px) | 3840 | [PDF p. 10, EOS C300 Specifications, Imaging Sensor table, Effective Pixels / Total Pixels / Sensor Size rows](<https://downloads.canon.com/cinemaeos/eos-c300-brochure-011113.pdf>) · [PDF p. 3, §2 The Photosite Sampling Lattice, Figure 2](<https://downloads.canon.com/CDLC/EOS_C300_RGB_Resolution_Considerations_in_New_CMOS_Sensor_12-19-2011.pdf>) |
| Canon EOS C300 | Photosite pitch (µm) | 6.4 | [PDF p. 10, EOS C300 Specifications, Imaging Sensor table, Effective Pixels / Total Pixels / Sensor Size rows](<https://downloads.canon.com/cinemaeos/eos-c300-brochure-011113.pdf>) · [PDF p. 2, Technology, Canon Super 35mm CMOS Sensor](<https://downloads.canon.com/nw/brochures/pdf/camera/brochures/canon-cinemaeos-c300c300pl-product-page.pdf>) |
| Panasonic LUMIX DC-GH5 | Hybrid Log Gamma transfer curve | HLG | [Photo Style / Hybrid Log Gamma](<https://help.na.panasonic.com/answers/features-and-specifications-lumix-g-series-dc-gh5/>) |
| Panasonic LUMIX DC-GH5 | Log curve | V-Log L | [Photo Style / V-Log L, upgrade key footnote](<https://help.na.panasonic.com/answers/features-and-specifications-lumix-g-series-dc-gh5/>) |
| Panasonic LUMIX DC-GH5 | Sensor diagonal (mm, calculated from the published width and height) | 21.64 | [Image Sensor / Image Sensor Size, 4:3](<https://help.na.panasonic.com/answers/features-and-specifications-lumix-g-series-dc-gh5/>) |
| Panasonic LUMIX DC-GH5M2 | Gamut | V-Gamut | [p. 397, Recording Log Video / V-Log L curve characteristics](<https://eww.pavc.panasonic.co.jp/dscoi/DC-GH5M2/pdf/DC-GH5M2_DVQP2461_full_eng.pdf>) · [Pre-installed V-Log L / V-Log L View Assist, V-Gamut characteristics](<https://www.panasonic.com/au/consumer/lumix-cameras-video-cameras/lumix-g-cameras-learn/article/gh5m2-video-recording-features.html>) |
| Panasonic LUMIX DC-GH5M2 | Hybrid Log Gamma transfer curve | HLG | [Photo Style / Hybrid Log Gamma](<https://help.na.panasonic.com/answers/features-and-specifications-lumix-s-series-model-dc-gh5m2/>) |
| Panasonic LUMIX DC-GH5S | Genlock | No | [DC-GH5S column, IN/OUT, Genlock IN (shared dash across four GH cameras)](<https://help.na.panasonic.com/answers/model-comparison-dc-gh5m2-dc-gh5-dc-gh5s-dc-gh6-dc-bgh1/>) · [pp. 60–61, Synchronizing the time code with an external device](<https://help.na.panasonic.com/wp-content/uploads/2023/02/DCGH5S_DVQX1356ZA_ENG.pdf>) |
| Panasonic LUMIX DC-GH5S | Hybrid Log Gamma transfer curve | HLG | [pp. 189–190, (Hybrid Log Gamma), HDR motion picture recording](<https://eww.pavc.panasonic.co.jp/dscoi/DC-GH5S/E_/DC-GH5S_DVQP1442ZE_full_eng.pdf>) |
| Panasonic LUMIX DC-GH5S | Log curve | V-Log L | [Launch announcement, V-LogL paragraph on recording and 12-stop dynamic range](<https://na.panasonic.ca/news/panasonic-canada-announces-new-lumix-dc-gh5s>) |
| Panasonic LUMIX DC-GH5S | Sensor diagonal (mm, calculated from the published width and height) | 21.64 | [TYPE, Image sensor size, 4:3 aspect ratio](<https://www.panasonic.com/nz/support/product-archives/product-archives-consumer/cameras-camcorders/lumix-g-mirrorless-dslm-cameras/dc-gh5s.html>) |
| Panasonic LUMIX DC-GH5S | Sensor format | Micro Four Thirds / Four Thirds-type | [仕様・スペック, レンズマウント and 撮像素子 rows](<https://panasonic.jp/dc/products/DC-GH5S/spec.html>) |
| Panasonic LUMIX DC-GH5S | Sensor height (mm) | 13 | [TYPE, Image sensor size, 4:3 aspect ratio](<https://www.panasonic.com/nz/support/product-archives/product-archives-consumer/cameras-camcorders/lumix-g-mirrorless-dslm-cameras/dc-gh5s.html>) |
| Panasonic LUMIX DC-GH5S | Timecode in | Yes | [DC-GH5S Specifications, TC IN/OUT, supplied BNC/flash socket connection](<https://help.na.panasonic.com/answers/features-and-specifications-lumix-g-series-dc-gh5s/>) |
| Panasonic LUMIX DC-GH5S | Timecode out | Yes | [DC-GH5S Specifications, TC IN/OUT, supplied BNC/flash socket connection](<https://help.na.panasonic.com/answers/features-and-specifications-lumix-g-series-dc-gh5s/>) |
| Panasonic LUMIX DC-GH5S | V-Log L transfer curve | V-Log L | [Launch announcement, V-LogL paragraph on recording and 12-stop dynamic range](<https://na.panasonic.ca/news/panasonic-canada-announces-new-lumix-dc-gh5s>) |
| Panasonic LUMIX DC-GH6 | Sensor height (mm) | 13 | [Image Sensor, Type row, sensor dimensions](<https://help.na.panasonic.com/answers/specifications-sheet-for-lumix-g-series-dc-gh6>) |
