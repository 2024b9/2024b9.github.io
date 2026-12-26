# 2024b9

Serve the site root with any static HTTP server. For a local preview, run `python3 -m http.server 4174 --bind 127.0.0.1` and open <http://127.0.0.1:4174/>. The root `index.html` can also open directly from disk for offline reading.

## Public links

- `/` goes to `/notes/`, the chronological index.
- `/notes/<slug>/` opens an article. Each short, lowercase slug stays stable across edits to the title or date.
- `/about/` opens the profile.
- `/search/` opens search. Copy a link such as `/search/?q=Hadoop` to share a query. Search runs in the browser.

## Editing

1. Set each article's title, date, summary and slug (`id`) in `_src/notes.json`. Keep existing IDs stable.
2. Store the matching HTML fragment in `_src/articles/<slug>.html`. Article images are relative to the article directory, and preview images are relative to the site root.
3. Edit the profile in `_src/about.html` and the shared layout in `_src/page.html`. The profile and tab icon use `images/portrait.jpg`.
4. Run `python3 _src/build.py` from the site root. The build uses the Python standard library.
