"""The certificate checker: it must accept what is true and nothing else."""

import copy
import json
import random
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from ant import bits, walk  # noqa: E402
from fold import Highway, Rejected, check, fold1, lap_word, pull_back, search, settles  # noqa: E402

BOARDS = json.loads((ROOT / "data/boards.json").read_text())["boards"]
CERTS = {b["id"]: json.loads((ROOT / f"data/certificates/{b['id']}.json").read_text()) for b in BOARDS}


def parts(cert):
    return [(s["a"], s["k"], bits(s["word"])) for s in cert["segments"]]


class Certificates(unittest.TestCase):
    def test_every_board_passes_with_the_stored_facts(self):
        for b in BOARDS:
            with self.subTest(b["id"]):
                stored = dict(CERTS[b["id"]]["facts"])
                stored.pop("needed")
                facts = check(b, CERTS[b["id"]])
                facts["settles"] = settles(b, CERTS[b["id"]])
                self.assertEqual(facts, stored)
                self.assertEqual(facts["black"], b["count"])

    def test_pattern_predicts_ten_more_double_laps(self):
        """check looks at two double laps. Compare twelve with the real walk."""
        for b in BOARDS:
            with self.subTest(b["id"]):
                cert = CERTS[b["id"]]
                future = b"".join(lap_word(parts(cert), m) for m in range(12))
                turns, *_ = walk(b["black"], b["ant"], b["heading"], cert["from"] + len(future))
                self.assertEqual(bytes(turns[cert["from"]:]), future)

    def test_search_finds_the_same_certificate(self):
        for b in BOARDS[:6]:
            with self.subTest(b["id"]):
                cert, _ = search(b)
                self.assertEqual({k: cert[k] for k in ("from", "band_x", "band_y", "segments")},
                                 {k: CERTS[b["id"]][k] for k in ("from", "band_x", "band_y", "segments")})


class Tampering(unittest.TestCase):
    def refuse(self, board, cert):
        with self.assertRaises(Rejected):
            check(board, cert)

    def test_changed_certificates(self):
        rng = random.Random(3)
        for b in BOARDS[:5]:
            cert = CERTS[b["id"]]
            for i, s in enumerate(cert["segments"]):
                if s["word"]:
                    bad = copy.deepcopy(cert)
                    j = rng.randrange(len(s["word"]))
                    flipped = "R" if s["word"][j] == "L" else "L"
                    bad["segments"][i]["word"] = s["word"][:j] + flipped + s["word"][j + 1:]
                    self.refuse(b, bad)
                for key in "ak":
                    for d in (-1, 1):
                        bad = copy.deepcopy(cert)
                        bad["segments"][i][key] += d
                        self.refuse(b, bad)
            for d in (-104, -1, 1, 104):
                self.refuse(b, dict(cert, **{"from": cert["from"] + d}))

    def test_wrong_bands(self):
        for b in BOARDS[:5]:
            cert = CERTS[b["id"]]
            for band in ("band_x", "band_y"):
                lo, hi = cert[band]
                for other in ([lo - 8, hi], [lo, hi + 8], [lo + 8, hi + 8], [lo, lo + 3], [hi, lo]):
                    self.refuse(b, dict(cert, **{band: other}))

    def test_changed_boards(self):
        for b in BOARDS[:4]:
            cert = CERTS[b["id"]]
            for i in range(b["count"]):
                fewer = b["black"][:i] + b["black"][i + 1:]
                self.refuse(dict(b, black=fewer), cert)
            self.refuse(dict(b, black=b["black"] + [b["black"][0]]), cert)
            for h in range(1, 4):
                self.refuse(dict(b, heading=(b["heading"] + h) % 4), cert)

    def test_square_in_the_way_much_later(self):
        """A black square 300 away is met after hundreds of thousands of steps."""
        b = BOARDS[0]
        for far in ([300, 0], [0, 300], [-300, 5], [7, -300], [300, 300]):
            self.refuse(dict(b, black=b["black"] + [far]), CERTS[b["id"]])


class Pieces(unittest.TestCase):
    def test_pull_back(self):
        rng = random.Random(4)
        for _ in range(4000):
            lo = rng.randint(-20, 20)
            band = (lo, lo + rng.randint(4, 24))
            u = rng.randint(-30, 30)
            v = u + 4 * rng.randint(0, 8)
            want = [x for x in range(-90, 120) if u <= fold1(x, band) <= v and (fold1(x, band) - u) % 4 == 0]
            a, b = pull_back(u, v, band)
            self.assertEqual(want, list(range(a, b + 1, 4)))
            # Pulling back again moves the ends by the same amounts.
            a2, b2 = pull_back(a, b, band)
            self.assertEqual((a2 - a, b2 - b), (a - u, b - v))

    def test_highway_is_reported_as_such(self):
        with self.assertRaises(Highway) as found:
            search({"black": [], "ant": [0, 0], "heading": 0})
        self.assertEqual(found.exception.onset, 9_977)


if __name__ == "__main__":
    unittest.main()
