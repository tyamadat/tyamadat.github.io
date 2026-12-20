# tyamadat.github.io

Website and CV of Tetsuya Yamada. Both are built from the files in `data/`, so each fact is edited in one place.

## Update something

1. On GitHub, open the file in `data/` and click the pencil.
2. Edit it and press **Commit changes**.
3. After a few minutes the website and `cv.pdf` are updated. Progress is under **Actions**.

If there is a mistake in a file, the build stops, says what to fix, and the current website stays online.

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
