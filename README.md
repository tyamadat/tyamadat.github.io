# tyamadat.github.io

Website and CV of Tetsuya Yamada. Both are built from the files in `data/`, so each fact is edited in one place.

## Update something

1. On GitHub, open the file in `data/` and click the pencil.
2. Edit it and press **Commit changes**.
3. After a few minutes the website and `cv.pdf` are updated. Progress is under **Actions**.

If there is a mistake in a file, the build stops, says what to fix, and the current website stays online.

## Add a paper by DOI

1. Open **Actions** → **Add paper** → **Run workflow**.
2. Paste the DOI. Optionally choose *main*, and fill in co-first or corresponding authors (family names, separated by commas), code and press links.
3. For the published version of a listed preprint, also paste the preprint's DOI under **Replaces preprint**. The entry is updated in place and keeps its page, links, summary and marks.
4. Press **Run workflow**. The paper is saved to `publications.yml`, and the website and CV are rebuilt.

A wrong or already listed DOI stops the run with a message, and nothing is changed. A short title (`short`), summary and animation for a main paper are added by hand.

| File | Content |
|---|---|
| `publications.yml` | Papers and preprints |
| `presentations.yml` | Talks and posters |
| `awards.yml`, `education.yml`, `teaching.yml`, `mentoring.yml`, `service.yml`, `skills.yml` | Other CV sections |
| `profile.yml` | Name, address, headline, statement |
| `research.yml` | Research page |
| `books.yml` | Bookshelf (hidden while empty) |
| `ui.yml` | Menu and button text |

Everything in this repository is public.

## Build on your own computer

```
pip install -r requirements.txt
python scripts/cv.py
(cd build/cv && tectonic cv.tex && cp cv.pdf ../cv.pdf)
python build.py
python -m http.server --directory _site
```

The CV design is in `cv/`, based on [Awesome-CV](https://github.com/posquit0/Awesome-CV).
