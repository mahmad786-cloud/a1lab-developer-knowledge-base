import json
import math
import os
import re
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

SITE_URL = "https://forum.a1lab.tech"
MAIN_SITE_URL = "https://a1lab.tech"
API_BASE = f"{SITE_URL}/api/v3/post/list"
INDEXNOW_ENDPOINT = "https://api.indexnow.org/indexnow"
INDEXNOW_KEY = "a3071ef3c90e4c4f8dc77102aba3d500"
LINKS_PER_SHARD = 500
DIGEST_BATCH_SIZE = 10

DEVTO_API_URL = "https://" + "dev.to/api/articles"
HASHNODE_API_URL = "https://" + "gql.hashnode.com"

DEVTO_API_KEY = os.environ.get("DEVTO_API_KEY", "").strip()
HASHNODE_TOKEN = os.environ.get("HASHNODE_TOKEN", "").strip()
HASHNODE_PUB_ID = os.environ.get("HASHNODE_PUB_ID", "").strip()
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
                "User-Agent": "A1Lab-KnowledgeBase-Sync/4.0 (+https://forum.a1lab.tech)",
                "Accept": "application/json",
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


def load_state() -> dict:
    if STATE_FILE.exists():
        try:
            data = json.loads(STATE_FILE.read_text(encoding="utf-8"))
            data.setdefault("digested_ids", [])
            data.setdefault("hashnode_digested_ids", [])
            data.setdefault("digest_issue", 0)
            data.setdefault("hashnode_issue", 0)
            return data
        except Exception:
            pass
    return {
        "digested_ids": [],
        "hashnode_digested_ids": [],
        "digest_issue": 0,
        "hashnode_issue": 0,
    }


def save_state(state: dict) -> None:
    STATE_FILE.parent.mkdir(parents=True, exist_ok=True)
    STATE_FILE.write_text(json.dumps(state, indent=2), encoding="utf-8")


