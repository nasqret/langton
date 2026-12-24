"""Build the dashboard from data/ and site/.

    python3 tools/build.py              public site into build/public
    python3 tools/build.py --private    everything, with unpublished starts, into build/private

Only boards marked "visibility": "public" can reach the public build; the
script refuses to write it if anything else would end up there.
"""

import csv
import hashlib
import html
import io
import json
import re
import shutil
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA, SITE = ROOT / "data", ROOT / "site"
REPO = "https://github.com/nasqret/langton"
FACING = ["north", "east", "south", "west"]
WORDS = ("Zero One Two Three Four Five Six Seven Eight Nine Ten Eleven Twelve Thirteen "
         "Fourteen Fifteen Sixteen Seventeen Eighteen Nineteen Twenty").split()
DOUBLE_LAPS = 12


def e(text):
    return html.escape(str(text), quote=True)


def num(n):
    return f"{n:,}"


def minus(text):
    return str(text).replace("-", "−")


def words(n):
    return WORDS[n] if n < len(WORDS) else str(n)


def when(iso):
    return datetime.strptime(iso, "%Y-%m-%dT%H:%M:%SZ")


def day(iso, year=True):
    d = when(iso)
    return f"{d.day} {d:%B}" + (f" {d:%Y}" if year else "")


def link(url, label):
    return f'<a href="{e(url)}">{e(label)}</a>'


def load(private=False):
    boards = json.loads((DATA / "boards.json").read_text())["boards"]
    boards = [b for b in boards if private or b["visibility"] == "public"]
    boards.sort(key=lambda b: (b["count"], b["published"] or "9"))
    for b in boards:
        cert = json.loads((DATA / "certificates" / f"{b['id']}.json").read_text())
        b["facts"], b["without"] = cert["facts"], cert["without"]
        f = b["facts"]
        b["end"] = f["from"] + DOUBLE_LAPS * f["lap"] + 512 * DOUBLE_LAPS * (DOUBLE_LAPS - 1) // 2
        steps = [(0, "Step 0, the start"),
                 (f["settles"], f"Step {num(f['settles'])}, the pattern sets in"),
                 (f["from"], f"Step {num(f['from'])}, our check begins"),
                 (b["end"], f"Step {num(b['end'])}, twelve double laps later")]
        if f["settles"] == 0:
            steps[1] = (200, "Step 200, on the pattern from the start")
        b["chapters"] = [{"step": s, "label": t, "image": f"img/{b['id']}-{i}.png"} for i, (s, t) in enumerate(steps)]
    return boards


def seed_svg(b, attrs='aria-hidden="true"', fill="currentColor"):
    """The black squares of a start and the ant, fitted into a square."""
    xs = [x for x, _ in b["black"]] + [b["ant"][0]]
    ys = [y for _, y in b["black"]] + [b["ant"][1]]
    side = max(max(xs) - min(xs), max(ys) - min(ys)) + 1
    ox = min(xs) - (side - (max(xs) - min(xs) + 1)) / 2
    oy = max(ys) + (side - (max(ys) - min(ys) + 1)) / 2
    path = "".join(f"M{x - ox:g} {oy - y:g}h1v1h-1z" for x, y in b["black"])
    ax, ay = b["ant"][0] - ox + 0.5, oy - b["ant"][1] + 0.5
    ant = (f'<path d="M0-.42.36.36 0 .18-.36.36z" fill="#c1121c" '
           f'transform="translate({ax:g} {ay:g}) rotate({90 * b["heading"]})"/>') if side < 30 else ""
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {side:g} {side:g}" {attrs}>'
            f'<path fill="{fill}" d="{path}"/>{ant}</svg>')


# --- pieces of the page ----------------------------------------------------------

