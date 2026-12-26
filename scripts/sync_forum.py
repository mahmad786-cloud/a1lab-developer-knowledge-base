import csv
import html
import json
import math
import os
import re
import time
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from email.utils import format_datetime
from html.parser import HTMLParser
from pathlib import Path

SITE_URL = "https://community.a1lab.tech"
MAIN_SITE_URL = "https://a1lab.tech"
API_LATEST = f"{SITE_URL}/latest.json"
API_CATEGORIES = f"{SITE_URL}/categories.json"
INDEXNOW_ENDPOINT = "https://api.indexnow.org/indexnow"
INDEXNOW_KEY = "a3071ef3c90e4c4f8dc77102aba3d500"
LINKS_PER_SHARD = 500
DIGEST_BATCH_SIZE = 10
GITHUB_RAW_FEED_URL = "https://raw.githubusercontent.com/mahmad786-cloud/a1lab-developer-knowledge-base/main/feed.xml"
TELEGRAPH_API_BASE = "https://api.telegra.ph"

ZENODO_DOI = "10.5281/zenodo.25614170"
ZENODO_URL = f"https://doi.org/{ZENODO_DOI}"
FIGSHARE_KB_DOI = "10.6084/m9.figshare.35492131"
FIGSHARE_KB_URL = f"https://doi.org/{FIGSHARE_KB_DOI}"
FIGSHARE_LR_DOI = "10.6084/m9.figshare.35492134"
FIGSHARE_LR_URL = f"https://doi.org/{FIGSHARE_LR_DOI}"
SOURCEFORGE_URL = "https://sourceforge.net/projects/a1lab-developer-knowledge-base/"

# A1Lab main tutorials source (GitHub raw course indexes — Legal excluded)
TUTORIALS_REPO_RAW = "https://raw.githubusercontent.com/mahmad786-cloud/a1lab-learning-resources/main"
TUTORIAL_COURSES = [
    ("python-course-index.md", "Python", "python"),
    ("javascript-course-index.md", "JavaScript", "javascript"),
    ("c-course-index.md", "C", "c"),
    ("cpp-course-index.md", "C++", "cpp"),
    ("html-course-index.md", "HTML", "html"),
    ("sql-course-index.md", "SQL", "sql"),
    ("css-course-index.md", "CSS", "css"),
    ("react-course-index.md", "React", "react"),
    ("nextjs-course-index.md", "Next.js", "nextjs"),
    ("java-course-index.md", "Java", "java"),
]
TUTORIAL_ID_START = 10001
PAGE_CACHE_FILE = Path("data/page_meta.json")

HF_TOKEN = os.environ.get("HF_TOKEN", "").strip()
HF_DATASET_REPO = os.environ.get("HF_DATASET_REPO", "").strip()

STATE_FILE = Path("data/syndication_state.json")

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
    "Accept": "application/json, text/plain, */*",
    "Accept-Language": "en-US,en;q=0.9",
    "Referer": f"{SITE_URL}/",
}


def fetch_json(url: str) -> dict:
    req = urllib.request.Request(url, headers=HEADERS)
    with urllib.request.urlopen(req, timeout=30) as resp:
        return json.loads(resp.read().decode("utf-8"))


def fetch_text(url: str) -> str:
    req = urllib.request.Request(url, headers=HEADERS)
    with urllib.request.urlopen(req, timeout=30) as resp:
        return resp.read().decode("utf-8")


def clean_text(raw: str, max_len: int = 180) -> str:
    """Strips HTML tags, decodes entities like &hellip;, and flattens whitespace."""
    if not raw:
        return ""
    text = re.sub(r"<[^>]+>", " ", raw)
    text = html.unescape(text)
    text = re.sub(r"\s+", " ", text).strip()
    if len(text) <= max_len:
        return text
    return text[:max_len].rsplit(" ", 1)[0].rstrip(" ,;:") + "..."


def plural_guide(n: int) -> str:
    return f"{n} guide" if n == 1 else f"{n} guides"


def normalize_url(url: str) -> str:
    """Lowercases scheme, host, and path to prevent /C vs /c duplicates."""
    parsed = urllib.parse.urlsplit(url.strip())
    return urllib.parse.urlunsplit((
        parsed.scheme.lower(),
        parsed.netloc.lower(),
        parsed.path.lower().rstrip("/"),
        parsed.query,
        "",
    ))


