# Running Recap

A static, single-file web tool: a runner picks their Strava bulk-export ZIP (or loose activity files) and gets a "Running Recap" poster (Post 1080×1350, Story 1080×1920, or Square 1080×1080) of every run's route shape, yearly stats, race days and monthly mileage, saved as PNG. Everything runs in the browser; no file ever leaves the device. Deployed on Vercel as a static site, with Vercel Web Analytics (page views and visitors) via the `/_vercel/insights/script.js` tag in `<head>`; Web Analytics must be enabled for the project in the Vercel dashboard. Custom events need a Pro plan, so none are sent.

## Layout

- `index.html` — the whole app: HTML, CSS and one inline `<script>` block. No build step, no dependencies. Fonts come from Google Fonts (Inter, Figtree, Noto Sans Thai).
- `og.png` — 1200×630 share image used by the Open Graph / Twitter tags in `<head>` (absolute URLs on `running-recap-ti6q.vercel.app`; update them if the domain changes).
- `tools/make_test_export.py` — builds a fake Strava export (`tools/export_test.zip`) with GPX/TCX/FIT (+ .gz) runs, a ride, a treadmill run and race-named activities. Run `python3 tools/make_test_export.py` from the repo root.

## Script sections (inside `index.html`, in order)

1. `THEMES` — poster palettes. Keys: `bg`, `ink` (text), `mut` (labels/grid lines), `route` (normal route stroke), `acc` (race cell fill + accent), `rs` (route stroke inside a race cell), `ha` (race cell fill alpha), `rd` (race-day date colour, falls back to `acc`), `bar` (monthly bars), optional `gbg` (grid cell background), `gl` (grid line colour) and `clear` (transparent background: `draw()` clears the canvas; no shadows anywhere (the owner doesn't want them), legibility comes from the Text colour toggle instead; it also uses `rw` (route width multiplier) and `lt` (label font weight); the preview `<img>` gets a checkerboard via `.chk`, or a light one via `.chkl`). With `clear`, a Text colour toggle (`ink`: `light` | `dark` | `orange`, localStorage `poster-ink`) applies the overrides in `INKS` (black text for bright photos, orange for photos that are bright in parts); `curTheme()` returns the theme object with those overrides and is what `render()` passes to `draw()`. Default theme is `black`.
2. Race state — `marks` (race on/off), `names` (custom race names), `times` (custom finish times), each in localStorage keyed by the activity start timestamp (`String(+date)`). Keys: `poster-races`, `poster-race-names`, `poster-race-times`. Keep these keys stable so people's saved edits keep loading.
3. ZIP reader — reads only the central directory and the needed entries via `Blob.slice`, inflates with `DecompressionStream('deflate-raw')`. ZIP64 supported.
4. Parsers — `parseGPX`, `parseTCX` (regex based, fast on big files) and `parseFIT` (binary: record msg 20, session 18, sport 12; handles compressed timestamp headers and chained FIT files).
5. `csvMeta` — reads `activities.csv`: activity type, name, date, distance (prefers the metres column), moving time (`secs`) and elapsed time (`el`). Running is decided by `RUN_RE` on the CSV type, else the file's sport.
6. `load()` — merges CSV metadata with parsed files; runs without GPS (treadmill) count in totals but get no route tile. `raceGuess` auto-marks races from names (`RACE_RE`) or a Workout Type column.
7. `draw()` — paints the poster on `#cv`, sized from `SIZES[size]`; vertical layout hangs from `T` (top, after the size's safe margin) and `B` (bottom). Sections top to bottom: title (`#title`, default "Running Recap") + year (Inter 800), first–latest run range, 4 stats (label above number), route grid with cell lines and race highlight, Race days list (date · name · moving time · km; 1 column ≤4 races, else 2 columns filled top-to-bottom; up to 16 races (two even columns of 8), `maxR` 8 on Square; more than 8 races switch to compact rows; overflow shows "+N more"), Monthly mileage bars with km labels and MMM months.
8. Notice banner — `#notice` at the very top, a scrolling (marquee) bar whose text is the `notice` key (shown twice for a seamless loop; static under reduced motion). Its × hides it and sets localStorage `poster-notice-s3`; for a new notice, change the text and use a new key. Currently about Strava's broken archive links (InvalidAccessKeyId, Dec 2026) — remove when Strava fixes it.
8b. Footer — credit "Made by @creamxhnj & @k_waroon" (Instagram links) and a translated DM prompt (`contact` key).
8c. Route matching — `geoOf()` keeps a coarse cell set (~90 m) per run; `homeRoute()` clusters runs whose cells overlap 80% both ways (same loop, either direction). `runnerType()` picks the runner label.
8d. Story cards — `buildDeck()` returns cards `{id, extra, paint(c, ms, still)}` drawn on 1080×1920; `ms` drives the motion, `still` is the exported frame. Cards: year, route (≥3 repeats, else longest run), month, hour, one per race (`extra` = only in the picker; the 3 longest play), type, poster. Card text is English like the poster. No Framer Motion or other library: canvas + CSS + Web Animations.
8e. Story viewer — `<dialog id="story">`, state in `ST`; tap/swipe/arrow keys, hold to pause, picker for several cards. `give()` uses `navigator.share` with files on touch devices, else downloads a PNG or a ZIP (`zipOf`).
8f. Moving background — `drift(canvas, opts)` draws routes that trace and fade; stops off screen, in a hidden tab and while the story is open. All motion respects `prefers-reduced-motion`. Avoid regex lookbehind: it breaks the whole script on iOS < 16.4.
8g. Bib — `drawBib()` is the second poster style (`look`: `poster` | `bib`): header with event name and distance, number (Anton), name, the route where a QR code would be, results in the foot, tear-off coupon, punched holes and no pins (owner's choice; also no start time, cut-off or age group). Colours in `BIBC` (light ones set `on` for dark header text and `l` for routes on white; Aqua, Lime, Pink and Cherry are the 2026–27 trend picks), default per theme in `BIBT`. One bib for the whole year or for a chosen race (`bibOf`). Custom numbers are in localStorage `poster-bibs`, keyed by the activity timestamp or `y<year>`. On Transparent only the bib is drawn, so it works as an IG Story sticker. No real event or sponsor logos.
9. Controls + `render()` — preview is an `<img>` from `canvas.toBlob` so phones can long-press save; the Save button downloads a PNG; the Copy button (shown when `ClipboardItem` exists) writes the PNG to the clipboard so it can be pasted into an IG Story as a sticker.

## Conventions

- Distances in metres internally, shown in km. Times in seconds; race time uses moving time (`secs`) unless the user typed one.
- Dates on the poster are `d/m` (`dm()`), local time.
- Values from files (activity names) are escaped with `esc()` before going into HTML.
- UI copy is bilingual (Thai/English). All UI strings live in the `L` dictionary at the top of the script: static elements carry `data-i` (innerHTML), `data-ip` (placeholder) or `data-ia` (alt) keys; dynamic text uses `t(key, ...args)` with `{0}` placeholders, and errors are thrown as `E(key, ...args)` so they re-translate. `applyLang()` switches language; choice is kept in localStorage `poster-lang` (default from `navigator.language`). Add every new string to both `th` and `en`. Poster text stays English.

## Testing

Use Playwright: open `index.html` via `file://`, `setInputFiles('#file', 'tools/export_test.zip')`, then read `#cv.toDataURL()` to inspect the poster. Check the console for errors.