def sign(boards):
    """The start that settled the question, then the smallest starts."""
    def row(b, plate, chosen):
        date = day(b["published"], year=False) if b["published"] else "Not published"
        date += f", {e(b['more'])}" if b.get("more") else ""
        plate = f'<span class="plate">{plate}</span>' if plate else ""
        return (f'<a href="#{e(b["id"])}" data-board="{e(b["id"])}"{' aria-current="true"' if chosen else ""}>'
                f'{seed_svg(b)}<span class="who">{e(b["credit"])}{plate}<small>{date}</small></span>'
                f'<span class="num">{b["count"]}</span></a>')
    first = [row(b, "The first", False) for b in boards if b.get("first")]
    rest = [row(b, "Record" if i == 0 else "", i == 0)
            for i, b in enumerate(boards) if not b.get("first")]
    return "\n    ".join(["<h2>First start without a highway</h2>"] + first + ["<h2>Smallest starts since</h2>"] + rest)


def coordinates(b):
    return minus(", ".join(f"({x}, {y})" for x, y in b["black"]))


def detail(b, shown):
    f = b["facts"]
    onsets = [w["from"] for w in b["without"] if w["ends"] == "highway"]
    if f["needed"] == b["count"]:
        drop = (f"Every square matters. Remove any one of them and the ant is on the highway "
                f"after {num(min(onsets))} to {num(max(onsets))} steps.")
    else:
        drop = f"Of the {b['count']} squares, {b['count'] - f['needed']} can be removed one at a time without bringing the highway back."
    proofs = [f'<li>{link(f"data/certificates/{b["id"]}.json", "Certificate")} checked by our Python program and by your browser</li>']
    for p in b["proofs"]:
        told = ' class="told"' if p["kind"] == "lean-reported" else ""
        proofs.append(f"<li{told}>{link(p['url'], p['label'])}</li>")
    made = [f"Made with {e(b['tools'])}, as the author states." if b["tools"] else "The author does not say which tools were used."]
    if b["licence"]:
        made.append(e(b["licence"]) if b["licence"].endswith(".") else f"Licence of the original: {e(b['licence'])}.")
    date = f"{day(b['published'])}, {when(b['published']):%H:%M} UTC, on {e(b['where'])}" if b["published"] else "Not published"
    files = [link(f"data/boards/{b['id']}.json", "JSON"), link(f"data/boards/{b['id']}.csv", "CSV"),
             link(f"img/{b['id']}.svg", "Picture"), link(f"media/{b['id']}.mp4", "Video"), link(f"media/{b['id']}.gif", "GIF")]
    return f"""<article class="board" id="b{e(b['id'])}"{'' if shown else ' data-more'}>
  <h2>{b['count']} squares by {e(b['credit'])}</h2>
  <p>{date}</p>
  <div class="cols">
    <div>
      <h3>How it was found</h3>
      <p>{e(b['story'])}</p>
      <ul class="plain refs">{''.join(f'<li>{link(l["url"], l["label"])}</li>' for l in b['links'])}</ul>
      <p class="small">{' '.join(made)}</p>
    </div>
    <div>
      <h3>What the ant does</h3>
      <dl class="facts">
        <div><dt>Box of the start</dt><dd>{f['box'][0]} × {f['box'][1]}</dd></div>
        <div><dt>Ant</dt><dd>{minus(f"({b['ant'][0]}, {b['ant'][1]})")}, facing {FACING[b['heading']]}</dd></div>
        <div><dt>Pattern sets in at step</dt><dd>{num(f['settles'])}</dd></div>
        <div><dt>Black squares gained per double lap</dt><dd>{f['gain']}</dd></div>
        <div><dt>Extra steps per double lap</dt><dd>{f['lap_growth']}</dd></div>
      </dl>
    </div>
    <div>
      <h3>How we know it never ends</h3>
      <ul class="plain proofs">{''.join(proofs)}</ul>
      <button type="button" data-check="{e(b['id'])}">Check it now</button><output></output>
      <p class="small">{drop}</p>
    </div>
    <div>
      <h3>Black squares</h3>
      <p class="coords" id="c{e(b['id'])}" tabindex="0">{coordinates(b)}</p>
      <div class="row"><button type="button" data-copy="#c{e(b['id'])}">Copy</button>{' '.join(files)}</div>
    </div>
  </div>
</article>"""


