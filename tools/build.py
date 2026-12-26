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

from ant import STEP, walk

ROOT = Path(__file__).resolve().parents[1]
DATA, SITE = ROOT / "data", ROOT / "site"
REPO = "https://github.com/nasqret/langton"
THREAD = REPO + "/issues/1"                 # where everybody can talk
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


# --- a start for every number -----------------------------------------------------

BASE = "12"                                 # the start whose walk backwards passes through every number
BACK, HIGHEST = 1500, 210                   # what the picture shows: steps back, black squares
PLOT = (46, 14, 578, 372)                   # left, top, width, height


def backwards(board, steps):
    """The number of black squares 0, 1, 2, ... steps before a start.

    An ant that starts one square behind and faces the other way undoes the walk step by step,
    so its boards are the earlier boards.
    """
    (x, y), h = board["ant"], board["heading"]
    turns = walk(board["black"], (x - STEP[h][0], y - STEP[h][1]), (h + 2) % 4, steps)[0]
    counts = [len(board["black"])]
    for left in turns:
        counts.append(counts[-1] + (-1 if left else 1))
    return counts


def climb(boards):
    """The number of black squares on the way back, as a line. A script adds the slider and the board."""
    counts = backwards(next(b for b in boards if b["id"] == BASE), BACK)
    left, top, wide, high = PLOT

    def spot(t, n):
        return f"{left + wide * t / BACK:.1f} {top + high * (1 - n / HIGHEST):.1f}"

    lines = "".join(f'<path class="grid" d="M{spot(0, n)}L{spot(BACK, n)}"/><text x="{left - 8}" y="{spot(0, n).split()[1]}" dy="5" text-anchor="end">{n}</text>'
                    for n in (0, 50, 100, 150, 200))
    ticks = "".join(f'<text x="{spot(t, 0).split()[0]}" y="{top + high + 24}" text-anchor="{"end" if t == BACK else "middle"}"{' class="mid"' if t == 1000 else ""}>{num(t)}{" steps back" if t == BACK else ""}</text>' for t in (0, 500, 1000, 1500))
    x, y = spot(1425, 77).split()
    return (f'<svg id="climb" viewBox="0 0 640 432" role="img" data-plot="{left} {top} {wide} {high} {BACK} {HIGHEST}" '
            f'aria-label="The number of black squares starts at {counts[0]}, changes by one in every step and climbs without end. After {num(BACK)} steps back it is {counts[-1]}.">'
            f'{lines}{ticks}<path class="line" d="M{"L".join(spot(t, n) for t, n in enumerate(counts))}"/>'
            f'<text class="said" x="{x}" y="{y}" text-anchor="end">12 more every 104 steps</text><g id="climbed" hidden><path d="M0 0V999"/><circle r="6"/></g></svg>')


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
    best = boards[0]
    rest = [row(b, "Record" if (b["count"], b["published"]) == (best["count"], best["published"]) else "", b is best)
            for b in boards if not b.get("first")]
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


# --- one place for each number of squares --------------------------------------------

ROAD = 12              # at most so many numbers are drawn as a road, and at most so many pictures stand in a row
NEAR = 24              # up to here each start has a picture of its own
PLACES = {"github.com": "GitHub", "x.com": "X", "hexagonmath.org": "Hexagon",
          "community.wolfram.com": "Wolfram Community", "nasqret.github.io": "this page"}


def place(url):
    return PLACES[url.split("/")[2]]


def firsts(boards):
    """The first start for each number. A start with a new number takes its place at once."""
    rows = {r["count"]: r for r in json.loads((DATA / "firsts.json").read_text())["firsts"]}
    for b in boards:
        if b["published"] and b["count"] not in rows:
            rows[b["count"]] = {"count": b["count"], "kind": "start", "who": None, "credit": b["credit"],
                                "time": b["published"], "url": b["source"], "board": b["id"]}
    return [rows[n] for n in sorted(rows)]


def hundreds(rows):
    """The groups behind the first two dozen: 24 to 99, 100 to 199 and so on."""
    top = rows[-1]["count"]
    return [(max(n, NEAR), min(n + 99, top)) for n in range(0, top + 1, 100)]


def finder(r, people, key="name"):
    return people[r["who"]][key] if r["who"] else r["credit"]


