import json
import shutil
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from build import ROOT, build
from permalinks import slug_for


class BuildTests(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        self.content = self.root / "content"
        self.notes = self.content / "notes"
        self.notes.mkdir(parents=True)
        self.site = self.root / "_site"
        for folder in ["templates", "public"]:
            shutil.copytree(ROOT / folder, self.root / folder)
        (self.root / "images").mkdir()
        shutil.copyfile(ROOT / "images/portrait.jpg", self.root / "images/portrait.jpg")
        (self.content / "about.md").write_text("About **me**.\n", encoding="utf-8")

    def save(self, name, title, body, extra=""):
        text = f"---\ntitle: {title}\ndate: 2026-11-15\n{extra}---\n\n{body}\n"
        (self.notes / name).write_text(text, encoding="utf-8")

    def index(self):
        js = (self.site / "notes.js").read_text(encoding="utf-8")
        return json.loads(js.split("const POSTS = ")[1].removesuffix(";\n"))

    def page(self, route):
        return (self.site / route / "index.html").read_text(encoding="utf-8")

    def test_rename_updates_index_and_links_and_removes_old_page(self):
        self.save("day.md", "过江去吃一碗面", "原文")
        self.save("ref.md", "My Notes", "[See the note](day.md#日记)")
        build(self.root)
        self.assertIn("../../notes/ferry-for-noodles/", self.page("notes/my-notes"))
        self.save("day.md", "周日的早晨", "## 日记\n\n改过的正文。")
        build(self.root)
        route = "notes/zhou-ri-de-zao-chen"
        self.assertIn("改过的正文。", self.page(route))
        self.assertIn("../../" + route + "/#", self.page("notes/my-notes"))
        self.assertNotIn("ferry-for-noodles", self.page("notes"))
        self.assertFalse((self.site / "notes/ferry-for-noodles").exists())
        self.assertEqual([p["id"] for p in self.index()], ["zhou-ri-de-zao-chen", "my-notes"])
        self.assertIn("改过的正文。", self.index()[0]["body"])

    def test_markdown_images_and_search(self):
        self.save("entry.md", "Lunch & Coffee", """## First stop

**Lunch** and `coffee`.

![A cat](/images/portrait.jpg)

```python
if a < b:
    print(a)
```""", "cover: /images/portrait.jpg\nsummary: A day out\n")
        build(self.root)
        page = self.page("notes/lunch-coffee")
        self.assertIn('<h2 id="first-stop">First stop</h2>', page)
        self.assertIn('<strong>Lunch</strong> and <code>coffee</code>', page)
        self.assertIn('<figure>', page)
        self.assertIn('src="../../images/portrait.jpg"', page)
        self.assertIn('if a &lt; b:\n    print(a)', page)
        self.assertIn('if a < b:', self.index()[0]["body"])
        self.assertEqual(self.index()[0]["photo"], "images/portrait.jpg")
        self.assertEqual(self.index()[0]["summary"], "A day out")
        self.assertIn("<strong>me</strong>", self.page("about"))
        self.assertFalse((self.site / "content").exists())
        self.assertFalse(list(self.site.rglob("*.md")))

    def test_conflicting_urls_fail_without_overwrite(self):
        self.save("a.md", "Morning Walk", "Original note")
        build(self.root)
        first = self.index()
        self.save("b.md", "Morning walk!", "Duplicate")
        with self.assertRaisesRegex(ValueError, "morning-walk"):
            build(self.root)
        self.assertEqual(self.index(), first)

    def test_invalid_sources(self):
        for text, error in [
            ("![Photo](/images/missing.jpg)", "Image not found"),
            ("[Note](missing.md)", "Unknown note link"),
            ("", "Empty note"),
        ]:
            with self.subTest(text=text):
                self.save("test.md", "Some title", text)
                with self.assertRaisesRegex(ValueError, error):
                    build(self.root)
        with self.assertRaises(ValueError):
            slug_for("Local")

    def test_public_routes_and_documents(self):
        self.save("one.md", "一", "An entry.")
        self.save("two.md", "二", "Another entry.")
        build(self.root)
        for path in ["", "about", "notes", "notes/local", "search"]:
            self.assertIn("2024b9", self.page(path))
        self.assertIn('id="count">2<', self.page("notes"))
        (self.notes / "one.md").unlink()
        build(self.root)
        self.assertEqual(len(self.index()), 1)
        self.assertFalse((self.site / "notes/yi").exists())
