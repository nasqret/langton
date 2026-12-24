"""Look for new results on the web.

    python3 tools/watch.py             sweep, update data/leads.json, write data/watch.json
    python3 tools/watch.py --dry       sweep and print, change nothing
    python3 tools/watch.py --full      look into every repository again

data/leads.json is kept in the repository. Each lead is a page somebody
published, with a status: "new" until a person has read it, then "reviewed" or
"ignored". data/watch.json describes the last sweep and is only published.

A repository that was read before and has new commits since becomes "new" again,
with "changed": the time of the last commit. New results are sometimes only
described in words, in a file that was there before.

Coordinates found in repositories, abstracts and posts are tested with
fold.check, so "best" is a fact and not a claim: such a start exists there. Who
found it, and when, still needs a reader.

A source that does not answer is reported and skipped. GitHub is read through
the gh tool, which uses GH_TOKEN or the login of the person running this.
"""

import html
import json
import re
import subprocess
import sys
import time
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from pathlib import Path

from extract import candidates, certify

ROOT = Path(__file__).resolve().parents[1]
LEADS, WATCH = ROOT / "data/leads.json", ROOT / "data/watch.json"
LIVE = "https://nasqret.github.io/langton/data/watch.json"
SINCE = "2026-12-16"                    # the first start without a highway
KNOWN = """Peiyuan-Cai gtjmpaamgdgtpdj hggy6frdch-hue SyntaxDavi chw5gvkd82-cpu
           404RubberDuck Mutsu-Saki-841 imfinn To-marigi blueprint202609 ykawagu1
           kehao95 oliverboersma""".split()
OURS = {"nasqret/langton"}
READABLE = {".json", ".txt", ".csv", ".tsv", ".md", ".tex", ".lean", ".py", ".rle", ".cells",
            ".js", ".ts", ".html", ".c", ".cpp", ".rs", ".jl", ".nb", ".wl", ".yaml", ".yml", ".toml"}
TOPIC = re.compile(r"langton|\bant\b.{0,80}highway|highway.{0,80}\bant\b", re.I | re.S)
RESULT = re.compile(r"highway|spiral|black (?:squares?|cells?)|\bseeds?\b|non-periodic|aperiodic", re.I)
COUNT = re.compile(r"\b(\d{1,2})(?:[- ](?:black|starting|initial|live))?[- ](?:squares?|cells?)\b", re.I)


# --- reading -----------------------------------------------------------------

def fetch(url, tries=2):
    request = urllib.request.Request(url, headers={"User-Agent": "langton-sweep/1.0", "Accept": "*/*"})
    for left in range(tries - 1, -1, -1):
        try:
            with urllib.request.urlopen(request, timeout=30) as answer:
                return answer.read(4_000_000).decode("utf-8", "replace")
        except OSError:
            if not left:
                raise
            time.sleep(3)


def load(url):
    return json.loads(fetch(url))


def github(path, **query):
    if query:
        path += "?" + urllib.parse.urlencode(query)
    run = subprocess.run(["gh", "api", path], capture_output=True, text=True, timeout=60)
    if run.returncode:
        raise OSError((run.stderr or run.stdout).strip().splitlines()[-1][:120])
    return json.loads(run.stdout)


def plain(markup):
    return html.unescape(re.sub(r"<[^>]+>", " ", markup or ""))


def item(url, title, text="", when="", **more):
    return {"url": url, "title": " ".join(title.split())[:160], "text": f"{title}\n{text}", "when": when, **more}


# --- the sources ---------------------------------------------------------------

def hexagon():
    return [item(f"https://hexagonmath.org/abs/{w['identifier']}v{w['versionNumber']}", w["title"],
                 w["abstract"] + "\n" + (w.get("comments") or ""), w["publishedAt"])
            for w in load("https://hexagonmath.org/api/v1/works?q=Langton")["works"]]


def aixiv():
    page = load("https://aixiv.online/api/v1/problems/langtons-ant-highway-conjecture?format=json")
    grouped = {}
    for r in page["results"]:
        grouped.setdefault(r["url"], []).append(r)
    return [item(url, rs[0]["title"], "\n".join(r["statement"] for r in rs), rs[0]["date"])
            for url, rs in grouped.items()]