def lane(boards, columns=24):
    best = boards[0]["count"]
    have = {b["count"] for b in boards}
    cells = []
    for n in range(columns):
        kind = "done" if n <= 3 else "open" if n < best else "none"
        small = "" if n in (0, 3, 4, best - 1, best, 15, 18, columns - 1) else " skip-small"
        cells.append(f'<li class="{kind}{small}">{"<i></i>" if n in have else ""}<span>{n}</span></li>')
    return (f'<div class="lane"><ol>{"".join(cells)}</ol>'
            f'<div style="grid-template-columns:4fr {best - 4}fr {columns - best}fr">'
            f"<p><b>Always a highway.</b> Proved for up to three squares.</p>"
            f"<p><b>Nobody knows.</b> No proof, no example.</p>"
            f"<p><b>A start without a highway exists</b> for {best} and every larger number. Black squares mark the starts above.</p></div></div>")


def lane_text(boards, people):
    def who(key, label):
        return link(people[key]["links"][0][1], label)
    best = boards[0]["count"]
    return (f"{who('ke', 'Hao Ke')} proved that one black square always leads to the highway, {who('imfinn', 'imfinn')} "
            f"did it for two and {who('qunxing', 'Qunxing')} for three. From {best} on every number is possible. The {best}-square walk "
            f"adds or removes one black square at each step and their number grows without limit, so it passes through every larger number, "
            f"and each board it passes is a start of its own.")


def compare(boards):
    rows = []
    for b in boards:
        f = b["facts"]
        kinds = {p["kind"] for p in b["proofs"]}
        checked = ["our program"] + (["paper"] if "paper" in kinds else []) + (["Lean"] if "lean" in kinds else [])
        if "lean-reported" in kinds:
            checked.append("Lean (reported)")
        date = f'{day(b["published"], year=False)}, {when(b["published"]):%H:%M}' if b["published"] else "Not published"
        cells = [(b["count"], f'<a href="#{e(b["id"])}" data-board="{e(b["id"])}">{b["count"]}</a>'),
                 (b["credit"], e(b["credit"])), (b["published"] or "9", date),
                 (f["box"][0] * f["box"][1], f"{f['box'][0]} × {f['box'][1]}"), (f["settles"], num(f["settles"])),
                 (f["gain"], f["gain"]), (b["count"] - f["needed"], b["count"] - f["needed"] or "none")]
        tds = "".join(f'<td data-value="{e(v)}">{t}</td>' for v, t in cells)
        text = ", ".join(checked)
        rows.append(f"      <tr>{tds}<td>{text[0].upper() + text[1:]}</td></tr>")
    return "\n".join(rows)


def twelve():
    """Title and thumbnails of all published starts with 12 squares."""
    data = json.loads((DATA / "twelve.json").read_text())
    cells = []
    for i, s in enumerate(data["starts"], 1):
        b = {"black": s["black"], "ant": [0, 0], "heading": 0}
        label = f"Start {i} by {s['by']}, pattern sets in at step {num(s['settles'])}"
        cells.append(f'<button type="button" data-start="{i - 1}" title="{e(label)}" aria-label="{e(label)}">{seed_svg(b)}</button>')
    return f"All {len(cells)} published starts with {data['count']} squares", "".join(cells)


def race(people):
    rows, last, out = json.loads((DATA / "race.json").read_text())["race"], None, []
    best = min(r["count"] for r in rows)
    for r in rows:
        if day(r["time"]) != last:
            if last:
                out.append("</ol>")
            last = day(r["time"])
            out.append(f"<h3>{day(r['time'], year=False)}</h3><ol>")
        full, rest = divmod(r["count"], 5)
        dots = f'<i class="dots" style="--c:{full}"></i>' + (f'<i class="dots" style="--c:1;--r:{rest}"></i>' if rest else "")
        kind = "also" if not r["record"] else "now" if r["count"] == best else ""
        note = f"<span>{e(r['note'])}</span>" if r["note"] else ""
        out.append(f'<li class="{kind}"><time datetime="{r["time"]}">{when(r["time"]):%H:%M}</time>'
                   f'<a href="{e(r["url"])}" title="{e(r["where"])}">{e(people[r["who"]]["short"])}</a><b>{r["count"]}</b>'
                   f'<div class="bar"><div class="stack" aria-hidden="true">{dots}</div>{note}</div></li>')
    first, final = when(rows[0]["time"]), when(max(rows, key=lambda r: (r["record"], r["time"]))["time"])
    days = (final.date() - first.date()).days
    title = f"From {rows[0]['count']} to {best} in {words(days).lower()} days"
    return title, f'<div class="race">{"".join(out)}</ol></div>'