class PageMeta(HTMLParser):
    """Reads <title>, meta description and canonical link from a lesson page."""

    def __init__(self) -> None:
        super().__init__()
        self.title = ""
        self.description = ""
        self.canonical = ""
        self._in_title = False

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "title" and not self.title:
            self._in_title = True
        elif tag == "meta" and (a.get("name") or "").lower() == "description":
            self.description = a.get("content") or ""
        elif tag == "link" and (a.get("rel") or "").lower() == "canonical":
            self.canonical = a.get("href") or ""

    def handle_endtag(self, tag):
        if tag == "title":
            self._in_title = False

    def handle_data(self, data):
        if self._in_title:
            self.title += data


def fetch_page_meta(url: str) -> dict:
    parser = PageMeta()
    parser.feed(fetch_text(url))
    canonical = parser.canonical
    if not canonical.lower().startswith(f"{MAIN_SITE_URL}/"):
        canonical = url
    return {
        "title": clean_text(parser.title.split("|")[0], max_len=180),
        "teaser": clean_text(parser.description, max_len=180),
        "url": normalize_url(canonical),
    }


def fetch_a1lab_tutorials() -> list[dict]:
    """Reads lesson links from the course indexes, then real titles from each page."""
    cache: dict = {}
    if PAGE_CACHE_FILE.exists():
        cache = json.loads(PAGE_CACHE_FILE.read_text(encoding="utf-8"))

    tutorials: list[dict] = []
    seen_urls: set[str] = set()
    now = datetime.now(timezone.utc)
    next_id = max((v["id"] for v in cache.values()), default=TUTORIAL_ID_START - 1) + 1
    link_pattern = re.compile(r"\]\((https?://a1lab\.tech/[^)\s]+)\)", re.IGNORECASE)

    for filename, cname, cslug in TUTORIAL_COURSES:
        try:
            content = fetch_text(f"{TUTORIALS_REPO_RAW}/courses/{filename}")
        except Exception as e:
            print(f"Tutorial fetch skipped for {filename}: {e}")
            continue

        for raw_link in link_pattern.findall(content):
            link = normalize_url(raw_link)
            path = urllib.parse.urlsplit(link).path
            # Lesson pages only: /course/lesson
            if not path.startswith(f"/{cslug}/"):
                continue

            entry = cache.get(link)
            if entry is None:
                try:
                    meta = fetch_page_meta(link)
                    time.sleep(0.3)
                except Exception as e:
                    print(f"Page skipped: {link}: {e}")
                    continue
                if not meta["title"]:
                    print(f"No title, skipped: {link}")
                    continue
                entry = {**meta, "id": next_id, "first_seen": now.isoformat()}
                cache[link] = entry
                next_id += 1

            if entry["url"] in seen_urls:
                continue
            seen_urls.add(entry["url"])

            title = entry["title"]
            tutorials.append({
                "id": entry["id"],
                "title": title if cname.lower() in title.lower() else f"{cname}: {title}",
                "url": entry["url"],
                "teaser": entry["teaser"],
                "published": entry["first_seen"][:10],
                "published_iso": entry["first_seen"],
                "community": cname,
                "community_slug": cslug,
                "community_url": f"{MAIN_SITE_URL}/{cslug}",
                "comments": 0,
                "source_label": "A1Lab Tutorials (https://a1lab.tech)",
                "is_community": False,
            })

    PAGE_CACHE_FILE.parent.mkdir(parents=True, exist_ok=True)
    PAGE_CACHE_FILE.write_text(json.dumps(cache, indent=1, ensure_ascii=False), encoding="utf-8")
    print(f"Fetched {len(tutorials)} tutorials.")
    return tutorials


def fetch_categories_map() -> dict[int, tuple[str, str]]:
    cat_map: dict[int, tuple[str, str]] = {}
    try:
        data = fetch_json(API_CATEGORIES)
        for cat in data.get("category_list", {}).get("categories", []):
            cid = cat.get("id")
            if cid is not None:
                cat_map[cid] = (
                    (cat.get("name") or "General").strip(),
                    (cat.get("slug") or "general").strip(),
                )
    except Exception as e:
        print(f"Category fetch skipped: {e}")
    return cat_map


