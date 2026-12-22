# LittleTales Dynamic Data

Remote story catalog and assets for **LittleTales**, served for free via **GitHub + jsDelivr CDN**.

## Structure
- `catalog.json`: Lightweight index of all available stories (loaded on app startup).
- `stories/<story_id>/`:
  - `story.json`: Bilingual scenes, morals, and quiz questions.
  - `images/`: Scene illustrations (`.jpg` / `.webp`).
  - `audio/en/` & `audio/hi/`: Narrated `.m4a` audio files.

## Adding a New Story
1. Add a new folder under `stories/<story_id>/` with `story.json`, `images/`, and `audio/`.
2. Add an entry to `catalog.json` (`lengthType`: `"short"` or `"long"`, `version`: `1`).
3. Commit and push to `main` — the LittleTales app will pick it up automatically without an APK update.