def submit_to_indexnow(urls: list[str]) -> None:
    if not INDEXNOW_KEY or not urls:
        return
    try:
        payload = json.dumps({
            "host": "forum.a1lab.tech",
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
                    "source": "A1Lab Developer Forum (forum.a1lab.tech)",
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
            f"Continuously updated index of **{len(recent_posts)}** curated programming questions, debugging guides, and system design discussions from **[A1Lab Developer Forum]({SITE_URL})** (part of **[A1Lab]({MAIN_SITE_URL})**).",
            "",
            f"- **Canonical Forum:** {SITE_URL}",
            f"- **Last Synced:** `{now_utc}`",
            f"- **Total Indexed Threads:** `{len(recent_posts)}`",
            "",
            "## Latest Technical Guides",
            "",
        ]
        for p in recent_posts[:50]:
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


def build_digest_markdown(issue_num: int, batch: list[dict], total_posts: int) -> tuple[str, str]:
    date_str = datetime.now(timezone.utc).strftime("%b %d, %Y")
    title = f"A1Lab Engineering Digest #{issue_num}: {len(batch)} New Developer Solutions & Code Guides ({date_str})"

    body = [
        f"Welcome to **Issue #{issue_num}** of the **A1Lab Engineering Digest** — a curated roundup of the latest programming solutions, debugging workflows, and architectural discussions from **[A1Lab Developer Forum]({SITE_URL})** (now indexing **{total_posts}+** technical guides).",
        "",
        "Each entry below includes a concise takeaway. Click any title to view the **full runnable code, step-by-step explanation, and community discussion** on the canonical forum thread.",
        "",
        "---",
        "",
    ]

    for idx, p in enumerate(batch, start=1):
        body.append(f"### {idx}. [{p['title']}]({p['url']})")
        body.append(f"**Category:** `{p['community']}` | **Published:** `{p['published']}`")
        if p["teaser"]:
            body.append(f"> {p['teaser']}")
        body.append(f"👉 **[Read Full Code & Solution on A1Lab Forum →]({p['url']})**")
        body.append("")

    body.extend([
        "---",
        "",
        f"### Explore More Engineering Resources",
        f"- **Browse All {total_posts}+ Technical Q&As:** [{SITE_URL}]({SITE_URL})",
        f"- **Developer Tools & Courses:** [{MAIN_SITE_URL}]({MAIN_SITE_URL})",
    ])

    return title, "\n".join(body).strip()


def publish_to_devto(title: str, markdown_body: str, canonical_url: str) -> bool:
    if not DEVTO_API_KEY:
        print("DEVTO_API_KEY not configured; skipping Dev.to.")
        return False

    payload = json.dumps({
        "article": {
            "title": title,
            "published": True,
            "body_markdown": markdown_body,
            "canonical_url": canonical_url,
            "tags": ["programming", "webdev", "javascript", "python"],
        }
    }).encode("utf-8")

    req = urllib.request.Request(
        DEVTO_API_URL,
        data=payload,
        headers={
            "Content-Type": "application/json",
            "api-key": DEVTO_API_KEY,
            "User-Agent": "A1Lab-Digest-Publisher/1.0",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=25) as resp:
            res = json.loads(resp.read().decode("utf-8"))
            print(f"Dev.to digest published: {res.get('url')}")
            return True
    except urllib.error.HTTPError as e:
        print(f"Dev.to publish failed ({e.code}): {e.read().decode('utf-8', errors='ignore')}")
        return False
    except Exception as e:
        print(f"Dev.to publish error: {e}")
        return False


def publish_to_hashnode(title: str, markdown_body: str, canonical_url: str) -> bool:
    if not HASHNODE_TOKEN or not HASHNODE_PUB_ID:
        print("Hashnode secrets not configured; skipping Hashnode.")
        return False

    query = """
    mutation PublishPost($input: PublishPostInput!) {
      publishPost(input: $input) {
        post {
          id
          url
        }
      }
    }
    """
    variables = {
        "input": {
            "title": title,
            "publicationId": HASHNODE_PUB_ID,
            "contentMarkdown": markdown_body,
            "originalArticleURL": canonical_url,
            "tags": [
                {"name": "Programming", "slug": "programming"},
                {"name": "Software Development", "slug": "software-development"},
                {"name": "Web Development", "slug": "web-development"},
            ],
        }
    }

    payload = json.dumps({"query": query, "variables": variables}).encode("utf-8")
    req = urllib.request.Request(
        HASHNODE_API_URL,
        data=payload,
        headers={
            "Content-Type": "application/json",
            "Accept": "application/json",
            "Authorization": HASHNODE_TOKEN,
            "User-Agent": "Mozilla/5.0 (compatible; A1LabBot/1.0; +[https://a1lab.tech](https://a1lab.tech))",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=25) as resp:
            raw_text = resp.read().decode("utf-8", errors="ignore").strip()
            if not raw_text:
                print(f"Hashnode returned empty body (HTTP {resp.status})")
                return False
            res = json.loads(raw_text)
            if "errors" in res:
                print(f"Hashnode GraphQL error: {res['errors']}")
                return False
            post_url = res.get("data", {}).get("publishPost", {}).get("post", {}).get("url")
            print(f"Hashnode digest published: {post_url}")
            return True
    except urllib.error.HTTPError as e:
        print(f"Hashnode publish failed ({e.code}): {e.read().decode('utf-8', errors='ignore')}")
        return False
    except Exception as e:
        print(f"Hashnode publish error: {e}")
        return False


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
        published = (post.get("published") or "")[:10]
        comments_count = counts.get("comments", 0)

        entry = {
            "id": pid,
            "title": title,
            "url": canonical_url,
            "teaser": teaser,
            "published": published,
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
                f"> Live Forum Category: **[{cname} on A1Lab Forum]({c_url})** | Guides in this part: **{len(chunk)}** / **{len(c_entries)}** | Last Synced: `{now_utc}`",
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
        f"An automatically synchronized technical index of actionable programming solutions, code examples, and developer discussions published on **[A1Lab Developer Forum]({SITE_URL})** (part of the **[A1Lab Ecosystem]({MAIN_SITE_URL})**).",
        "",
        f"[![Explore Forum](https://img.shields.io/badge/A1Lab_Forum-forum.a1lab.tech-04AA6D?style=flat-square)]({SITE_URL}) "
        f"[![Courses & Tools](https://img.shields.io/badge/Main_Platform-a1lab.tech-111827?style=flat-square)]({MAIN_SITE_URL}) "
        f"[![Indexed Guides](https://img.shields.io/badge/Indexed_Guides-{total_posts}-0A66C2?style=flat-square)]({SITE_URL})",
        "",
        f"> **Auto-Synced Every 6 Hours** | Last Updated: `{now_utc}` | Full runnable code & discussions: [{SITE_URL}]({SITE_URL})",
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
        lines.append(f"- **{cname} ({len(c_entries)} Guides):** {shard_links} — [Live Forum]({c_url})")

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
        lines.append(f"View all **{len(c_entries)} guides** in **[docs/{first_shard}](docs/{first_shard})** or live on **[{cname} Forum]({c_url})**:")
        lines.append("")
        for p in c_entries[:20]:
            lines.append(f"- **[{p['title']}]({p['url']})** *({p['published']})*")
            if p["teaser"]:
                lines.append(f"  > {p['teaser']}")
        lines.append("")

    Path("README.md").write_text("\n".join(lines).strip() + "\n", encoding="utf-8")

    llms_lines = [
        "# A1Lab Developer Forum — Curated Technical Knowledge Index",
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
    print(f"Successfully synced {total_posts} posts across {len(by_community)} communities.")

    submit_to_indexnow([p["url"] for p in recent_posts])
    sync_to_huggingface(recent_posts, now_utc)

    state = load_state()
    state_changed = False

    # 1. Dev.to Digest
    devto_ids = set(state.get("digested_ids", []))
    devto_undigested = [p for p in reversed(recent_posts) if p["id"] not in devto_ids]
    if len(devto_undigested) >= DIGEST_BATCH_SIZE:
        batch = devto_undigested[:DIGEST_BATCH_SIZE]
        next_issue = int(state.get("digest_issue", 0)) + 1
        digest_title, digest_md = build_digest_markdown(next_issue, batch, total_posts)
        if publish_to_devto(digest_title, digest_md, batch[0]["url"]):
            for item in batch:
                devto_ids.add(item["id"])
            state["digested_ids"] = sorted(devto_ids)
            state["digest_issue"] = next_issue
            state_changed = True
            print(f"Dev.to Digest Issue #{next_issue} recorded ({len(batch)} posts).")
    else:
        print(f"Dev.to waiting for {DIGEST_BATCH_SIZE} new posts ({len(devto_undigested)} queued).")

    # 2. Hashnode Digest (independent queue so missed issues catch up automatically)
    hn_ids = set(state.get("hashnode_digested_ids", []))
    hn_undigested = [p for p in reversed(recent_posts) if p["id"] not in hn_ids]
    if len(hn_undigested) >= DIGEST_BATCH_SIZE:
        batch = hn_undigested[:DIGEST_BATCH_SIZE]
        next_hn_issue = int(state.get("hashnode_issue", 0)) + 1
        digest_title, digest_md = build_digest_markdown(next_hn_issue, batch, total_posts)
        if publish_to_hashnode(digest_title, digest_md, batch[0]["url"]):
            for item in batch:
                hn_ids.add(item["id"])
            state["hashnode_digested_ids"] = sorted(hn_ids)
            state["hashnode_issue"] = next_hn_issue
            state_changed = True
            print(f"Hashnode Digest Issue #{next_hn_issue} recorded ({len(batch)} posts).")
    else:
        print(f"Hashnode waiting for {DIGEST_BATCH_SIZE} new posts ({len(hn_undigested)} queued).")

    if state_changed:
        save_state(state)


if __name__ == "__main__":
    main()