def fetch_all_topics() -> list[dict]:
    all_topics = []
    seen_ids = set()
    page = 0

    while True:
        url = f"{API_LATEST}?page={page}"
        try:
            payload = fetch_json(url)
        except Exception as e:
            print(f"Error fetching page {page}: {e}")
            break

        topic_list = payload.get("topic_list", {})
        batch = topic_list.get("topics", [])
        if not batch:
            break

        new_in_batch = 0
        for topic in batch:
            tid = topic.get("id")
            if not tid or tid in seen_ids:
                continue
            if topic.get("unlisted"):
                continue
            seen_ids.add(tid)
            all_topics.append(topic)
            new_in_batch += 1

        if new_in_batch == 0 or not topic_list.get("more_topics_url"):
            break
        page += 1

    return all_topics


def export_structured_dataset(all_records: list[dict]) -> None:
    data_dir = Path("data")
    data_dir.mkdir(parents=True, exist_ok=True)

    csv_path = data_dir / "a1lab_developer_qa.csv"
    jsonl_path = data_dir / "a1lab_developer_qa.jsonl"

    fieldnames = [
        "id",
        "question",
        "summary",
        "category",
        "published_date",
        "canonical_url",
        "comments_count",
        "source",
    ]

    with csv_path.open("w", encoding="utf-8", newline="") as cf, jsonl_path.open(
        "w", encoding="utf-8"
    ) as jf:
        writer = csv.DictWriter(cf, fieldnames=fieldnames)
        writer.writeheader()
        for p in all_records:
            row = {
                "id": p["id"],
                "question": p["title"],
                "summary": p["teaser"] or p["title"],
                "category": p["community"],
                "published_date": p["published"],
                "canonical_url": p["url"],
                "comments_count": p["comments"],
                "source": p.get("source_label", "A1Lab Developer Community (https://community.a1lab.tech)"),
            }
            writer.writerow(row)
            jf.write(json.dumps(row, ensure_ascii=False) + "\n")

    print(f"Exported {len(all_records)} unified records to {csv_path} and {jsonl_path}.")


def generate_rss_feed(recent_posts: list[dict]) -> None:
    now_rfc = format_datetime(datetime.now(timezone.utc))
    items_xml = []

    for p in recent_posts[:30]:
        title_esc = html.escape(p["title"])
        url_esc = html.escape(p["url"])
        cat_esc = html.escape(p["community"])
        teaser_esc = html.escape(p["teaser"] or p["title"])
        desc_html = (
            f"<p>{teaser_esc}</p>"
            f"<p><strong>Category:</strong> {cat_esc}</p>"
            f"<p><a href=\"{url_esc}\">Read Full Runnable Code &amp; Solution on A1Lab Community &rarr;</a></p>"
        )
        try:
            dt = datetime.fromisoformat(p["published_iso"].replace("Z", "+00:00"))
            pub_rfc = format_datetime(dt)
        except Exception:
            pub_rfc = now_rfc

        items_xml.append(
            "    <item>\n"
            f"      <title>{title_esc}</title>\n"
            f"      <link>{url_esc}</link>\n"
            f"      <guid isPermaLink=\"true\">{url_esc}</guid>\n"
            f"      <category>{cat_esc}</category>\n"
            f"      <pubDate>{pub_rfc}</pubDate>\n"
            f"      <description><![CDATA[{desc_html}]]></description>\n"
            "    </item>"
        )

    rss_content = (
        "<?xml version=\"1.0\" encoding=\"UTF-8\"?>\n"
        "<rss version=\"2.0\" xmlns:atom=\"http://www.w3.org/2005/Atom\">\n"
        "  <channel>\n"
        "    <title>A1Lab Engineering Digest — Developer Q&amp;A</title>\n"
        f"    <link>{SITE_URL}</link>\n"
        f"    <atom:link href=\"{GITHUB_RAW_FEED_URL}\" rel=\"self\" type=\"application/rss+xml\" />\n"
        "    <description>Curated programming solutions, debugging guides, and system design discussions from A1Lab Developer Community.</description>\n"
        "    <language>en-us</language>\n"
        f"    <lastBuildDate>{now_rfc}</lastBuildDate>\n"
        + "\n".join(items_xml)
        + "\n  </channel>\n"
        "</rss>\n"
    )
    Path("feed.xml").write_text(rss_content, encoding="utf-8")


