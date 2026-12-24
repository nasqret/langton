"""Prove every board in data/boards.json and store what was found.

Writes data/certificates/<id>.json: the certificate that fold.check verifies,
the facts it measured, and what happens when any one square is left out.

    python3 tools/certify.py            all boards
    python3 tools/certify.py 12 15      only these
"""

import json
import os
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from fold import Highway, Rejected, search, settles

ROOT = Path(__file__).resolve().parents[1]


def without(job):
    """Outcome when the i-th square is left out."""
    board, i = job
    fewer = dict(board, black=[c for j, c in enumerate(board["black"]) if j != i])
    try:
        search(fewer)
        return {"square": board["black"][i], "ends": "spiral"}
    except Highway as found:
        return {"square": board["black"][i], "ends": "highway", "from": found.onset}
    except Rejected:
        return {"square": board["black"][i], "ends": "undecided"}


def compact(value):
    """JSON with one line per top-level entry and short nested lists."""
    lines = []
    for key, v in value.items():
        if isinstance(v, list) and v and isinstance(v[0], dict):
            body = ",\n  ".join(json.dumps(x) for x in v)
            lines.append(f' "{key}": [\n  {body}\n ]')
        else:
            lines.append(f' "{key}": {json.dumps(v)}')
    return "{\n" + ",\n".join(lines) + "\n}\n"


def main(wanted):
    boards = json.loads((ROOT / "data/boards.json").read_text())["boards"]
    out = ROOT / "data/certificates"
    out.mkdir(exist_ok=True)
    failed = 0
    with ProcessPoolExecutor(max(1, (os.cpu_count() or 2) // 2)) as pool:
        for b in boards:
            if wanted and b["id"] not in wanted:
                continue
            try:
                cert, facts = search(b)
            except Rejected as why:
                print(b["id"], "NOT PROVED:", why)
                failed += 1
                continue
            facts["settles"] = settles(b, cert)
            gone = list(pool.map(without, [(b, i) for i in range(b["count"])], chunksize=8))
            keep = sum(g["ends"] == "highway" for g in gone)
            facts["needed"] = keep
            data = {"id": b["id"], "facts": facts, "from": cert["from"],
                    "band_x": cert["band_x"], "band_y": cert["band_y"],
                    "segments": cert["segments"], "without": gone}
            (out / f"{b['id']}.json").write_text(compact(data))
            print(f"{b['id']}: proved from step {cert['from']}, settles at {facts['settles']}, "
                  f"{keep} of {b['count']} squares needed")
    return failed


if __name__ == "__main__":
    sys.exit(1 if main(set(sys.argv[1:])) else 0)