def tell(r, people):
    """Where the start with this number comes from, in words, with its links."""
    n, name, kind = r["count"], finder(r, people), r["kind"]
    source = {"url": r["url"], "label": f"Source on {place(r['url'])}"}
    refs, shown = [source], r.get("squares")
    if kind == "ours":
        refs = [{"url": "#18", "label": "Our start with 18 squares"}] if n not in (13, 17, 20, 21, 23) else []
        made = (f"It extends our start with 18 squares." if refs else f"It came out of a computer search run with {r['tools']}.")
        text = f"We found nobody who had published a start with exactly {n} black squares, so we built this one by computer. {made}"
    elif kind == "log":
        text = f"{name} published the log of a long search. This board is one of its steps, on the way to a smaller start."
    elif n == 740:
        text = (f"{name} reported 219 boards that differ from the first start in a single square and never build a highway. "
                "We found no list of them. The board shown is the first start without one of its squares.")
    elif kind == "claim":
        text = {382: f"{name} named it as a step on the way from 385 squares to 236."}.get(
            n, f"{name} reported it as a variation of the start with 239 squares, made by swaps that remove two squares and add one.")
    else:
        text = f"{name} published this start."
    if shown == "naskrecki":
        text += " We found no list of its squares, so the board shown is one we built with the same number. It extends our start with 18 squares."
    elif shown and shown != "gundersen":
        text += f" We found no list of its squares, so the board shown is a step in the search log of {people[shown]['name']} with the same number."
        refs.append({"url": r["squares_url"], "label": "The board shown"})
    if "also" in r:
        o = r["also"]
        text += f" {people[o['who']]['name']} announced a start with the same number on {day(o['time'])}."
        refs.append({"url": o["url"], "label": f"{people[o['who']]['short']} on {place(o['url'])}"})
    return text, refs


def number(r, people):
    """Everything the page shows about one number, as a file of its own."""
    f, n = r["facts"], r["count"]
    text, refs = tell(r, people)
    end = f["from"] + DOUBLE_LAPS * f["lap"] + f["lap_growth"] * DOUBLE_LAPS * (DOUBLE_LAPS - 1) // 2
    steps = [(0, "Step 0, the start"), (f["settles"], f"Step {num(f['settles'])}, the pattern sets in"),
             (f["from"], f"Step {num(f['from'])}, our check begins"), (end, f"Step {num(end)}, twelve double laps later")]
    drop = (f"Every square matters. Remove any one of them and the ant is on the highway after {num(r['onsets'][0])} to {num(r['onsets'][1])} steps."
            if r["needed"] == n else f"Of the {n} squares, {n - r['needed']} can be removed one at a time without bringing the highway back.")
    drop += (f" On its whole walk, before and after this moment, the number of black squares never falls below {n}." if r["fewest"] == n else
             f" On its walk the ant also meets a board with {r['fewest']} black squares.")
    refs = refs + [{"url": f"sizes/#{n}", "label": f"{n} squares on the walk of the smallest start"}]
    shown = r.get("squares")
    credit = "built for this page" if r["kind"] == "ours" else finder(r, people)
    if shown and shown != "gundersen":
        credit += ", shown with a board " + ("built here" if shown == "naskrecki" else f"by {people[shown]['name']}")
    return {"count": n, "credit": credit,
            "title": f"{n} squares, built for this page" if r["kind"] == "ours" else
                     f"{n} squares, announced by {finder(r, people)}" if shown else f"{n} squares by {finder(r, people)}",
            "date": f"{day(r['time'])}, {when(r['time']):%H:%M} UTC, on {place(r['url'])}", "published": r["time"],
            "story": text, "links": refs, "drop": drop, "ant": r["ant"], "heading": r["heading"], "heading_name": FACING[r["heading"]],
            "black": r["black"], "facts": f, "certificate": r["certificate"], "end": end, "chapters": [{"step": s, "label": t} for s, t in steps]}


def slot(r, people, inner):
    """One place in the table: picture, number, finder, day."""
    n, ours = r["count"], r["kind"] == "ours"
    name = "Built here" if ours else finder(r, people, "short")
    kind = {"ours": "built for this page", "log": "a step in a published search log", "claim": "announced"}.get(r["kind"], "published")
    title = f"{n} squares, {kind}, {day(r['time'], year=False)}, {when(r['time']):%H:%M} UTC" + ("" if ours else f", {finder(r, people)}")
    board = f' data-board="{e(r["board"])}"' if "board" in r else ""
    cells = re.sub(r"(?<=[a-z])(?=\d)", "<wbr>", e(name))
    return (f'<li{" class=ours" if ours else ""}><a href="#{e(r.get("board", n))}" data-n="{n}"{board} title="{e(title)}">{inner}'
            f"<b>{n}</b><span>{cells}</span><small>{when(r['time']).day} {when(r['time']):%b}</small></a></li>")