def wolfram():
    base = "https://community.wolfram.com"
    posts = load(f"{base}/t/langtons-ant-the-expanding-spiral-seed-is-down-to-236-black-squares/28919.json")
    out = [item(f"{base}/t/{p['topic_slug']}/{p['topic_id']}/{p['post_number']}", f"Post by {p['name']}",
                plain(p["cooked"]), p["created_at"], thread=True) for p in posts["post_stream"]["posts"]]
    found = load(f"{base}/search.json?q=" + urllib.parse.quote("langton ant order:latest"))
    topics = {t["id"]: t for t in found.get("topics", [])}
    for p in found.get("posts", []):
        t = topics.get(p["topic_id"], {})
        if t.get("id") != 28919:
            out.append(item(f"{base}/t/{t.get('slug', 'topic')}/{p['topic_id']}/{p['post_number']}",
                            t.get("title", ""), p.get("blurb", ""), p["created_at"]))
    return out


def arxiv():
    query = urllib.parse.urlencode({"search_query": 'all:"langton\'s ant" OR all:"langton ant"',
                                    "sortBy": "submittedDate", "sortOrder": "descending", "max_results": 25})
    atom = "{http://www.w3.org/2005/Atom}"
    return [item(e.findtext(f"{atom}id").replace("http://", "https://"), e.findtext(f"{atom}title"),
                 e.findtext(f"{atom}summary"), e.findtext(f"{atom}published"))
            for e in ET.fromstring(fetch(f"https://export.arxiv.org/api/query?{query}")).iter(f"{atom}entry")]


def zenodo():
    found = load("https://zenodo.org/api/records?q=" + urllib.parse.quote('langton AND (highway OR ant OR "black squares")')
                 + "&sort=mostrecent&size=25")
    return [item(f"https://zenodo.org/records/{r['id']}", r["title"], plain(r["metadata"].get("description")), r["created"])
            for r in found["hits"]["hits"]]


def hacker_news():
    since = int(datetime.fromisoformat(SINCE + "T00:00:00+00:00").timestamp())
    found = load('https://hn.algolia.com/api/v1/search_by_date?query=%22langton%27s%20ant%22&hitsPerPage=50'
                 f"&numericFilters=created_at_i%3E{since}")
    return [item(f"https://news.ycombinator.com/item?id={h['objectID']}", h.get("title") or h.get("story_title") or "Comment",
                 plain(h.get("comment_text") or h.get("story_text") or "") + "\n" + (h.get("url") or ""), h["created_at"])
            for h in found["hits"]]


def stack_exchange():
    out = []
    for site, home in (("mathoverflow.net", "https://mathoverflow.net"), ("math", "https://math.stackexchange.com")):
        found = load("https://api.stackexchange.com/2.3/search/excerpts?order=desc&sort=creation&q=langton%27s%20ant"
                     f"&site={site}&pagesize=25")
        for r in found.get("items", []):
            key = r.get("answer_id") or r["question_id"]
            out.append(item(f"{home}/{'a' if r.get('answer_id') else 'q'}/{key}", plain(r["title"]), plain(r["body"]),
                            datetime.fromtimestamp(r["creation_date"], timezone.utc).isoformat()))
    return out


def repositories():
    """Public repositories about the ant that changed since the first example."""
    found = {}
    for query in (f"langton ant pushed:>={SINCE}", f"langton in:name,description,topics created:>={SINCE}",
                  f"ant highway pushed:>={SINCE} in:name,description"):
        for r in github("search/repositories", q=query, sort="updated", per_page=60)["items"]:
            found[r["full_name"]] = r
    for user in KNOWN:
        for r in github(f"users/{user}/repos", sort="pushed", per_page=20):
            if TOPIC.search(f"{r['full_name']} {r['description'] or ''}".replace("-", " ")):
                found[r["full_name"]] = r
    return [item(r["html_url"], r["full_name"], r["description"] or "", r["pushed_at"], repo=r["full_name"], fork=r["fork"])
            for r in found.values() if not r["private"] and r["full_name"] not in OURS and r["pushed_at"] >= SINCE]