def load_state() -> dict:
    if STATE_FILE.exists():
        try:
            data = json.loads(STATE_FILE.read_text(encoding="utf-8"))
            data.setdefault("telegraph_token", "")
            data.setdefault("telegraph_digested_ids", [])
            data.setdefault("telegraph_issue", 0)
            data.setdefault("telegraph_pages", [])
            return data
        except Exception:
            pass
    return {
        "telegraph_token": "",
        "telegraph_digested_ids": [],
        "telegraph_issue": 0,
        "telegraph_pages": [],
    }


def save_state(state: dict) -> None:
    STATE_FILE.parent.mkdir(parents=True, exist_ok=True)
    STATE_FILE.write_text(json.dumps(state, indent=2), encoding="utf-8")


def telegraph_post(endpoint: str, params: dict) -> dict:
    encoded = urllib.parse.urlencode(params).encode("utf-8")
    req = urllib.request.Request(
        f"{TELEGRAPH_API_BASE}/{endpoint}",
        data=encoded,
        headers={
            "Content-Type": "application/x-www-form-urlencoded; charset=utf-8",
            "User-Agent": "A1Lab-KnowledgeBase-Sync/7.0",
        },
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=25) as resp:
        return json.loads(resp.read().decode("utf-8"))


def get_or_create_telegraph_token(state: dict) -> str:
    token = (state.get("telegraph_token") or "").strip()
    if token:
        return token
    res = telegraph_post(
        "createAccount",
        {
            "short_name": "A1Lab",
            "author_name": "A1Lab Developer Community",
            "author_url": SITE_URL,
        },
    )
    if res.get("ok"):
        token = res["result"]["access_token"]
        state["telegraph_token"] = token
        save_state(state)
        print("Created new Telegra.ph publishing account token.")
        return token
    raise RuntimeError(f"Telegra.ph account creation failed: {res}")


def publish_to_telegraph(token: str, issue_num: int, batch: list[dict], total_posts: int) -> str | None:
    date_str = datetime.now(timezone.utc).strftime("%b %d, %Y")
    title = f"A1Lab Engineering Digest #{issue_num}: {len(batch)} New Developer Solutions ({date_str})"

    nodes = [
        {
            "tag": "p",
            "children": [
                "Curated roundup of the latest programming solutions, debugging workflows, and code examples from ",
                {"tag": "a", "attrs": {"href": SITE_URL}, "children": ["A1Lab Developer Community"]},
                f" (now indexing {total_posts} technical guides).",
            ],
        },
        {"tag": "hr"},
    ]

    for idx, p in enumerate(batch, start=1):
        nodes.append({
            "tag": "h3",
            "children": [
                f"{idx}. ",
                {"tag": "a", "attrs": {"href": p["url"]}, "children": [p["title"]]},
            ],
        })
        nodes.append({
            "tag": "p",
            "children": [
                {"tag": "em", "children": [f"Category: {p['community']} | Published: {p['published']}"]},
            ],
        })
        if p["teaser"]:
            nodes.append({"tag": "blockquote", "children": [p["teaser"]]})
        nodes.append({
            "tag": "p",
            "children": [
                {
                    "tag": "strong",
                    "children": [
                        {
                            "tag": "a",
                            "attrs": {"href": p["url"]},
                            "children": ["Read Full Code & Solution on A1Lab Community →"],
                        }
                    ],
                }
            ],
        })

    nodes.extend([
        {"tag": "hr"},
        {
            "tag": "p",
            "children": [
                "Browse all ",
                {"tag": "a", "attrs": {"href": SITE_URL}, "children": [f"{total_posts} Technical Q&As"]},
                " or explore developer tools on ",
                {"tag": "a", "attrs": {"href": MAIN_SITE_URL}, "children": ["A1Lab"]},
                ".",
            ],
        },
    ])

    res = telegraph_post(
        "createPage",
        {
            "access_token": token,
            "title": title,
            "author_name": "A1Lab Developer Community",
            "author_url": SITE_URL,
            "content": json.dumps(nodes, ensure_ascii=False),
            "return_content": "false",
        },
    )
    if res.get("ok"):
        page_url = res["result"]["url"]
        print(f"Telegra.ph digest published: {page_url}")
        return page_url
    print(f"Telegra.ph publish error: {res}")
    return None