def road(rows, boards, people):
    """The first numbers: always a highway, unknown, and from the record on a start for each."""
    have, best = {r["count"]: r for r in rows}, rows[0]["count"]
    proved = {0: ("Empty grid", None), 1: ("ke", "Hao Ke"), 2: ("imfinn", "imfinn"), 3: ("qunxing", "Qunxing")}
    cells = []
    for n in range(ROAD):
        if n in proved:
            key, name = proved[n]
            who = link(people[key]["links"][0][1], name) if name else key
            cells.append(f'<li class="done"><i></i><b>{n}</b><span>{who}</span></li>')
        elif n < best:
            cells.append(f'<li class="open"><i></i><b>{n}</b><span>Free</span></li>')
    by_id = {b["id"]: b for b in boards}
    near = "".join(slot(r, people, seed_svg(by_id[r["board"]] if "board" in r else r)) for r in rows if r["count"] < NEAR)
    here = sum(r["count"] < NEAR for r in rows)
    wide = here if here <= ROAD else (here + 1) // 2                # one row, or two of the same length
    free = words(best - 4).lower()
    smaller = "place is" if best == 5 else "places are"
    return (f'<ol class="road" style="--n:{len(cells)}">{"".join(cells)}</ol>\n'
            f'  <div class="under" style="--free:{len(cells) - 4}fr"><p><b>Always a highway.</b> Proved for one black square by Hao Ke, for two by imfinn and for three by Qunxing.</p>\n'
            f'  <div class="invite"><h3>These {free} {smaller} free</h3>'
            f"<p>Nobody has published a start with 4 to {best - 1} black squares that avoids the highway, or a proof that there is none. "
            f"Find one and the place carries your name.</p>"
            f"<p>Two hints: it does not fit into a 5 × 5 square together with the ant ({link(people['boersma']['links'][0][1], 'proof')}). "
            f"With six squares or fewer, it does not fit into the 13 × 13 box around the ant, with seven not into the 11 × 11 box, and with eight or nine not into the 9 × 9 box ({link(people['tomarigi']['links'][0][1], 'computer counts')}).</p>"
            f'<p class="row"><a class="go" href="#check">Check your start</a><a class="go" href="{REPO}/issues/new">Send it to us on GitHub</a>'
            f'<a class="go" href="{THREAD}">Talk to the others</a></p></div></div>\n'
            f'  <ol class="slots near" style="--n:{wide}">{near}</ol>')


def groups(rows, people):
    """The other numbers, a hundred at a time, closed until somebody opens them."""
    out = []
    for low, high in hundreds(rows):
        part = [r for r in rows if low <= r["count"] <= high]
        others = {}
        for r in part:
            if r["kind"] != "ours":
                others[r["who"]] = others.get(r["who"], 0) + 1
        said = [f"{k} by {people[w]['short']}" for w, k in sorted(others.items(), key=lambda z: -z[1])]
        said.append(f"{len(part) - sum(others.values())} built here")
        marks = "".join(f"M{r['count'] - low} 0h1v1h-1z" for r in part if r["kind"] != "ours")
        lines = high // 10 - low // 10 + 1
        cells = "".join(slot(r, people, f'<i style="--x:{r["count"] % 10};--y:{r["count"] // 10 - low // 10}"></i>') for r in part)
        out.append(f'<details><summary><b>{low} to {high}</b>'
                   f'<svg viewBox="0 0 {high - low + 1} 1" preserveAspectRatio="none" aria-hidden="true"><path d="{marks}"/></svg>'
                   f'<span>{", ".join(said)}</span></summary>'
                   f'<ol class="slots" style="--s:url(img/firsts-{low}.png);--l:{lines};--from:{low % 5 + 1 if low % 5 else 1}">{cells}</ol></details>')
    return "\n  ".join(out)


def sizes_folder():
    return next((d for d in (ROOT / "sizes", ROOT / "public/sizes") if d.exists()), None)


def theorem_link():
    """The page with the proof, as soon as it is there."""
    sizes = sizes_folder()
    there = sizes and (sizes / "proof/index.html").exists()
    return ('<a class="go" href="sizes/proof/">Read the proof</a>' if there else "") + '<a class="go" href="sizes/">See the boards from 12 to 741</a>'


