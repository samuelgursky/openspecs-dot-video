# Manufacturer manual and firmware follow-up

Catalog release `2026-11-28-ed29c1b2`. This review follows the 58 fields left unresolved in the previous 548-field audit. Across 16 cameras, manufacturer documentation confirmed 8 existing values and supported 8 replacements. Evidence remains incomplete for 42 original claims, including 20 whose value was withdrawn. The three withdrawals from the earlier review are outside these counts.

A revised description can document a supported operating condition while the original specification remains open. Counts cover the full CineMath records. OpenSpecs publishes the compact catalog.

| Camera | Verified | Corrected | Unresolved | Withdrawn |
| --- | ---: | ---: | ---: | ---: |
| Blackmagic Design Pocket Cinema Camera 4K | 1 | 1 | 0 | 4 |
| Blackmagic Design Pocket Cinema Camera 6K G2 | 0 | 2 | 0 | 1 |
| Blackmagic Design Pocket Cinema Camera 6K Pro | 0 | 2 | 0 | 1 |
| Blackmagic Design URSA Cine Immersive | 0 | 0 | 1 | 0 |
| Blackmagic Design URSA Mini Pro 12K | 0 | 1 | 3 | 4 |
| Canon EOS C100 Mark II | 0 | 0 | 2 | 0 |
| Canon EOS C700 GS PL | 0 | 0 | 1 | 0 |
| Fujifilm GFX100 II | 0 | 0 | 1 | 0 |
| Kinefinity MAVO Edge 8K | 0 | 0 | 0 | 1 |
| Kinefinity MAVO | 0 | 0 | 1 | 0 |
| Panasonic LUMIX GH5 (DC-GH5) | 6 | 1 | 7 | 3 |
| Panasonic LUMIX GH5 II (DC-GH5M2) | 0 | 0 | 0 | 1 |
| Panasonic LUMIX GH5S (DC-GH5S) | 1 | 0 | 3 | 3 |
| Panasonic LUMIX GH6 (DC-GH6) | 0 | 0 | 0 | 2 |
| Sony BURANO | 0 | 0 | 1 | 0 |
| Sony FX6 | 0 | 1 | 2 | 0 |

## Reading the results

| Camera | Topic | Manufacturer reference |
| --- | --- | --- |
| Sony FX6 | Sony supports V90 SDXC or VPG400 CFexpress Type A for XAVC-I 1080 Class100 at 100/120 fps. At 150–240 fps in the listed modes, it guarantees only VPG400 CFexpress Type A. | [FX6 operating instructions, pp. 32, 34](<https://www.sony.com/electronics/support/res/manuals/5024/c3bfbc891ee0f149e46d142754fd6aa7/50244581M.pdf>) |
| Panasonic LUMIX GH5 (DC-GH5) | Panasonic’s comparison lists multi-aspect sensor support for the GH5S and marks it absent for the original GH5. | [2018 comparison, Multi Aspect row](<https://blogs.panasonic.com.au/consumer/flagship-mirrorless-camera-trinity-compare-gh5s-vs-gh5-vs-g9/>) |
| Sony BURANO | Sony specifies timing relative to reference video. The timecode encoding remains open. | [BURANO operating instructions, pp. 116–117](<https://www.sony.jp/ls-camera/reference/pdf/MPC-2610_OM_5056098061.pdf>) |
| Blackmagic Design URSA Cine Immersive | The Immersive guide identifies two XLR inputs. Their pin count remains open. | [Immersive guide, p. 17](<https://documents.blackmagicdesign.com/UserManuals/BlackmagicURSACineImmersiveGuide.pdf>) |
| Kinefinity MAVO Edge 8K | The archived firmware note describes a beta codec. The file wrapper for that mode remains open. | [Archived KineOS 7.1, §2 and beta notices](<https://web.archive.org/web/20221129002729/https://www.kinefinity.com/en/firmware-kineos7-1/>) |
| Panasonic LUMIX GH5 (DC-GH5) | The recording manual distinguishes UHD and Cinema 4K. Panasonic’s comparison table leaves the HDMI-only Cinema 4K maximum at 50/60p open. | [GH5 operating manual, pp. 188–190, 239](<https://eww.pavc.panasonic.co.jp/dscoi/DC-GH5/EG_EC_EF_EB/DC-GH5_DVQP1121ZD_full_eng.pdf>) · [Panasonic comparison, HDMI Output row](<https://help.na.panasonic.com/answers/model-comparison-dc-gh5m2-dc-gh5-dc-gh5s-dc-gh6-dc-bgh1/>) |
| Blackmagic Design Pocket Cinema Camera 6K Pro | Blackmagic identifies card types and the recording formats for which it recommends them. | [Pocket operating manual, pp. 8–11](<https://documents.blackmagicdesign.com/UserManuals/BlackmagicPocketCinemaCamera6KManual.pdf>) |

Results from the original audit are recorded in the [548-field review](field-review-2026-11-27.md).