def submit_to_indexnow(urls: list[str]) -> None:
    if not INDEXNOW_KEY or not urls:
        return
    try:
        payload = json.dumps({
            "host": "community.a1lab.tech",
            "key": INDEXNOW_KEY,
            "keyLocation": f"{SITE_URL}/{INDEXNOW_KEY}.txt",
            "urlList": urls[:100],
        }).encode("utf-8")

        req = urllib.request.Request(
            INDEXNOW_ENDPOINT,
            data=payload,
            headers={"Content-Type": "application/json; charset=utf-8"},
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=20) as resp:
            print(f"IndexNow ping status: {resp.status} ({len(urls[:100])} URLs submitted)")
    except Exception as e:
        print(f"IndexNow ping skipped: {e}")


def sync_to_huggingface(all_records: list[dict], community_count: int, tutorial_count: int, now_utc: str) -> None:
    if not HF_TOKEN or not HF_DATASET_REPO:
        print("Hugging Face secrets not configured; skipping HF sync.")
        return

    try:
        from huggingface_hub import HfApi

        hf_dir = Path(".hf_build")
        hf_dir.mkdir(exist_ok=True)

        jsonl_path = hf_dir / "train.jsonl"
        with jsonl_path.open("w", encoding="utf-8") as f:
            for p in all_records:
                record = {
                    "id": p["id"],
                    "question": p["title"],
                    "summary": p["teaser"] or p["title"],
                    "category": p["community"],
                    "published_date": p["published"],
                    "canonical_url": p["url"],
                    "source": p.get("source_label", "A1Lab Developer Community (https://community.a1lab.tech)"),
                }
                f.write(json.dumps(record, ensure_ascii=False) + "\n")

        readme_lines = [
            "---",
            "license: cc-by-4.0",
            "task_categories:",
            "- text-retrieval",
            "language:",
            "- en",
            "tags:",
            "- programming",
            "- software-engineering",
            "- coding-tutorials",
            "- a1lab",
            "---",
            "",
            "# A1Lab: Learn to Code Step by Step",
            "",
            f"Titles, short summaries and links for **{tutorial_count}** beginner-friendly lessons on **[a1lab.tech]({MAIN_SITE_URL})**.",
            "",
            f"**[Start learning]({MAIN_SITE_URL})** · [Practice problems]({MAIN_SITE_URL}/problems) · [Community]({SITE_URL})",
            "",
            "## Courses",
            "",
        ]
        for _, cname, cslug in TUTORIAL_COURSES:
            lessons = [r for r in all_records if r["community"] == cname and not r["is_community"]]
            if lessons:
                readme_lines.append(f"- **[{cname}]({starter_url(cslug, lessons)})**: {len(lessons)} lessons")
        readme_lines.extend(["", f"Last updated: {now_utc}"])

        readme_path = hf_dir / "README.md"
        readme_path.write_text("\n".join(readme_lines).strip() + "\n", encoding="utf-8")

        api = HfApi(token=HF_TOKEN)
        api.upload_folder(
            folder_path=str(hf_dir),
            repo_id=HF_DATASET_REPO,
            repo_type="dataset",
            commit_message=f"chore: sync {len(all_records)} unified Q&A & tutorial records ({now_utc})",
        )
        print(f"Hugging Face dataset synced successfully: {HF_DATASET_REPO} ({len(all_records)} records)")
    except Exception as e:
        print(f"Hugging Face sync error: {e}")


def starter_url(cslug: str, lessons: list[dict]) -> str:
    """Returns the course's introduction lesson, or the course page if none is listed."""
    urls = {p["url"] for p in lessons}
    for name in ("introduction", f"introduction-to-{cslug}", f"{cslug}-introduction"):
        url = f"{MAIN_SITE_URL}/{cslug}/{name}"
        if url in urls:
            return url
    return f"{MAIN_SITE_URL}/{cslug}"