def conversations():
    """What other people write in our own repository, and issues about the ant anywhere on GitHub."""
    ours = next(iter(OURS))
    out, mine = [], {ours.split("/")[0], "github-actions[bot]"}
    for i in github(f"repos/{ours}/issues", state="all", since=SINCE + "T00:00:00Z", per_page=100):
        if i["user"]["login"] not in mine:
            out.append(item(i["html_url"], f"Issue #{i['number']} by {i['user']['login']}",
                            f"{i['title']}\n{i['body'] or ''}", i["created_at"], thread=True))
    for c in github(f"repos/{ours}/issues/comments", sort="created", direction="desc", per_page=100):
        if c["user"]["login"] not in mine:
            out.append(item(c["html_url"], f"Answer by {c['user']['login']} in our repository", c["body"] or "",
                            c["created_at"], thread=True))
    for i in github("search/issues", q=f"langton ant is:issue created:>={SINCE}", per_page=100)["items"]:
        repo = i["repository_url"].split("repos/", 1)[1]
        if repo not in OURS:
            out.append(item(i["html_url"], f"Issue by {i['user']['login']} in {repo}", f"{i['title']}\n{i['body'] or ''}", i["created_at"], elsewhere=True))
    return out


SOURCES = [
    ("GitHub repositories", "https://github.com/search?q=langton+ant&type=repositories&s=updated", repositories),
    ("GitHub issues and answers to us", "https://github.com/nasqret/langton/issues", conversations),
    ("Hexagon", "https://hexagonmath.org/search?q=Langton", hexagon),
    ("aiXiv problem page", "https://aixiv.online/problems/langtons-ant-highway-conjecture", aixiv),
    ("Wolfram Community", "https://community.wolfram.com/t/langtons-ant-the-expanding-spiral-seed-is-down-to-236-black-squares/28919", wolfram),
    ("arXiv", "https://arxiv.org/search/?query=%22langton%27s+ant%22&searchtype=all&order=-announced_date_first", arxiv),
    ("Zenodo", "https://zenodo.org/search?q=langton%20ant&sort=mostrecent", zenodo),
    ("Hacker News", "https://hn.algolia.com/?query=%22langton%27s%20ant%22&sort=byDate", hacker_news),
    ("MathOverflow and Mathematics Stack Exchange", "https://mathoverflow.net/search?q=langton%27s+ant", stack_exchange),
]


# --- looking inside --------------------------------------------------------------

def files_of(repo, limit=60):
    """The readable files of a repository, likeliest first."""
    tree = github(f"repos/{repo}/git/trees/HEAD", recursive=1)
    files = [f for f in tree["tree"] if f["type"] == "blob" and f.get("size", 0) <= 400_000
             and Path(f["path"]).suffix.lower() in READABLE]
    hot = re.compile(r"seed|cell|board|black|start|config|readme|spiral|counterex|\d\d", re.I)
    files.sort(key=lambda f: (not hot.search(f["path"]), f["path"].count("/"), f["size"]))
    base = f"https://raw.githubusercontent.com/{repo}/{tree['sha']}/"
    return [base + urllib.parse.quote(f["path"]) for f in files[:limit]]


def quiet(function, *args):
    try:
        return function(*args)
    except (OSError, ValueError, KeyError, subprocess.SubprocessError):
        return None


def smallest(boards, seconds=75):
    """The first candidate, smallest first, that passes the check."""
    boards = sorted(set(boards), key=lambda f: (len(f.black), sorted(f.black)))[:600]
    if not boards:
        return None
    end = time.time() + seconds
    with ProcessPoolExecutor(4) as pool:
        for at in range(0, len(boards), 8):
            if time.time() > end:
                break
            for board in pool.map(certify, boards[at:at + 8]):
                if board:
                    return board
    return None


def examine(entry):
    texts = [entry["text"]]
    if entry.get("repo"):
        urls = quiet(files_of, entry["repo"]) or []
        with ThreadPoolExecutor(8) as pool:
            texts += [t for t in pool.map(lambda u: quiet(fetch, u), urls) if t]
    return smallest(f for t in texts for f in candidates(t))


