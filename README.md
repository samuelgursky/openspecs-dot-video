# OpenSpecs.Video camera dataset

Specs for 149 cinema and mirrorless cameras from 13 manufacturers: sensor size and photosites, every recording mode with its resolution, codec,
bit depth, top frame rate and data rate, plus timecode, Netflix approval and the manufacturer documents each camera was checked against.

Browse it at **[openspecs.video](https://www.openspecs.video)**.

## Files

| File | What it holds |
|---|---|
| `cameras.json` | Every camera in one file, with the release header. |
| `cameras/<id>.json` | One camera per file, with the same header. The id matches the page URL: `sony_fx3` → openspecs.video/cameras/sony_fx3. |
| `SCHEMA.md` | Every field, its unit, and what `null` means. |

CineMath reads the release from the [GitHub catalog](https://raw.githubusercontent.com/samuelgursky/openspecs-dot-video/main/cameras.json). An individual record is available at `https://raw.githubusercontent.com/samuelgursky/openspecs-dot-video/main/cameras/<id>.json`. Open a [camera request or specification correction](https://github.com/samuelgursky/openspecs-dot-video/issues) with the model, recording configuration and manufacturer reference.

Each file starts with a header: `release` (export date + source commit), `format` (bumped only when a field is renamed or removed), `license` and `attribution`.

## Licence and credit

The data is licensed under [Creative Commons Attribution 4.0 International](https://creativecommons.org/licenses/by/4.0/) (CC BY 4.0); see
`LICENSE`. You can use it for anything, including commercial work, as long as you give credit. Please use this line, with the link, wherever
the data appears (an app's about screen, a page footer, a table caption):

> Camera data: [OpenSpecs.Video](https://www.openspecs.video), CC BY 4.0

If you changed the data, say so: "Camera data adapted from OpenSpecs.Video, CC BY 4.0".

## Where the figures come from

Only from the manufacturer: operation manuals, firmware release notes, help guides and official spec pages, in that order of trust. Netflix
approval comes from Netflix's camera list. Retailers, reviews, forums and encyclopedias are never used. Each camera's `sources` lists the
documents behind it, with the date each was read. A figure no manufacturer document supports is `null`, never estimated.

This is the camera database of [CineMath](https://www.cinemath.app), the calculator app for filmmakers; the app uses the same figures.

## Corrections

Open an issue with the **Spec correction** template: the camera, the figure, the correct value, and the manufacturer document (with page) that
says so. Corrections are checked against the source and land in the next release; nothing changes without a manufacturer document. You can also
email support@cinemath.app.

Please don't send pull requests that edit the JSON: the files are generated, and a fix has to go into the source records first.

## Releases

The data is regenerated from the source records whenever a verified fix lands. Each commit here is one release; `release` in the header
names it.
