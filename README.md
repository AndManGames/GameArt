<div align="center">

# GameArt

**Turn the way you play into a print for your wall.**

[![CI](https://github.com/AndManGames/GameArt/actions/workflows/pull_request_checks.yml/badge.svg)](https://github.com/AndManGames/GameArt/actions/workflows/pull_request_checks.yml)
[![Python](https://img.shields.io/badge/Python-3.11–3.15-3776ab)](https://www.python.org/downloads/)
[![MIT](https://img.shields.io/badge/license-MIT-369e88)](LICENSE)

[Get started](#get-started) · [Print guide](#print-guide) · [Command line](#command-line) · [Contribute](CONTRIBUTING.md)

![Three framed interpretations of one mouse recording: ink on paper, luminous ribbons and a topographic map](images/gallery.jpg)

*One synthetic session, three prints. Made with GameArt’s built-in demo.*

</div>

GameArt records your mouse movement while you play. A flick becomes a ribbon, a pause leaves a small ring, and places you return to build up like hills on a map. Save the session once and make as many prints as you like.

**Everything runs locally.** No accounts, uploads, AI service or game integration. The artwork comes from your movement, not screenshots.

## Get started

This README describes the **0.2 studio**. Older 0.1 downloads have a different interface. To try this version from a checkout, use Python 3.11–3.15 (3.14 recommended):

```sh
python -m venv .venv
# Windows PowerShell: .\.venv\Scripts\Activate.ps1
# Linux/macOS: source .venv/bin/activate
python -m pip install .
gameart studio
```

Already have the source installed? `gameart start_gui` still works. For packaged versions, see [Releases](https://github.com/AndManGames/GameArt/releases). Extract the entire 0.2 archive before opening **GameArt**.

1. **Try the demo.** The studio opens with a synthetic session. Change the style or **Edition** to explore variations without recording anything.
2. **Play a round.** Select **Record**, choose a new CSV file and switch to your game. Return to the studio and select **Stop recording**. Right-click stays available in-game. **Open CSV** also reads your GameArt 0.1 recordings.
3. **Make a print.** Trim a few seconds from either end to leave out switching windows. Choose the dimensions, orientation and resolution. **Export PNG** renders from the recording at full size, not from the preview.

![GameArt studio with the Aurora preview, recording controls and 60 × 40 cm print settings](images/studio.png)

> **Recording is system-wide.** While recording, GameArt saves elapsed time and mouse coordinates across apps. It does not save clicks, keys, window names or screen contents. Stop before switching to sensitive tasks and keep your CSV private. [Privacy details](SECURITY.md)

## Four ways to see one session

| [Aurora](images/aurora.jpg) | [Ember](images/ember.jpg) |
| :---: | :---: |
| [![Violet and turquoise strands on midnight blue](images/aurora.jpg)](images/aurora.jpg) | [![Copper and scarlet light trails](images/ember.jpg)](images/ember.jpg) |
| **[Sumi](images/sumi.jpg)** | **[Atlas](images/atlas.jpg)** |
| [![Charcoal fibres and vermilion pause marks on warm paper](images/sumi.jpg)](images/sumi.jpg) | [![Gold contours over a deep teal relief map](images/atlas.jpg)](images/atlas.jpg) |

For long sessions, GameArt uses every visited position for the density map and selects a small set of sweeps across the recording for the line work. This keeps busy matches legible. **Edition 1–99** changes the selection and brush details. Keep the CSV, trim times, style, edition, print settings and GameArt version to recreate a favorite.

## Print guide

GameArt exports lossless **RGB PNG** files with an embedded **sRGB profile** and physical resolution. The composition fits the page without stretching; the path may rotate a quarter turn to match the long edge.

| Print | Resolution | Visible pixels, landscape |
| --- | ---: | ---: |
| A4 · 297 × 210 mm | 300 dpi | 3,508 × 2,480 |
| A3 · 420 × 297 mm | 300 dpi | 4,961 × 3,508 |
| Poster · 60 × 40 cm | 300 dpi | 7,087 × 4,724 |
| Canvas · 90 × 60 cm | 200 dpi | 7,087 × 4,724 |

- **Paper:** leave *Mirror wrap* at zero. Choose the exact size at the print shop and disable automatic cropping and color enhancement. For dark prints, check a small proof under the light where it will hang.
- **Canvas:** ask the shop how much extra image they need per side. A 60 × 40 cm face with **30 mm** mirrored sides gives a 66 × 46 cm file. The sides are added outside the composition. Leave wrap off if your shop adds it for you.
- **Very large pieces:** follow the lab’s recommended resolution. Exports are limited to 85 megapixels including wrap. Check the lab accepts sRGB PNG; a CMYK workflow needs its own printer profile.

## Command line

```sh
# No display or recording needed
gameart demo --style atlas --size A4 -o demo.png

# Stop with Ctrl+C, or set a duration in seconds
gameart record --fps 60 --seconds 1800 -o match.csv

# Two prints from the same match
gameart draw match.csv --trim 5 3 --style sumi --size A3 --portrait -o ink.png
gameart draw match.csv --style aurora --edition 7 --size 60x40 --dpi 300 --wrap-mm 30 -o canvas.png
```

`--trim 5 3` skips the first five and last three seconds without changing the CSV. Use `--mm WIDTH HEIGHT` for a custom size. `gameart draw --help` lists presets. `python -m gameart` is equivalent to `gameart`. Recordings never replace existing CSVs. PNG exports **replace** an existing destination; without `-o`, `draw` writes to `gameart_images/`.

<details>
<summary><strong>Locked cursor, Linux or an empty recording?</strong></summary>

- **Windows:** if your game keeps the pointer centered, enable **Raw input for locked cursors** before recording or run `gameart record --raw -o aim.csv`. This mode builds a virtual path from relative physical mouse movement, with gentle drift correction. It is not a replay of in-game camera angles. Test a short round first. Absolute pointing devices may not supply relative motion.
- **Linux:** recording uses `pynput` on X11. Native Wayland apps may not expose global movement. Use an X11 session or import an existing CSV.
- **macOS:** mouse access may require desktop permissions. Packaged desktop builds target Windows and Linux.
- **No movement:** try a short test in another application. A stationary cursor cannot produce a path. Always follow the rules of your game; never disable protections.

</details>

## Contribute

[Suggest a print style](https://github.com/AndManGames/GameArt/issues/new?template=feature.yml) · [Report a bug](https://github.com/AndManGames/GameArt/issues/new?template=bug.yml) · [Development guide](CONTRIBUTING.md) · [Security](SECURITY.md)

Created by [Andreas Schneider](https://github.com/AndManGames) · [MIT license](LICENSE)
