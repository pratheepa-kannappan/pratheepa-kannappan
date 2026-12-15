#!/usr/bin/env python3

import html
import re
import sys
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from pathlib import Path


README = Path("README.md")
START_MARKER = "<!-- daily-ai-news:start -->"
END_MARKER = "<!-- daily-ai-news:end -->"
MAX_ITEMS = 6

FEEDS = [
    (
        "Google News",
        "https://news.google.com/rss/search?q=artificial%20intelligence%20when%3A1d&hl=en-US&gl=US&ceid=US%3Aen",
    ),
    ("TechCrunch", "https://techcrunch.com/category/artificial-intelligence/feed/"),
    ("The Verge", "https://www.theverge.com/rss/ai-artificial-intelligence/index.xml"),
]


def clean_text(value):
    if not value:
        return ""
    value = re.sub(r"<[^>]+>", " ", value)
    value = html.unescape(value)
    return re.sub(r"\s+", " ", value).strip()


def parse_rss(feed_name, url):
    request = urllib.request.Request(
        url,
        headers={
            "User-Agent": "pratheepa-kannappan-profile-news/1.0",
            "Accept": "application/rss+xml, application/xml, text/xml",
        },
    )
    with urllib.request.urlopen(request, timeout=20) as response:
        root = ET.fromstring(response.read())

    items = []
    for item in root.findall(".//item"):
        title = clean_text(item.findtext("title"))
        link = clean_text(item.findtext("link"))
        pub_date = clean_text(item.findtext("pubDate"))
        if not title or not link:
            continue
        published = None
        if pub_date:
            try:
                published = parsedate_to_datetime(pub_date)
            except (TypeError, ValueError):
                pass
        items.append(
            {
                "title": title,
                "link": link,
                "source": feed_name,
                "published": published,
            }
        )
    return items


def markdown_link(title, link):
    title = title.replace("[", "\\[").replace("]", "\\]")
    return f"[{title}]({link})"


def build_section(items):
    now = datetime.now(timezone.utc)
    date = now.strftime("%B %-d, %Y")
    lines = [
        START_MARKER,
        "## Today's AI News",
        "",
        f"*Updated {date} (UTC)*",
        "",
    ]
    if not items:
        lines.extend(
            [
                "_No fresh AI headlines were available in today's feed check._",
                "",
            ]
        )
    else:
        for item in items:
            lines.append(
                f"- {markdown_link(item['title'], item['link'])} — *{item['source']}*"
            )
        lines.append("")
    lines.append(END_MARKER)
    return "\n".join(lines)


def replace_section(text, section):
    pattern = re.compile(
        re.escape(START_MARKER) + r".*?" + re.escape(END_MARKER),
        flags=re.DOTALL,
    )
    if not pattern.search(text):
        raise RuntimeError("README is missing the daily AI news markers")
    return pattern.sub(section, text)


def main():
    items = []
    failures = []
    seen = set()

    for feed_name, url in FEEDS:
        try:
            for item in parse_rss(feed_name, url):
                key = item["title"].lower()
                if key in seen:
                    continue
                seen.add(key)
                items.append(item)
        except Exception as exc:
            failures.append(f"{feed_name}: {exc}")

    items.sort(
        key=lambda item: item["published"]
        if item["published"]
        else datetime.min.replace(tzinfo=timezone.utc),
        reverse=True,
    )
    items = items[:MAX_ITEMS]

    text = README.read_text(encoding="utf-8")
    updated = replace_section(text, build_section(items))
    README.write_text(updated, encoding="utf-8")

    if failures:
        print("Feed warnings:\n" + "\n".join(failures), file=sys.stderr)

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
