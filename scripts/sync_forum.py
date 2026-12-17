import csv
import html
import json
import math
import os
import re
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from email.utils import format_datetime
from pathlib import Path

SITE_URL = "https://community.a1lab.tech"
MAIN_SITE_URL = "https://a1lab.tech"
API_BASE = f"{SITE_URL}/api/v3/post/list"
INDEXNOW_ENDPOINT = "https://api.indexnow.org/indexnow"
INDEXNOW_KEY = "a3071ef3c90e4c4f8dc77102aba3d500"
LINKS_PER_SHARD = 500
DIGEST_BATCH_SIZE = 10
GITHUB_RAW_FEED_URL = "https://raw.githubusercontent.com/mahmad786-cloud/a1lab-developer-knowledge-base/main/feed.xml"
TELEGRAPH_API_BASE = "https://api.telegra.ph"

HF_TOKEN = os.environ.get("HF_TOKEN", "").strip()
HF_DATASET_REPO = os.environ.get("HF_DATASET_REPO", "").strip()

STATE_FILE = Path("data/syndication_state.json")

STOP_WORDS = {
    "a", "an", "the", "is", "are", "was", "were", "do", "does", "did",
    "how", "to", "in", "of", "for", "on", "with", "at", "by", "from",
    "and", "or", "can", "you", "your", "i", "we", "it", "this", "that",
    "what", "when", "where", "why", "which", "who", "as", "into", "about"
}


def make_canonical_slug(title: str) -> str:
    words = re.findall(r"[a-z0-9]+", title.lower())
    filtered = [w for w in words if w not in STOP_WORDS]
    chosen = filtered if len(filtered) >= 2 else words
    slug = "-".join(chosen)[:80].strip("-")
    return slug or "post"


def fetch_all_posts() -> list[dict]:
    all_posts = []
    seen_ids = set()
    page = 1

    while True:
        url = f"{API_BASE}?sort=New&limit=50&page={page}"
        req = urllib.request.Request(
            url,
            headers={
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
                "Accept": "application/json, text/plain, */*",
                "Accept-Language": "en-US,en;q=0.9",
                "Referer": f"{SITE_URL}/",
            },
        )
        with urllib.request.urlopen(req, timeout=30) as resp:
            payload = json.loads(resp.read().decode("utf-8"))

        batch = payload.get("posts", [])
        if not batch:
            break

        new_in_batch = 0
        for item in batch:
            post = item.get("post", {})
            pid = post.get("id")
            if not pid or pid in seen_ids:
                continue
            if post.get("removed") or post.get("deleted"):
                continue
            seen_ids.add(pid)
            all_posts.append(item)
            new_in_batch += 1

        if new_in_batch == 0 or len(batch) < 50:
            break
        page += 1

    return all_posts


def extract_clean_teaser(body: str, max_len: int = 210) -> str:
    for raw_line in body.splitlines():
        line = raw_line.strip()
        if not line or line.startswith(("#", "```", "---", "|", ">", "!", "- ", "* ")):
            continue
        clean = re.sub(r"`([^`]+)`", r"\1", line)
        clean = re.sub(r"\*\*([^*]+)\*\*", r"\1", clean)
        clean = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", clean)
        clean = re.sub(r"\s+", " ", clean).strip()
        if len(clean) < 35:
            continue
        if len(clean) <= max_len:
            return clean
        cut = clean[:max_len]
        last_period = cut.rfind(". ")
        if last_period > 80:
            return cut[: last_period + 1]
        return cut.rsplit(" ", 1)[0].rstrip(" ,;:") + "..."
    return ""


def export_structured_dataset(recent_posts: list[dict]) -> None:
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
        for p in recent_posts:
            row = {
                "id": p["id"],
                "question": p["title"],
                "summary": p["teaser"] or p["title"],
                "category": p["community"],
                "published_date": p["published"],
                "canonical_url": p["url"],
                "comments_count": p["comments"],
                "source": "A1Lab Developer Community ([https://community.a1lab.tech](https://community.a1lab.tech))",
            }
            writer.writerow(row)
            jf.write(json.dumps(row, ensure_ascii=False) + "\n")

    print(f"Exported {len(recent_posts)} records to {csv_path} and {jsonl_path}.")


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
        "<rss version=\"2.0\" xmlns:atom=\"[http://www.w3.org/2005/Atom](http://www.w3.org/2005/Atom)\">\n"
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
            "User-Agent": "A1Lab-KnowledgeBase-Sync/5.0",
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


