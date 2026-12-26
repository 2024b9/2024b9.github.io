"""Public paths follow titles. Original titles keep their published links."""

import re
import unicodedata
from urllib.parse import unquote, urlsplit

from pypinyin import lazy_pinyin

# The initial site used hand-translated English links. These are exceptions for
# unchanged titles only. Adding or retitling a note needs no new entry here.
ORIGINAL_PATHS = {
    "过江去吃一碗面": "ferry-for-noodles",
    "把书桌搬到窗边以后": "desk-by-the-window",
    "Hadoop Configuration 加载 xml 格式字符串": "hadoop-configuration-xml",
    "Scala Programming": "scala-programming",
    "Hadoop 3.2.2 记录": "hadoop-3-2-2-setup",
    "TensorFlow Serving 记录": "tensorflow-serving",
    "常用命令记录": "mnist-serving-commands",
    "Spring Framework IOC容器 Bean管理": "spring-ioc-bean-management",
    "垃圾回收器与内存分配策略": "jvm-garbage-collection",
    "OutOfMemroyError异常": "java-out-of-memory-error",
    "分布式机器学习调研": "distributed-machine-learning",
    "Java内存模型": "java-memory-model",
    "上下文切换": "context-switching",
    "Hello Gridea": "hello-gridea"
}


def slug_for(title):
    if title in ORIGINAL_PATHS:
        return ORIGINAL_PATHS[title]
    words = " ".join(lazy_pinyin(unicodedata.normalize("NFKC", title)))
    words = unicodedata.normalize("NFKD", words.casefold())
    ascii_text = "".join(c for c in words if not unicodedata.combining(c))
    slug = re.sub(r"[^a-z0-9]+", "-", ascii_text).strip("-")
    if not slug or slug == "local" or len(slug) > 255:
        raise ValueError(f"Choose a title that produces a valid, non-reserved URL: {title!r}")
    return slug


def note_link(href, source, routes, prefix):
    """Resolve Markdown references by source file so title edits update backlinks."""
    url = urlsplit(href)
    if url.scheme or url.netloc or not url.path.endswith(".md"):
        return href
    path = unquote(url.path)
    target = (source.parent / path).resolve()
    if target not in routes:
        raise ValueError(f"Unknown note link in {source.name}: {href}")
    return url._replace(path=prefix + routes[target]).geturl()