def people_list(people):
    def entry(p):
        about = f"<small>{e(p['about'])}</small>" if p["about"] else ""
        return (f"<div{' class=first' if p['role'] == 'first' else ''}><h4>{e(p['name'])}{about}</h4><p>{e(p['did'])}</p>"
                f'<p class="refs">{"".join(link(u, t) for t, u in p["links"])}</p></div>')
    main = "".join(entry(p) for p in people.values() if p["role"] != "lower")
    low = "".join(entry(p) for p in people.values() if p["role"] == "lower")
    return (f'<div class="roll">{main}</div><h3>Proofs that small starts always reach the highway</h3>'
            f'<div class="roll">{low}</div>')


def links():
    groups = json.loads((DATA / "links.json").read_text())["groups"]
    return '<div class="groups">' + "".join(
        f"<section><h3>{e(g['title'])}</h3><ul class=\"plain\">"
        + "".join(f"<li>{link(u, t)}<span>{e(note)}</span></li>" for t, u, note in g["links"])
        + "</ul></section>" for g in groups) + "</div>"


# --- output ------------------------------------------------------------------------

def version():
    """Changes whenever a script or the stylesheet does, so browsers never mix old and new files."""
    files = sorted((SITE / "js").glob("*.js")) + [SITE / "site.css"]
    return hashlib.sha256(b"".join(f.read_bytes() for f in files)).hexdigest()[:10]