def relevant(entry):
    if entry["when"][:10] < SINCE:
        return False
    if entry.get("repo"):
        return not entry["fork"]
    return bool(entry.get("thread") or (TOPIC.search(entry["text"]) and RESULT.search(entry["text"])))


# --- one sweep ----------------------------------------------------------------------

def sweep(leads, seen, record, full=False):
    """Return (report, new versions of the changed leads, repositories seen)."""
    now = datetime.now(timezone.utc).replace(microsecond=0)
    known = {l["url"]: l for l in leads}
    report, changed, pushed = [], [], dict(seen)

    def ask(source):
        name, url, read = source
        try:
            return name, url, read(), None
        except Exception as why:                     # one broken source must not stop the others
            return name, url, [], f"{type(why).__name__}: {why}"[:140]

    with ThreadPoolExecutor(len(SOURCES)) as pool:
        answers = list(pool.map(ask, SOURCES))
    for name, url, entries, error in answers:
        entries = [x for x in entries if relevant(x)]
        report.append({"name": name, "url": url, "ok": error is None, "items": len(entries), "error": error})
        for x in entries:
            lead = known.get(x["url"])
            if x.get("repo"):
                if not full and pushed.get(x["repo"]) == x["when"]:
                    continue
            elif lead and not full:
                continue
            board = examine(x)
            best = len(board["black"]) if board else None
            if x.get("repo"):
                pushed[x["repo"]] = x["when"]
                # A repository is news when it holds a proved start under 100, or is about this question.
                if not lead and not best and not RESULT.search(x["text"]):
                    continue
            mentions = [int(n) for n in COUNT.findall(x["text"]) if 4 <= int(n) < record]
            if x.get("elsewhere") and not best and not mentions:         # talk about the ant, but no start in it
                continue
            better = best and best < ((lead or {}).get("best") or 100)
            # Known repositories with results: report every change, somebody has to read it.
            again = bool(lead and x.get("repo") and lead["status"] != "ignored" and lead.get("best") and x["when"] > lead["seen"])
            if lead and not better and not again:
                continue
            if again and not better:
                best, board = lead["best"], None
            fresh = {"url": x["url"], "title": x["title"], "source": name, "seen": now.isoformat().replace("+00:00", "Z"),
                     "status": "new", "best": best}
            if again:
                fresh["changed"] = x["when"]
            if board and best <= record:
                fresh["board"] = board
            if mentions:
                fresh["mentions"] = min(mentions)
            changed.append(fresh)
    return {"time": now.isoformat().replace("+00:00", "Z"), "sources": report}, changed, pushed


def main():
    dry, full = "--dry" in sys.argv, "--full" in sys.argv
    leads = json.loads(LEADS.read_text())["leads"] if LEADS.exists() else []
    boards = json.loads((ROOT / "data/boards.json").read_text())["boards"]
    record = min(b["count"] for b in boards if b["visibility"] == "public")
    try:
        seen = load(LIVE).get("repositories", {})
    except (OSError, ValueError):
        seen = json.loads(WATCH.read_text()).get("repositories", {}) if WATCH.exists() else {}
    report, changed, pushed = sweep(leads, seen, record, full)
    for s in report["sources"]:
        print(f"{s['name']}: {s['items']} items" if s["ok"] else f"{s['name']}: NOT REACHED, {s['error']}")
    for c in changed:
        print(f"NEW {c['source']}: {c['url']} | {c['title']} | best proved start: {c['best']} | mentions: {c.get('mentions')}")
    if not changed:
        print("No new leads")
    if dry:
        return
    urls = {c["url"] for c in changed}
    if changed:
        leads = sorted([l for l in leads if l["url"] not in urls] + changed, key=lambda l: l["seen"], reverse=True)
        LEADS.write_text(json.dumps({"leads": leads}, ensure_ascii=False, indent=1) + "\n")
    WATCH.write_text(json.dumps(report | {"leads": leads, "repositories": pushed}, ensure_ascii=False, indent=1) + "\n")


if __name__ == "__main__":
    main()