def firsts_text(rows):
    ours = sum(r["kind"] == "ours" for r in rows)
    low, high = rows[0]["count"], rows[-1]["count"]
    return (f"Each place belongs to the first start published with exactly that many black squares. From {low} to {high} every place is taken: "
            f"{len(rows) - ours} by published starts, and {ours} by starts we built for this page because we found none. "
            f"Click a number to watch it and to see its squares, its source and its proof. "
            f"Past {high} the theorem above gives a start for every number.")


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


def published(name):
    """Title and thumbnails of all published starts with one number of squares, 10, 11 or 12."""
    data = json.loads((DATA / name).read_text())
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
        return (f"<div id=who-{p['id']}{' class=first' if p['role'] == 'first' else ''}><h4>{e(p['name'])}{about}</h4><p>{e(p['did'])}</p>"
                f'<p class="refs">{"".join(link(u, t) for t, u in p["links"])}</p></div>')
    main = "".join(entry(p) for p in people.values() if p["role"] != "lower")
    low = "".join(entry(p) for p in people.values() if p["role"] == "lower")
    return (f'<div class="roll">{main}</div><h3>Proofs about small starts, highways and the ant itself</h3>'
            f'<div class="roll">{low}</div>')


CHECKED = {"lean": "Lean", "native": "Lean", "program": "Program", "paper": "On paper"}


def since(text):
    """1992, 2026-12 or 2026-12-16 as people write it."""
    parts = text.split("-")
    if len(parts) == 1:
        return text
    d = datetime(int(parts[0]), int(parts[1]), int(parts[2]) if len(parts) == 3 else 1)
    return (f"{d.day} " if len(parts) == 3 else "") + f"{d:%b} {d:%Y}"


def also(items):
    return " and ".join(items)


def proved(boards):
    """The list of results. A new record joins it by itself."""
    data = json.loads((DATA / "results.json").read_text())
    best = min((b for b in boards if b["published"]), key=lambda b: (b["count"], b["published"]))
    rows = data["topics"][0]["results"]
    if best["count"] < min(int(r["id"]) for r in rows if r["id"].isdigit()):
        kinds = {p["kind"] for p in best["proofs"]}
        rows.insert(1, {"id": str(best["count"]), "says": f"{words(best['count'])} black squares are enough.", "by": [], "also": best["credit"],
                        "when": best["published"][:10], "how": "lean" if "lean" in kinds else "program", "links": [["Source", best["source"]]]})
    return data


def asked(boards):
    """The list of open questions, with the number of squares of the record filled in."""
    best = min(b["count"] for b in boards if b["published"])
    text = (DATA / "open.json").read_text()
    return json.loads(text.replace("{best}", str(best)).replace("{below}", str(best - 1)))


def results(boards, people):
    """What is proved: a table with a mark for how each proof was checked, and buttons to choose by it."""
    topics = proved(boards)["topics"]
    rows = [r for t in topics for r in t["results"]]
    total = {k: sum(CHECKED[r["how"]] == k for r in rows) for k in ("Lean", "Program", "On paper")}
    said = {"Lean": "Checked in Lean", "Program": "Checked by a program", "On paper": "On paper"}
    buttons = f'<button type="button" data-how="" aria-pressed="true">All {len(rows)}</button>' + "".join(
        f'<button type="button" data-how="{k}" aria-pressed="false">{said[k]} {n}</button>' for k, n in total.items())
    body = []
    for t in topics:
        about = f'<small>{e(t["about"])}</small>' if "about" in t else ""
        body.append(f'<tbody><tr><th colspan="4" scope="rowgroup">{e(t["title"])}{about}</th></tr>')
        for r in t["results"]:
            how = CHECKED[r["how"]]
            by = " ".join([also([f'<a href="#who-{w}">{e(people[w]["short"])}</a>' for w in r["by"]]), e(r.get("also", ""))]).strip()
            note = f'<small>{e(r["note"])}</small>' if "note" in r else ""
            extra = "<small>with compiled code</small>" if r["how"] == "native" else ""
            body.append(f'<tr id="proved-{e(r["id"])}" data-how="{how}"><td>{e(r["says"])}{note}</td><td>{by}<small>{since(r["when"])}</small></td>'
                        f'<td class="how {r["how"]}"><b>{how}</b>{extra}</td><td class="refs">{"".join(link(u, x) for x, u in r["links"])}</td></tr>')
        body.append("</tbody>")
    return (f'<div class="choose" role="group" aria-label="How the proof was checked">{buttons}</div>\n'
            f'  <table class="results"><thead><tr><th scope="col">Result</th><th scope="col">Proved by</th><th scope="col">Check</th><th scope="col">Source</th></tr></thead>'
            f'{"".join(body)}</table>')