def build_readme(by_community: dict, recent_posts: list[dict], category_shard_map: dict, tutorial_count: int, now_utc: str) -> str:
    lines = [
        "# A1Lab: Learn to Code Step by Step",
        "",
        "Beginner-friendly programming tutorials with code examples. "
        "Pick a course, open the first lesson and start typing.",
        "",
        f"**[Start learning on a1lab.tech]({MAIN_SITE_URL})** · "
        f"[Practice problems]({MAIN_SITE_URL}/problems) · "
        f"[Ask the community]({SITE_URL})",
        "",
        "## Choose your course",
        "",
        "| Course | Lessons | Start here | Full lesson list |",
        "| :--- | ---: | :--- | :--- |",
    ]

    for _, cname, cslug in TUTORIAL_COURSES:
        lessons = [p for p in by_community.get(cname, []) if not p["is_community"]]
        if not lessons:
            continue
        parts = " · ".join(
            f"[Part {i + 1}](docs/{fname})" for i, fname in enumerate(category_shard_map[cname])
        )
        lines.append(f"| **{cname}** | {len(lessons)} | [Begin {cname}]({starter_url(cslug, lessons)}) | {parts} |")

    lines.extend([
        "",
        "## Not sure where to begin?",
        "",
        "- **I want to build web pages:** HTML, then CSS, then JavaScript",
        "- **I am new to programming:** Python",
        "- **I want to work with data:** SQL",
        "",
    ])

    if recent_posts:
        lines.extend(["## From the community", ""])
        for p in recent_posts[:10]:
            lines.append(f"- [{p['title']}]({p['url']})")
        lines.append("")

    lines.extend([
        "## About this repository",
        "",
        f"An automatically updated index of {tutorial_count} A1Lab lessons. "
        "Also available as [CSV](data/a1lab_developer_qa.csv), "
        "[JSONL](data/a1lab_developer_qa.jsonl), [RSS](feed.xml) and [llms.txt](llms.txt).",
        "",
        f"Archive: [Zenodo DOI]({ZENODO_URL}) · Last updated: {now_utc}",
    ])

    return "\n".join(lines).strip() + "\n"


