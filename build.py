"""Build the static notebook from content/ into _site/."""

import json
import re
import shutil
from datetime import date
from html import escape
from html.parser import HTMLParser
from pathlib import Path
from string import Template
from tempfile import TemporaryDirectory
from urllib.parse import quote, unquote, urlsplit

import yaml
from markdown_it import MarkdownIt
from markdown_it.token import Token
from PIL import Image

from permalinks import note_link, slug_for

ROOT = Path(__file__).resolve().parent
MD = MarkdownIt("commonmark", {"html": False, "xhtmlOut": False}).enable(["table", "strikethrough"])


class SearchText(HTMLParser):
    def __init__(self, fragment):
        super().__init__()
        self.parts = []
        self.feed(fragment)
        self.close()

    def handle_data(self, data):
        self.parts.append(data)

    def text(self):
        return " ".join(" ".join(self.parts).split())


def image_path(root, source):
    """Resolve local images against the same images/ directory in source and output."""
    url = urlsplit(source)
    if url.scheme in {"http", "https"} and url.netloc:
        return source, None
    path = unquote(url.path)
    if url.netloc or url.scheme or url.query or url.fragment or not path.startswith(("/images/", "images/")):
        raise ValueError(f"Use /images/... or a full HTTP(S) image URL: {source}")
    file = (root / path.lstrip("/")).resolve()
    if not file.is_relative_to((root / "images").resolve()) or not file.is_file():
        raise ValueError(f"Image not found: {source}")
    return quote(file.relative_to(root).as_posix()), file


def render(root, path, source, routes, prefix):
    """Keep heading anchors and linked figures in the existing page layout."""
    tokens = MD.parse(source)
    anchors = set()
    for i, token in enumerate(tokens):
        if token.type != "inline":
            continue
        children = token.children or []
        if tokens[i - 1].type == "heading_open":
            title = "".join(t.content for t in children if t.type in {"text", "code_inline"})
            stem = re.sub(r"\s+", "-", re.sub(r"[^\w\s-]", "", title.lower().strip())) or "section"
            anchor = stem
            suffix = 1
            while anchor in anchors:
                anchor = f"{stem}-{suffix}"
                suffix += 1
            anchors.add(anchor)
            tokens[i - 1].attrSet("id", anchor)
        for child in children:
            if child.type == "link_open":
                href = note_link(child.attrGet("href"), path, routes, prefix)
                child.attrSet("href", href)
            if child.type != "image":
                continue
            image = child
            url, file = image_path(root, image.attrGet("src"))
            if file:
                url = prefix + url
                image.attrSet("src", url)
                if file.suffix.lower() != ".svg":
                    with Image.open(file) as resource:
                        image.attrSet("width", resource.width)
                        image.attrSet("height", resource.height)
            # Prioritize photos near the start, defer those further down the article.
            if token.map and token.map[0] < 16:
                image.attrSet("fetchpriority", "high")
            else:
                image.attrSet("loading", "lazy")
            image.attrSet("decoding", "async")
            if len(children) == 1 and tokens[i - 1].type == "paragraph_open":
                tokens[i - 1].tag = tokens[i + 1].tag = "figure"
                link = Token("link_open", "a", 1, attrs={
                    "href": url, "target": "_blank", "rel": "noopener", "title": "Open full-size image"
                })
                token.children = [link, image, Token("link_close", "a", -1)]
    return MD.renderer.render(tokens, MD.options, {}).strip()


def read_note(root, path):
    source = path.read_text(encoding="utf-8-sig")
    match = re.match(r"\A---[ \t]*\n(.*?)\n---[ \t]*\n", source, re.DOTALL)
    if not match:
        raise ValueError("Missing YAML header between --- lines")
    fields = yaml.safe_load(match[1])
    if not isinstance(fields, dict):
        raise ValueError("Expected a YAML mapping")
    unknown = set(fields) - {"title", "date", "summary", "cover", "tag"}
    if unknown:
        raise ValueError(f"Unknown fields: {', '.join(map(str, unknown))}")
    for key in ("title", "summary", "cover", "tag"):
        if key in fields and fields[key] is not None and not isinstance(fields[key], str):
            raise ValueError(f"Quote the {key} field as a string")
    title = (fields.get("title") or "").strip()
    if not title:
        raise ValueError("Missing title")
    iso = str(fields.get("date", ""))
    if not re.fullmatch(r"\d{4}-\d\d-\d\d", iso):
        raise ValueError("Use YYYY-MM-DD for date")
    date.fromisoformat(iso)
    body = source[match.end():].strip()
    if not body:
        raise ValueError("Empty note")
    summary = (fields.get("summary") or "").strip()
    note = dict(id=slug_for(title), date=iso, title=title, summary=summary)
    if fields.get("cover"):
        note["photo"], _ = image_path(root, fields["cover"])
    if fields.get("tag"):
        note["tag"] = fields["tag"]
    return note, body


