# Fisch Trend Tracker - data collector (step 1)

Saves one snapshot per day of game.guide's public Fisch value list and the top item pages,
as dated JSON files in `data/`. Public HTML pages only. It follows robots.txt and never
touches `/api/`.

## One-time setup (about 10 minutes)

1. Create a free account at github.com (skip if you have one).
2. Click **New repository**. Name it `fisch-tracker`. Public or private both work. Create it.
3. Click **uploading an existing file** and drag in everything from this folder
   (`tracker/`, `.github/`, `data/`, `requirements.txt`, `README.md`).
   Note: `.github` is a hidden folder. If your file explorer hides it, enable "show hidden items".
   Commit the upload.
4. Open `tracker/config.py` on GitHub (pencil icon) and replace `your-email@example.com`
   with a real contact. Commit.
5. Go to **Settings -> Actions -> General -> Workflow permissions**, choose
   **Read and write permissions**, and save.
6. Go to the **Actions** tab, open **Collect daily snapshot**, click **Run workflow**.
   It takes about 8-10 minutes (it waits a few seconds between requests on purpose).
7. When it finishes green, a new `data/<today's date>/` folder appears. It runs by itself
   every day after that.

## If something goes wrong
Open the failed run in the Actions tab and copy the log text to me. Most likely causes:
the site changed its layout (the log says "Parsed 0 rows") or it asked us to slow down
(the log says "Stopped politely"). Do not re-run repeatedly if it says that.

## Files
- `tracker/parse.py` - reads the list page and item pages
- `tracker/collect.py` - the daily job
- `tracker/config.py` - contact, number of items, delay between requests
- `data/YYYY-MM-DD/list.json` and `items.json` - the snapshots
