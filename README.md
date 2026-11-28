# OpenSpecs.Video camera dataset

The catalog covers cinema and mirrorless camera sensors, recording modes, timecode, Netflix approval and manufacturer references. The release header gives the current camera total in the `count` field. [Live catalog](https://raw.githubusercontent.com/samuelgursky/openspecs-dot-video/main/cameras.json).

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

Use the manufacturer's operation manual, firmware notes, help guide or specification sheet for technical claims. Netflix approval comes from Netflix's camera list. Each camera lists its source documents. New and changed specifications require evidence for the specific value and recording configuration. The historical field audit flags missing or overly broad citations for review. Where the schema supports a calculated value, the evidence record identifies its inputs and calculation.

This is the camera database of [CineMath](https://www.cinemath.app), the calculator app for filmmakers; the app uses the same figures.

## Corrections

Open an issue with the **Spec correction** template: the camera, the figure, the correct value, and the manufacturer document (with page) that
says so. Corrections are checked against the source and land in the next release; nothing changes without a manufacturer document. You can also
email support@cinemath.app.

Please don't send pull requests that edit the JSON: the files are generated, and a fix has to go into the source records first.

## Releases

The data is regenerated from the source records whenever a verified fix lands. The `release` header identifies a camera data release. Changes to the QC tooling can keep the same release identifier.

The [November 27 field review](evidence/field-review-2026-11-27.md) records the results for 548 previously flagged citations and identifies outstanding questions. A [follow-up on the last 58 fields](evidence/field-review-followup-2026-11-27.md) lists the results by camera and explains the claims that remain open.

### Automatic release checks

Every push and pull request checks the dataset against the individual files, the manufacturer evidence, the glossary, and the current studio photo inventory. Changed technical values need a model-specific manufacturer document and a scoped review of the new value. A new recording-mode field needs a glossary definition. New untagged manufacturer wording appears in the check summary for review. The source-evidence artifact identifies the affected cameras and fields. Photo checks decode each WebP, verify the credited image digest, and test for an exterior white or transparent background. A gray studio floor that reaches the image edge gets flagged for leaving a visible seam on a white card. Prepare credited photos on the website before a catalog adds a model.

After a change reaches `main`, the production workflow follows the old Browse links, checks camera IDs and both model choosers, and compares each published camera and its tags to this revision. It also verifies the Ed25519 signature on CineMath’s matching update and checks the size, hash and ID of every signed camera. A two-hour catch-up checks for a new website deployment or a reissued signed version between catalog pushes. Results and downloadable receipts appear in [camera catalog checks](https://github.com/samuelgursky/openspecs-dot-video/actions/workflows/catalog.yml).

CineMath publishes its signed data first. The public catalog selects that release. Supported iOS and Mac clients download compatible camera records through their existing updater. An independent checker installs pending releases using the production iOS and Mac updaters, then checks the installed files and a repeat sync.