def build(root=ROOT):
    root = root.resolve()
    template = Template((root / "templates/page.html").read_text(encoding="utf-8"))
    articles = []
    about = root / "content/about.md"
    routes = {about: "about/"}
    owners = {}
    for path in sorted((root / "content/notes").glob("*.md")):
        try:
            note, body = read_note(root, path)
            route = f'notes/{note["id"]}/'
            if route in owners:
                raise ValueError(f"URL /{route} also belongs to {owners[route]}. Use distinct titles.")
            owners[route] = path.name
            routes[path] = route
            articles.append((note, path, body))
        except (ValueError, OSError, yaml.YAMLError) as error:
            raise ValueError(f"{path.relative_to(root)}: {error}") from error
    if not articles:
        raise ValueError("No notes found in content/notes")
    # Filename order breaks ties between notes published on the same day.
    articles.sort(key=lambda item: item[0]["date"], reverse=True)
    bio = render(root, about, about.read_text(encoding="utf-8"), routes, "../")

    # Assemble a fresh tree before replacing a preview. Deleted posts leave no stale files.
    with TemporaryDirectory(dir=root, prefix=".build-") as temp:
        stage = Path(temp)
        shutil.copytree(root / "public", stage, dirs_exist_ok=True)
        shutil.copytree(root / "images", stage / "images", ignore=shutil.ignore_patterns(".*"))

        def page(route, kind, title, content):
            active = ' aria-current="page"'
            html = template.substitute(
                title=escape(title), page=kind, root="../" * route.count("/"),
                main=content, count=len(articles),
                notes_current=active if kind != "about" else "",
                about_current=active if kind == "about" else "",
            )
            dest = stage / route / "index.html"
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_text(html, encoding="utf-8")

        links = []
        for note, path, body in articles:
            route = routes[path]
            try:
                fragment = render(root, path, body, routes, "../../")
            except (ValueError, OSError) as error:
                raise ValueError(f"{path.relative_to(root)}: {error}") from error
            note["body"] = SearchText(fragment).text()
            if not note["summary"]:
                note["summary"] = note["body"][:100]
            title = note["title"]
            iso = note["date"]
            published = date.fromisoformat(iso)
            stamp = f'{published:%B} {published.day}, {published.year}'
            page(route, "entry", title, f'''<article class="detail">
      <a class="back" href="../"><span data-icon="arrow-left"></span>Back to notes</a>
      <h1 lang="zh-CN">{escape(title)}</h1>
      <div class="meta"><time datetime="{iso}">{stamp}</time></div>
      <div class="prose" lang="zh-CN">
{fragment}
      </div>
    </article>''')
            links.append(f'<p><a href="../{route}">{escape(title)}</a></p>')

        data = json.dumps([note for note, _, _ in articles], ensure_ascii=False, indent=2)
        (stage / "notes.js").write_text("// Generated by build.py\nconst POSTS = " + data + ";\n", encoding="utf-8")
        page("notes/", "journal", "Notes", "<noscript>" + "\n".join(links) + "</noscript>")
        page("search/", "search", "Search", "<noscript>Enable JavaScript to search notes.</noscript>")
        page("notes/local/", "local", "Local note", "<noscript>Enable JavaScript to read local notes.</noscript>")
        page("about/", "about", "About", f'''<article class="about">
      <img src="../images/portrait.jpg" alt="A calico cat holding a camera" width="88" height="88">
      <h1>Hi, I’m 2024b9.</h1>
      {bio}
      <p><a href="https://github.com/2024b9"><span data-icon="mark-github"></span> 2024b9</a></p>
    </article>''')

        site = root / "_site"
        if site.exists():
            shutil.rmtree(site)
        stage.rename(site)
    print(f"Built {len(articles)} notes in _site/", flush=True)


if __name__ == "__main__":
    build()