def names(ids, people):
    return also([f'<a href="#who-{w}">{e(people[w]["short"])}</a>' for w in ids])


def questions(boards, people):
    """What is open, and what has been settled."""
    data = asked(boards)
    asks = "".join(
        f'<article id="open-{e(q["id"])}"><h3>{e(q["question"])}</h3><dl><dt>Known</dt><dd>{e(q["known"])}</dd><dt>Would settle it</dt><dd>{e(q["settle"])}</dd></dl>'
        f'<p class="refs">{"".join(link(u, t) for t, u in q["links"])}'
        + (f'<span>Asked by {names([q["asked"]], people)}</span>' if "asked" in q else "")
        + (f'<span>Working on it: {names(q["working"], people)}</span>' if "working" in q else "")
        + (f'<button type="button" data-watch="{e(q["watch"])}">Watch this start</button>' if "watch" in q else "") + "</p></article>"
        for q in data["open"])
    done = "".join(f'<li><b>{e(q["question"])}</b> {e(q["answer"])} {e(q["text"])} {since(q["when"])}. {link(q["link"][1], q["link"][0])}</li>' for q in data["settled"])
    asks += (f'<article class="invite"><h3>Your question</h3><p>What puzzles you about the ant? Do you know the answer to one of these questions, '
             f'or are you working on one? Tell the others, and your name goes next to it.</p><p class="row"><a class="go" href="{THREAD}">Open thread on GitHub</a></p></article>')
    return f'<div class="asks">{asks}</div>\n  <h3>Settled</h3><ul class="plain settled">{done}</ul>'


def busy(people):
    """The busy ant: for at most n squares within the distance R the slowest known start, and whether the number is final."""
    data = json.loads((DATA / "busy.json").read_text())
    final = {(n, r): x for x in data["exact"] for n in x["n"] for r in x["R"]}
    far = [max(max(abs(x), abs(y)) for x, y in s["black"]) for s in data["starts"]]
    head = "".join(f'<th scope="col">{r}</th>' for r in data["columns"])
    body = []
    for n in range(1, data["rows"] + 1):
        row = [f'<th scope="row">{n}</th>']
        for r in data["columns"]:
            i, s = max(((i, s) for i, s in enumerate(data["starts"]) if len(s["black"]) <= n and far[i] <= r), key=lambda z: (z[1]["steps"], -len(z[1]["black"])))
            sure = final.get((n, r))
            said = (f"{sure['how']}, {people[sure['by']]['name']}, {since(sure['when'])}. " if sure else "Open, the best so far. ") + f"Start by {people[s['by']]['name']}, {since(s['when'])}"
            row.append(f'<td{"" if sure else " class=open"}><button type="button" data-slow="{i}" title="{e(said)}">{"" if sure else "≥ "}{num(s["steps"])}</button>'
                       f'<small>{e(people[s["by"]]["short"])}</small></td>')
        body.append(f'<tr>{"".join(row)}</tr>')
    places, now = data["rows"] * len(data["columns"]), {}
    for x in data["counting"]:
        now.setdefault(x["by"], []).append(f"({x['n']}, {x['R']})")
    now = ", ".join(f"{' and '.join(v)} by {e(people[k]['name'])}" for k, v in now.items())
    return (f'<div class="scroll"><table class="busy"><thead><tr><th scope="col" rowspan="2">At most<br>n squares</th><th scope="colgroup" colspan="{len(data["columns"])}">None more than R rows or columns away</th></tr>'
            f'<tr>{head}</tr></thead><tbody>{"".join(body)}</tbody></table></div>\n'
            f'  <p class="note">Click a number to watch that start. A plain number is final: every start has been counted, or there is a proof. A number with ≥ is the best so far, and its place is open. {len(final)} of {places} places are final.{" Being counted now: " + now + "." if now else ""}</p>'), data["asked"]


