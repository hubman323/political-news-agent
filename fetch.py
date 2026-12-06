"""Phase 1: pull articles from RSS feeds and store them in SQLite.

Setup:
    python -m venv .venv
    source .venv/bin/activate        # Windows: .venv\\Scripts\\activate
    pip install feedparser

Run:
    python fetch.py
"""
import html
import json
import re
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlsplit, urlunsplit

import feedparser

BASE = Path(__file__).parent
CONFIG_PATH = BASE / "config.json"
DB_PATH = BASE / "data" / "news.db"


def load_feeds():
    with open(CONFIG_PATH) as f:
        return json.load(f)["feeds"]


def init_db():
    DB_PATH.parent.mkdir(exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS articles (
                                                id INTEGER PRIMARY KEY AUTOINCREMENT,
                                                source TEXT NOT NULL,
                                                title TEXT NOT NULL,
                                                link TEXT NOT NULL UNIQUE,
                                                summary TEXT,
                                                published TEXT,
                                                fetched_at TEXT NOT NULL
        )
        """
    )
    print("Reached here")
    return conn


def clean_link(link):
    """Drop query strings and fragments (usually tracking params) so the
    same article isn't stored twice under slightly different URLs."""
    parts = urlsplit(link)
    return urlunsplit((parts.scheme, parts.netloc, parts.path, "", ""))


def clean_text(text):
    """Strip HTML tags and entities that RSS summaries often contain."""
    text = re.sub(r"<[^>]+>", "", text or "")
    return html.unescape(text).strip()


def published_iso(entry):
    """Return the published time as an ISO string in UTC, or None."""
    parsed = entry.get("published_parsed") or entry.get("updated_parsed")
    if not parsed:
        return None
    return datetime(*parsed[:6], tzinfo=timezone.utc).isoformat()


def fetch_feed(source, url):
    feed = feedparser.parse(url)
    if feed.bozo and not feed.entries:
        print(f"  ! could not read feed: {source} ({url})")
        return []
    # print(feed)
    rows = []
    # entries are an array of articles
    count = 0
    for entry in feed.entries:
        pretty_json = json.dumps(entry, indent=4)
        # print(pretty_json)
        # A lot of CNN articles don't have summaries
        # All of the Fox News articles have summaries
        # A lot of Politico articles don't have summaries
        # All of The Washington Post articles have summaries
        if not clean_text(entry.get("summary")):
            print("empty")
        else:
            print(clean_text(entry.get("summary")))
        # print("")
        # print(clean_text(entry.get("summary")))
        # print("")
        title = clean_text(entry.get("title"))
        print(title)
        print("")
        link = entry.get("link")
        if not title or not link:
            continue
        # Not all of the articles have summaries
        # All articles have titles
        rows.append(
            (
                source,
                title,
                clean_link(link),
                clean_text(entry.get("summary")),
                published_iso(entry),
                datetime.now(timezone.utc).isoformat(),
            )
        )
    return rows


def main():
    conn = init_db()
    total_new = 0
    for feed in load_feeds():
        # print(feed)
        source, url = feed["source"], feed["url"]
        if "example.com" in url:
            print(f"- skipping placeholder: {source}")
            continue
        print(f"- fetching {source}")
        rows = fetch_feed(source, url)
        # print(rows[0])
        # print("")
        # print(rows[1])
        # What should I put in the table?
    #     before = conn.total_changes
    #     conn.executemany(
    #         """
    #         INSERT OR IGNORE INTO articles
    #             (source, title, link, summary, published, fetched_at)
    #         VALUES (?, ?, ?, ?, ?, ?)
    #         """,
    #         rows,
    #     )
    #     conn.commit()
    #     new = conn.total_changes - before
    #     total_new += new
    #     print(f"  {len(rows)} in feed, {new} new")
    # count = conn.execute("SELECT COUNT(*) FROM articles").fetchone()[0]
    # print(f"\nDone. {total_new} new articles, {count} total in database.")
    conn.close()


if __name__ == "__main__":
    main()