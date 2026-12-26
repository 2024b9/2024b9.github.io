# 2024b9

The notebook uses one Markdown file per note. Edit [content/notes](content/notes/) to write and [content/about.md](content/about.md) to update the profile. The page layout, search index and article links are generated during the build.

## Write or edit a note

On GitHub, open `content/notes/` and use **Add file → Create new file**. Choose a filename ending in `.md`, then copy the [starter note](docs/note-template.md). To update an existing note, edit its Markdown file in place.

```markdown
---
title: Sunday morning
date: 2026-12-20
summary: A walk before breakfast.
---

I took the long way home.

## By the river

The first ferry was just arriving.
```

Only `title` and `date` are required. Use a calendar date in `YYYY-MM-DD` format. Quote titles containing a colon or a leading number sign. An omitted `summary` uses the first 100 characters of the rendered text. An optional `tag` adds a search term.

Upload pictures under `images/` before referencing them. For a thumbnail, add `cover: /images/sunday-morning/01.jpg` to the header. For a linked, full-size photo, put `![A ferry at sunrise](/images/sunday-morning/01.jpg)` on a line of its own with a blank line on each side.

## Links

The title determines the public URL. A new note titled **Sunday morning** appears at `/notes/sunday-morning/`. Chinese titles use pinyin. Existing titles retain their published paths through [permalinks.py](permalinks.py).

- Change the title to change the URL. The old URL is removed on the next successful build. Changes in case or punctuation alone may keep the same URL.
- Link to another note using its stable filename, for example `[Read more](ferry-for-noodles.md)`. These links follow changes to the target title automatically. Keep the filename stable.
- A duplicate URL stops the build and reports both files. Give the two notes distinct titles.
- Delete the Markdown file to remove its page and search entry. Update links to that file at the same time.

## Preview locally

Use Python 3.12. Run these commands from the project root on macOS or Linux.

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python preview.py
```

Open [the local notebook](http://127.0.0.1:4175/notes/). Save Markdown and refresh the browser. After changing a title, return to the notes list to open the new link. Use `--port 4180` to run a second preview.

## Build and publish

```sh
.venv/bin/python -m unittest discover -s tests -v
.venv/bin/python build.py
```

The generated site lives in `_site/`. The build replaces this folder on success. Keep all edits in the source files.

Before the first deployment, set **Settings → Pages → Build and deployment → Source** to **GitHub Actions**. The [Pages workflow](.github/workflows/pages.yml) checks pull requests and deploys successful builds of `main`. A manual run on `main` can also republish the site. Only the static files under `_site/` enter the Pages artifact. The project source remains visible in the repository.