def sync_to_huggingface(recent_posts: list[dict], now_utc: str) -> None:
    if not HF_TOKEN or not HF_DATASET_REPO:
        print("Hugging Face secrets not configured; skipping HF sync.")
        return

    try:
        from huggingface_hub import HfApi

        hf_dir = Path(".hf_build")
        hf_dir.mkdir(exist_ok=True)

        jsonl_path = hf_dir / "train.jsonl"
        with jsonl_path.open("w", encoding="utf-8") as f:
            for p in recent_posts:
                record = {
                    "id": p["id"],
                    "question": p["title"],
                    "summary": p["teaser"] or p["title"],
                    "category": p["community"],
                    "published_date": p["published"],
                    "canonical_url": p["url"],
                    "source": "A1Lab Developer Community (community.a1lab.tech)",
                }
                f.write(json.dumps(record, ensure_ascii=False) + "\n")

        readme_lines = [
            "---",
            "license: cc-by-4.0",
            "task_categories:",
            "- question-answering",
            "- text-retrieval",
            "language:",
            "- en",
            "tags:",
            "- programming",
            "- software-engineering",
            "- developer-qa",
            "- a1lab",
            "---",
            "",
            "# A1Lab Developer Q&A & Engineering Knowledge Dataset",
            "",
            f"Continuously updated index of **{len(recent_posts)}** curated programming questions, debugging guides, and system design discussions from **[A1Lab Developer Community]({SITE_URL})** (part of **[A1Lab]({MAIN_SITE_URL})**).",
            "",
            f"- **Canonical Community:** {SITE_URL}",
            f"- **Last Synced:** `{now_utc}`",
            f"- **Total Indexed Threads:** `{len(recent_posts)}`",
            "",
            "## All Indexed Technical Guides",
            "",
        ]
        for p in recent_posts:
            readme_lines.append(f"- **[{p['title']}]({p['url']})** *({p['community']}, {p['published']})*")
            if p["teaser"]:
                readme_lines.append(f"  - {p['teaser']}")

        readme_path = hf_dir / "README.md"
        readme_path.write_text("\n".join(readme_lines).strip() + "\n", encoding="utf-8")

        api = HfApi(token=HF_TOKEN)
        api.upload_folder(
            folder_path=str(hf_dir),
            repo_id=HF_DATASET_REPO,
            repo_type="dataset",
            commit_message=f"chore: sync {len(recent_posts)} developer Q&A threads ({now_utc})",
        )
        print(f"Hugging Face dataset synced successfully: {HF_DATASET_REPO} ({len(recent_posts)} records)")
    except Exception as e:
        print(f"Hugging Face sync error: {e}")