def main() -> None:
    cat_map = fetch_categories_map()
    topics = fetch_all_topics()
    by_community: dict[str, list[dict]] = {}
    recent_posts: list[dict] = []

    for topic in topics:
        tid = topic["id"]
        title = clean_text(topic.get("title") or topic.get("fancy_title") or "", max_len=200)
        slug = (topic.get("slug") or "topic").strip()
        cid = topic.get("category_id")
        cname, cslug = cat_map.get(cid, ("General", "general"))

        canonical_url = f"{SITE_URL}/t/{slug}/{tid}"
        published_iso = topic.get("created_at") or ""
        published = published_iso[:10]
        comments_count = max(0, int(topic.get("posts_count", 1)) - 1)
        teaser = clean_text(topic.get("excerpt") or "", max_len=180)

        entry = {
            "id": tid,
            "title": title,
            "url": canonical_url,
            "teaser": teaser,
            "published": published,
            "published_iso": published_iso,
            "community": cname,
            "community_slug": cslug,
            "community_url": f"{SITE_URL}/c/{cslug}",
            "comments": comments_count,
            "source_label": "A1Lab Developer Community (https://community.a1lab.tech)",
            "is_community": True,
        }
        by_community.setdefault(cname, []).append(entry)
        recent_posts.append(entry)

    # Sort community posts newest first
    recent_posts.sort(key=lambda x: x["published_iso"], reverse=True)

    # Fetch main site tutorials and merge into unified dataset
    tutorials = fetch_a1lab_tutorials()
    all_records = recent_posts + tutorials

    for entry in tutorials:
        by_community.setdefault(entry["community"], []).append(entry)

    for cname in by_community:
        by_community[cname].sort(key=lambda x: x["published_iso"], reverse=True)

    total_posts = len(recent_posts)
    now_utc = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")

    docs_dir = Path("docs")
    docs_dir.mkdir(exist_ok=True)
    for old_file in docs_dir.glob("*.md"):
        old_file.unlink()

    category_shard_map: dict[str, list[str]] = {}

    for cname, c_entries in sorted(by_community.items()):
        cslug = c_entries[0]["community_slug"]
        c_url = c_entries[0]["community_url"]
        total_shards = max(1, math.ceil(len(c_entries) / LINKS_PER_SHARD))
        shard_files = []

        for shard_idx in range(total_shards):
            start = shard_idx * LINKS_PER_SHARD
            chunk = c_entries[start : start + LINKS_PER_SHARD]
            filename = f"{cslug}.md" if shard_idx == 0 else f"{cslug}-page-{shard_idx + 1}.md"
            shard_files.append(filename)

            cat_lines = [
                f"# 📂 {cname} — A1Lab Developer Knowledge Base (Part {shard_idx + 1}/{total_shards})",
                "",
                f"> Source: **[{cname} on A1Lab]({c_url})** | Showing **{plural_guide(len(chunk))}** / **{len(c_entries)}** | Last Synced: `{now_utc}`",
                "",
            ]
            if total_shards > 1:
                nav_links = []
                for idx in range(total_shards):
                    fname = f"{cslug}.md" if idx == 0 else f"{cslug}-page-{idx + 1}.md"
                    nav_links.append(f"[Part {idx + 1}]({fname})")
                cat_lines.append("**Parts:** " + " · ".join(nav_links))
                cat_lines.append("")

            cat_lines.extend(["---", ""])
            for p in chunk:
                cat_lines.append(f"- **[{p['title']}]({p['url']})** — `{p['published']}`")
                if p["teaser"]:
                    cat_lines.append(f"  > {p['teaser']}")
            (docs_dir / filename).write_text("\n".join(cat_lines).strip() + "\n", encoding="utf-8")

        category_shard_map[cname] = shard_files

    Path("README.md").write_text(
        build_readme(by_community, recent_posts, category_shard_map, len(tutorials), now_utc),
        encoding="utf-8",
    )

    llms_lines = [
        "# A1Lab Unified Technical Knowledge Index",
        f"> Community Source: {SITE_URL}",
        f"> Tutorials Platform: {MAIN_SITE_URL}",
        "",
        "## Canonical Q&A & Tutorial Links",
        "",
    ]
    for p in all_records:
        desc = f": {p['teaser']}" if p["teaser"] else ""
        llms_lines.append(f"- [{p['title']}]({p['url']}){desc}")

    Path("llms.txt").write_text("\n".join(llms_lines).strip() + "\n", encoding="utf-8")
    export_structured_dataset(all_records)
    generate_rss_feed(recent_posts)
    print(f"Successfully synced {total_posts} community topics + {len(tutorials)} tutorials across {len(by_community)} categories.")

    # IndexNow only receives community.a1lab.tech URLs to match host verification
    submit_to_indexnow([p["url"] for p in recent_posts])
    sync_to_huggingface(all_records, total_posts, len(tutorials), now_utc)

    # Telegra.ph Auto-Digest Publishing (community posts only)
    try:
        state = load_state()
        tg_ids = set(state.get("telegraph_digested_ids", []))
        tg_undigested = [p for p in reversed(recent_posts) if p["id"] not in tg_ids]

        if len(tg_undigested) >= DIGEST_BATCH_SIZE:
            token = get_or_create_telegraph_token(state)
            batch = tg_undigested[:DIGEST_BATCH_SIZE]
            next_issue = int(state.get("telegraph_issue", 0)) + 1
            page_url = publish_to_telegraph(token, next_issue, batch, total_posts)
            if page_url:
                for item in batch:
                    tg_ids.add(item["id"])
                state["telegraph_digested_ids"] = sorted(tg_ids)
                state["telegraph_issue"] = next_issue
                state.setdefault("telegraph_pages", []).append(page_url)
                save_state(state)
                print(f"Telegra.ph Digest Issue #{next_issue} saved ({len(batch)} posts).")
        else:
            print(f"Telegra.ph waiting for {DIGEST_BATCH_SIZE} new posts ({len(tg_undigested)} queued).")
    except Exception as e:
        print(f"Telegra.ph sync skipped: {e}")


if __name__ == "__main__":
    main()
