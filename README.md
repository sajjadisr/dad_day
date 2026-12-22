# نامه‌ای برای بابا — a Father's Day letter

> **Keep this repository private.** It contains a family photo and a video of a real person.

The site is the `docs/` folder. It is static: no server code, no external requests.

## Put it online
Upload the contents of `docs/` to any static host that supports byte-range requests (needed for video on iPhone).
GitHub Pages: Settings → Pages → Deploy from a branch → `main` → `/docs`. A Pages site can be opened by anyone who has
the address, and Pages for a private repository depends on your GitHub plan.

## Rebuild
    pip install -r requirements.txt
    python3 tools/build.py                          # page, images, fonts -> docs/
    python3 tools/encode_video.py original.mp4      # videos (the original recording is not in this repo)

## Layout
| path | what |
|---|---|
| `src/index.html` | readable page source |
| `src/art`, `src/dad-original.jpg`, `src/fonts` | originals (artwork stored as lossless WebP); Sahel font and its licence |
| `src/prior` | files from the previous round, kept as candidates in the image search |
| `tools/` | build, image search, font search, video encode |
| `proof/` | every image candidate with size and score; font subset certificate |

## What "floor" means here
No tool can prove that no smaller encoding exists. The claims are only these:
* **Images:** for each file, every candidate recorded in `proof/images.json` that is smaller than the chosen one scores
  below SSIMULACRA2 70 (composited on the light background colour). Check: `python3 tools/floor_images.py --verify`.
  This says nothing about settings that were not tried.
* **Fonts:** removing any one more glyph or layout feature would change how the page's text is shaped.
* **Video:** good quality at a sensible size, **not** a floor.