def main() -> None:
    items = fetch_all_posts()
    by_community: dict[str, list[dict]] = {}
    recent_posts: list[dict] = []

    for item in items:
        post = item.get("post", {})
        comm = item.get("community", {})
        counts = item.get("counts", {})

        pid = post["id"]
        title = (post.get("name") or "").strip()
        body = (post.get("body") or "").strip()
        cname = (comm.get("title") or comm.get("name") or "General").strip()
        cslug = (comm.get("name") or "general").strip()

        slug = make_canonical_slug(title)
        canonical_url = f"{SITE_URL}/post/{pid}/{slug}"
        teaser = extract_clean_teaser(body)
        published_iso = post.get("published") or ""
        published = published_iso[:10]
        comments_count = counts.get("comments", 0)

        entry = {
            "id": pid,
            "title": title,
            "url": canonical_url,
            "teaser": teaser,
            "published": published,
            "published_iso": published_iso,
            "community": cname,
            "community_slug": cslug,
            "community_url": f"{SITE_URL}/c/{cslug}",
            "comments": comments_count,
        }
        by_community.setdefault(cname, []).append(entry)
        recent_posts.append(entry)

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
                f"> Live Community Category: **[{cname} on A1Lab Community]({c_url})** | Guides in this part: **{len(chunk)}** / **{len(c_entries)}** | Last Synced: `{now_utc}`",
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
                cat_lines.append(f"- **[{p['title']}]({p['url']})** *({p['published']})*")
                if p["teaser"]:
                    cat_lines.append(f"  > {p['teaser']}")
            (docs_dir / filename).write_text("\n".join(cat_lines).strip() + "\n", encoding="utf-8")

        category_shard_map[cname] = shard_files

    lines = [
        "# 🚀 A1Lab Developer Knowledge Base — Live Q&A & Engineering Index",
        "",
        f"An automatically synchronized technical index of actionable programming solutions, code examples, and developer discussions published on **[A1Lab Developer Community]({SITE_URL})** (part of the **[A1Lab Ecosystem]({MAIN_SITE_URL})**).",
        "",
        f"[![Explore Community](https://img.shields.io/badge/A1Lab_Community-community.a1lab.tech-04AA6D?style=flat-square)]({SITE_URL}) "
        f"[![Courses & Tools](https://img.shields.io/badge/Main_Platform-a1lab.tech-111827?style=flat-square)]({MAIN_SITE_URL}) "
        f"[![Indexed Guides](https://img.shields.io/badge/Indexed_Guides-{total_posts}-0A66C2?style=flat-square)]({SITE_URL})",
        "",
        f"> **Auto-Synced Every 24 Hours** | Last Updated: `{now_utc}` | Full runnable code & discussions: [{SITE_URL}]({SITE_URL})",
        "",
        "---",
        "",
        "## 📌 Complete Knowledge Base Archives",
        "",
    ]

    for cname in sorted(by_community.keys()):
        c_entries = by_community[cname]
        c_url = c_entries[0]["community_url"]
        shard_links = " · ".join(
            f"[Part {i + 1}](docs/{fname})" for i, fname in enumerate(category_shard_map[cname])
        )
        lines.append(f"- **{cname} ({len(c_entries)} Guides):** {shard_links} — [Live Community]({c_url})")

    lines.extend([
        "",
        "---",
        "",
        "## 🆕 Latest 25 Published Technical Guides",
        "",
    ])

    for p in recent_posts[:25]:
        lines.append(f"- **[{p['title']}]({p['url']})** — *{p['community']}* (`{p['published']}`)")

    lines.extend(["", "---", ""])

    for cname in sorted(by_community.keys()):
        c_entries = by_community[cname]
        c_url = c_entries[0]["community_url"]
        first_shard = category_shard_map[cname][0]
        lines.append(f"## 📂 {cname}")
        lines.append("")
        lines.append(f"View all **{len(c_entries)} guides** in **[docs/{first_shard}](docs/{first_shard})** or live on **[{cname} Community]({c_url})**:")
        lines.append("")
        for p in c_entries[:20]:
            lines.append(f"- **[{p['title']}]({p['url']})** *({p['published']})*")
            if p["teaser"]:
                lines.append(f"  > {p['teaser']}")
        lines.append("")

    Path("README.md").write_text("\n".join(lines).strip() + "\n", encoding="utf-8")

    llms_lines = [
        "# A1Lab Developer Community — Curated Technical Knowledge Index",
        f"> Canonical Source: {SITE_URL}",
        f"> Ecosystem Platform: {MAIN_SITE_URL}",
        "",
        "## Canonical Q&A Threads",
        "",
    ]
    for p in recent_posts:
        desc = f": {p['teaser']}" if p["teaser"] else ""
        llms_lines.append(f"- [{p['title']}]({p['url']}){desc}")

    Path("llms.txt").write_text("\n".join(llms_lines).strip() + "\n", encoding="utf-8")
    export_structured_dataset(recent_posts)
    generate_rss_feed(recent_posts)
    print(f"Successfully synced {total_posts} posts across {len(by_community)} communities (feed.xml updated).")

    submit_to_indexnow([p["url"] for p in recent_posts])
    sync_to_huggingface(recent_posts, now_utc)

    # Telegra.ph Auto-Digest Publishing (100% Free, Zero Manual Key Required)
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