def page(boards, people, private):
    best = boards[0]
    title, rows = race(people)
    twelve_title, thumbs = twelve()
    small = min((b for b in boards if b["published"]), key=lambda b: b["facts"]["read"])
    data = [{"id": b["id"], "credit": b["credit"], "ant": b["ant"], "heading": b["heading"], "black": b["black"],
             "end": b["end"], "chapters": b["chapters"]} for b in boards]
    fields = {
        "description": ("In December 2026 Benjamin Gundersen found the first start from which Langton's ant never builds a highway. "
                        "Watch it and the smallest starts found since, see who found them and check every proof in your browser."),
        "private_notice": '<p class="private">Private build. It contains unpublished starts.</p>' if private else "",
        "best": best["id"],
        "sign": sign(boards).replace("\n    ", "\n    "),
        "details": "\n".join(detail(b, i == 0) for i, b in enumerate(boards)),
        "lane": lane(boards), "lane_text": lane_text(boards, people),
        "compare": compare(boards), "twelve_title": twelve_title, "twelve": thumbs, "race_title": title, "race": rows,
        "people": people_list(people), "links": links(), "repo": REPO,
        "fold_board": small["id"], "fold_count": small["count"],
        "footer_links": " ".join([link(REPO, "Source and data"), link("data/boards.json", "All starts as JSON"),
                                  link(f"{REPO}/blob/main/tools/fold.py", "The checking program")]),
    }
    raw = {"sign", "details", "lane", "lane_text", "compare", "twelve", "race", "people", "links", "private_notice", "footer_links"}
    text = (SITE / "page.html").read_text()
    for key, value in fields.items():
        text = text.replace("{{" + key + "}}", str(value) if key in raw else e(value))
    text = text.replace("{{boards_json}}", json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/"))
    assert "{{" not in text, text[text.index("{{"):][:60]
    text = text.replace('"site.css"', f'"site.css?v={version()}"').replace('"js/page.js"', f'"js/page.js?v={version()}"')
    if private:
        text = text.replace('class="sign"', 'class="sign long"')
    return text


def write(out, private):
    people = {p["id"]: p for p in json.loads((DATA / "people.json").read_text())["people"]}
    boards = load(private)
    keep = {"data/watch.json", "data/leads.json"}
    out.mkdir(parents=True, exist_ok=True)
    (out / "index.html").write_text(page(boards, people, private))
    (out / ".nojekyll").write_text("")
    sizes = ROOT / "sizes" / "index.html"
    if sizes.is_file():
        (out / "sizes").mkdir(exist_ok=True)
        shutil.copy(sizes, out / "sizes" / "index.html")
    for name in ("site.css", "mark.svg"):
        shutil.copy(SITE / name, out / name)
    (out / "js").mkdir(exist_ok=True)
    for f in (SITE / "js").glob("*.js"):
        (out / "js" / f.name).write_text(re.sub(r"'(\./[a-z]+\.js)'", rf"'\1?v={version()}'", f.read_text()))
    for sub in ("data/boards", "data/certificates", "img", "media"):
        (out / sub).mkdir(parents=True, exist_ok=True)
    fields = ["id", "count", "ant", "heading", "black", "credit", "published", "where", "source", "tools", "story", "proofs", "links", "licence"]
    listing = []
    for b in boards:
        entry = {k: b[k] for k in fields} | {"heading_name": FACING[b["heading"]], "facts": b["facts"]}
        listing.append(entry)
        (out / f"data/boards/{b['id']}.json").write_text(json.dumps(entry, ensure_ascii=False, indent=1) + "\n")
        text = io.StringIO()
        rows = csv.writer(text, lineterminator="\n")
        rows.writerow(["x", "y"])
        rows.writerows(b["black"])
        (out / f"data/boards/{b['id']}.csv").write_text(text.getvalue())
        shutil.copy(DATA / "certificates" / f"{b['id']}.json", out / f"data/certificates/{b['id']}.json")
        (out / f"img/{b['id']}.svg").write_text(seed_svg(b, 'role="img"', "#17191a") + "\n")
    (out / "data/boards.json").write_text(json.dumps(
        {"about": "Starts from which Langton's ant never builds a highway: the first one and those with fewer than 100 black squares. "
                  "White: turn right. Black: turn left. x grows to the east, y to the north. Headings 0 to 3 are north, east, south, west.",
         "boards": listing}, ensure_ascii=False, indent=1) + "\n")
    for name in ("race.json", "people.json", "links.json", "twelve.json"):
        shutil.copy(DATA / name, out / "data" / name)
    images = ROOT / "media"
    for b in boards:
        for f in [*images.glob(f"{b['id']}-[0-9].png")]:
            shutil.copy(f, out / "img" / f.name)
        for f in [images / f"{b['id']}.mp4", images / f"{b['id']}.gif"]:
            if f.exists():
                shutil.copy(f, out / "media" / f.name)
    if (images / "card.png").exists():
        shutil.copy(images / "card.png", out / "img/card.png")
    for name in keep:
        if not (out / name).exists() and (DATA / Path(name).name).exists():
            shutil.copy(DATA / Path(name).name, out / name)
    return boards


def guard(out):
    """Refuse a public build that mentions any unpublished start."""
    secret = [b for b in json.loads((DATA / "boards.json").read_text())["boards"] if b["visibility"] != "public"]
    bad = []
    for path in out.rglob("*"):
        if path.is_file() and ".git/" not in str(path.relative_to(out)) + "/":
            if any(path.name.split(".")[0].split("-")[0] == b["id"] for b in secret):
                bad.append(f"{path}: file for an unpublished start")
            if path.suffix in {".html", ".json", ".csv", ".js", ".md", ".svg", ".py", ".yml", ".lean", ".txt"}:
                text = path.read_text()
                squeezed = "".join(text.split())
                for b in secret:
                    first = ",".join(f"[{x},{y}]" for x, y in b["black"][:6])
                    other = ",".join(f"({x},{y})" for x, y in b["black"][:6])
                    if first in squeezed or other in squeezed or other in squeezed.replace("−", "-"):
                        bad.append(f"{path}: coordinates of the unpublished {b['id']}")
    if bad:
        sys.exit("Public build refused:\n" + "\n".join(bad))


if __name__ == "__main__":
    private = "--private" in sys.argv
    target = ROOT / "build" / ("private" if private else "public")
    if "--out" in sys.argv:
        target = Path(sys.argv[sys.argv.index("--out") + 1]).resolve()
    made = write(target, private)
    if not private:
        guard(target)
    print(f"{len(made)} starts written to {target}")