def links(name="links"):
    groups = json.loads((DATA / f"{name}.json").read_text())["groups"]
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
    rows_n = firsts(boards)
    ten_title, tens = published("ten.json")
    eleven_title, elevens = published("eleven.json")
    twelve_title, twelves = published("twelve.json")
    small = min((b for b in boards if b["published"]), key=lambda b: b["facts"]["read"])
    slow, asked_by = busy(people)
    data = [{"id": b["id"], "credit": b["credit"], "ant": b["ant"], "heading": b["heading"], "black": b["black"],
             "end": b["end"], "chapters": b["chapters"]} for b in boards]
    fields = {
        "description": ("In December 2026 Benjamin Gundersen found the first start from which Langton's ant never builds a highway. "
                        "Watch it and the smallest starts found since, see who found them and check every proof in your browser."),
        "private_notice": '<p class="private">Private build. It contains unpublished starts.</p>' if private else "",
        "best": best["id"],
        "sign": sign(boards).replace("\n    ", "\n    "),
        "details": "\n".join(detail(b, i == 0) for i, b in enumerate(boards)),
        "firsts_text": firsts_text(rows_n), "road": road(rows_n, boards, people), "groups": groups(rows_n, people),
        "low": rows_n[0]["count"], "high": rows_n[-1]["count"],
        "compare": compare(boards), "ten_title": ten_title, "ten": tens, "eleven_title": eleven_title, "eleven": elevens, "twelve_title": twelve_title, "twelve": twelves, "race_title": title, "race": rows,
        "people": people_list(people), "links": links(), "mentions": links("mentions"), "mentions_read": since(json.loads((DATA / "mentions.json").read_text())["read"]), "climb": climb(boards), "results": results(boards, people), "open": questions(boards, people),
        "theorem_link": theorem_link(), "busy": slow, "busy_asked": asked_by, "repo": REPO, "thread": THREAD,
        "fold_board": small["id"], "fold_count": small["count"],
        "footer_links": " ".join([link(REPO, "Source and data"), link("data/boards.json", "All starts as JSON"),
                                  link(f"{REPO}/blob/main/tools/fold.py", "The checking program")]),
    }
    raw = {"sign", "details", "road", "groups", "compare", "ten", "eleven", "twelve", "race", "people", "links", "mentions", "private_notice", "footer_links",
           "climb", "results", "open", "theorem_link", "busy"}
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
    sizes = sizes_folder()
    if sizes:
        (out / "sizes").mkdir(exist_ok=True)
        shutil.copy(sizes / "index.html", out / "sizes/index.html")
        if (sizes / "proof").exists():
            shutil.copytree(sizes / "proof", out / "sizes/proof", dirs_exist_ok=True)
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
    for name in ("race.json", "people.json", "links.json", "ten.json", "eleven.json", "twelve.json", "firsts.json", "delay.json", "busy.json", "mentions.json"):
        shutil.copy(DATA / name, out / "data" / name)
    for name, data in (("results.json", proved(boards)), ("open.json", asked(boards))):
        (out / "data" / name).write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n")
    (out / "data/firsts").mkdir(exist_ok=True)
    for r in firsts(boards):
        if "board" not in r:
            (out / f"data/firsts/{r['count']}.json").write_text(json.dumps(number(r, people), ensure_ascii=False, separators=(",", ":")) + "\n")
    images = ROOT / "media"
    for b in boards:
        for f in [*images.glob(f"{b['id']}-[0-9].png")]:
            shutil.copy(f, out / "img" / f.name)
        for f in [images / f"{b['id']}.mp4", images / f"{b['id']}.gif"]:
            if f.exists():
                shutil.copy(f, out / "media" / f.name)
    for f in images.glob("firsts-*.png"):
        shutil.copy(f, out / "img" / f.name)
    if (images / "card.png").exists():
        shutil.copy(images / "card.png", out / "img/card.png")
    for name in keep:
        if not (out / name).exists() and (DATA / Path(name).name).exists():
            shutil.copy(DATA / Path(name).name, out / name)
    return boards


def guard(out):
    """Refuse a public build that mentions any unpublished start."""
    secret = [b for b in json.loads((DATA / "boards.json").read_text())["boards"] if b["visibility"] not in ("public", "table")]
    bad = []
    for path in out.rglob("*"):
        if path.is_file() and ".git/" not in str(path.relative_to(out)) + "/":
            if path.parent.name != "firsts" and any(path.name.split(".")[0].split("-")[0] == b["id"] for b in secret):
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
