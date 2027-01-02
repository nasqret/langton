"""The lists of results and open questions, and the walk behind the theorem for every number."""

import json
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import build  # noqa: E402
from ant import walk  # noqa: E402

PEOPLE = {p["id"]: p for p in json.loads((ROOT / "data/people.json").read_text())["people"]}
BOARDS = [b for b in json.loads((ROOT / "data/boards.json").read_text())["boards"] if b["visibility"] == "public"]
LOCAL = re.compile(r"#[a-z]+|sizes/(proof/)?|lean/(#p=library,[a-z-]+)?|ask/|spirals/(#[a-z]+)?")
PLACES = ({"few-squares/four.pdf", "few-squares/four-short.pdf"} | {f"#proved-{r['id']}" for t in json.loads((ROOT / "data/results.json").read_text())["topics"] for r in t["results"]}
          | {f"#open-{q['id']}" for q in json.loads((ROOT / "data/open.json").read_text())["open"]})


class Lists(unittest.TestCase):
    def links(self, pairs):
        self.assertTrue(pairs)
        for text, url in pairs:
            self.assertTrue(text.strip())
            self.assertTrue(url.startswith("https://") or LOCAL.fullmatch(url) or url in PLACES, url)
            if url.startswith("spirals/#"): self.assertIn(f'id="{url[9:]}"', (ROOT / "site/spirals/index.html").read_text())

    def test_results(self):
        rows = [r for t in build.proved(BOARDS)["topics"] for r in t["results"]]
        self.assertEqual(len({r["id"] for r in rows}), len(rows))
        for r in rows:
            with self.subTest(r["id"]):
                self.assertIn(r["how"], build.CHECKED)
                self.assertTrue(r["by"] or r["also"])
                self.assertLessEqual(set(r["by"]), set(PEOPLE))
                self.assertRegex(r["when"], r"^\d{4}(-\d\d(-\d\d)?)?$")
                self.assertTrue(r["says"].endswith("."))
                self.links(r["links"])
        page = build.results(BOARDS, PEOPLE)
        for r in rows:
            self.assertEqual(page.count(f'id="proved-{r["id"]}"'), 1)
        for old in [w for r in rows for w in r.get("was", [])]:   # merged entries: old links from the thread must still arrive
            self.assertNotIn(old, {r["id"] for r in rows})
            self.assertEqual(page.count(f'id="proved-{old}"'), 1)

    def test_chapters(self):
        topics = build.proved(BOARDS)["topics"]
        self.assertEqual(len({t["id"] for t in topics}), len(topics))
        for t in topics:
            self.assertTrue(t["title"] and t["about"].endswith("."))
            for _, url in t.get("links", []):
                self.assertTrue(url.startswith("https://") or LOCAL.fullmatch(url), url)
            lead = None
            for r in t["results"]:                      # a result folded under another one stands right behind it
                with self.subTest(r["id"]):
                    if "under" in r:
                        self.assertEqual(r["under"], lead["id"])
                        self.assertNotIn("more", r)
                    else:
                        self.assertTrue(lead is None or ("more" in lead) == parts, "the label tells what is folded")
                        lead = r
                    parts = "under" in r
            self.assertEqual("more" in lead, parts)
        page = build.results(BOARDS, PEOPLE)
        rows = [r for t in topics for r in t["results"]]
        self.assertEqual(page.count("<tbody data-topic"), sum("under" not in r for r in rows))
        self.assertEqual(page.count('class="part"') + page.count("class=part"), sum("under" in r for r in rows))
        self.assertEqual(page.count("<tbody"), page.count("</tbody>"))
        for how in build.CHECKED.values():              # the numbers on the buttons
            self.assertIn(f' {sum(build.CHECKED[r["how"]] == how for r in rows)}</button>', page.split(f'data-how="{how}"')[1][:90])

    def test_from_a_name_to_its_results(self):
        rows = [r for t in build.proved(BOARDS)["topics"] for r in t["results"]]
        page = build.people_list(PEOPLE)
        for p in PEOPLE.values():
            name = build.called(p)
            self.assertEqual(f'data-find="{name}"' in page, any(p["id"] in r["by"] or name in r["says"] + " " + r.get("note", "") for r in rows), name)
            self.assertTrue(all(w in p["name"] for w in name.split()), "the search looks for every word in the full name")

    def test_questions(self):
        data = build.asked(BOARDS)
        topics = {t["id"] for t in build.proved(BOARDS)["topics"]}
        self.assertNotIn("{", json.dumps(data).replace('{"', "").replace("{}", ""))
        self.assertEqual(len({q["id"] for q in data["open"]}), len(data["open"]))
        for q in data["open"]:
            with self.subTest(q["id"]):
                self.assertTrue(q["question"].endswith("?") and q["known"] and q["settle"])
                self.assertTrue(q["short"] and not q["short"].endswith("."))
                self.assertIn(q["topic"], topics)
                self.assertIn(q.get("asked", "cai"), PEOPLE)
                self.assertLessEqual(set(q.get("working", [])), set(PEOPLE))
                self.links(q["links"])
        for q in data["settled"]:
            self.links([q["link"]])
        page = build.questions(BOARDS, PEOPLE)
        for q in data["open"]:
            self.assertEqual(page.count(f'id="open-{q["id"]}"'), 1)

    def test_front_page(self):
        data, rows = json.loads((ROOT / "data/front.json").read_text()), {r["id"]: r for t in build.proved(BOARDS)["topics"] for r in t["results"]}
        self.assertEqual(data["record"], min(b["count"] for b in BOARDS))
        self.assertEqual([r["when"] for r in data["new"]], sorted((r["when"] for r in data["new"]), reverse=True))
        for r in data["show"]:
            self.assertTrue((ROOT / "site/tiles" / r["image"]).read_bytes().startswith(b"\x89PNG") and r["alt"])
        for r in data["new"] + data["main"] + data["show"]:
            with self.subTest(r["says"]):
                self.assertLessEqual(set(r["by"]), set(PEOPLE))
                self.assertTrue(r["link"] in PLACES | {"#busy", "#first", "lean/", "ask/", "spirals/"} | {f"#{b['id']}" for b in BOARDS}, r["link"])
        self.assertTrue(all("under" not in rows[r["link"][8:]] for r in data["main"] if r["link"].startswith("#proved-")))
        shown = build.front(BOARDS, PEOPLE)
        self.assertEqual(shown["asked"].count("<li>"), sum("front" in q for q in build.asked(BOARDS)["open"]))
        low = data["record"] - 1
        new = next(b for b in BOARDS if b["count"] == low + 1) | {"id": str(low), "count": low, "credit": "Somebody", "published": "2027-01-01T00:00:00Z"}
        self.assertIn(f"{build.words(low)} black squares are enough: a new record.", build.front([*BOARDS, new], PEOPLE)["new"])
        self.assertIn(f'href="#{low}"', build.front([*BOARDS, new], PEOPLE)["new"])

    def test_archive_has_every_result(self):
        page = build.history(BOARDS, PEOPLE)
        for t in build.proved(BOARDS)["topics"]:
            for r in t["results"]:
                self.assertEqual(page.count(f'href="#proved-{r["id"]}"'), 1)

    def test_every_link_inside_the_page_arrives(self):
        page = build.page(build.load(False), PEOPLE, False)
        ids = set(re.findall(r'\bid="?([^\s">]+)', page)) | {b["id"] for b in BOARDS} | {str(r["count"]) for r in build.firsts(BOARDS)}
        self.assertEqual({h for h in re.findall(r'href="#([^"]+)"', page) if h not in ids}, set())

    def test_mentions_and_links(self):
        for name in ("mentions", "links"):
            entries = [x for g in json.loads((ROOT / f"data/{name}.json").read_text())["groups"] for x in g["links"]]
            self.assertEqual(len({url for _, url, _ in entries}), len(entries))
            for text, url, note in entries:
                with self.subTest(url):
                    self.assertTrue(text.strip() and note.strip() and not note.endswith("."))
                    self.assertTrue(url.startswith("https://"))
                    self.assertIn(build.link(url, text).split(">")[1], build.links(name))

    def test_a_new_record_joins_by_itself(self):
        base = next(b for b in BOARDS if b["id"] == "12")
        low = min(b["count"] for b in BOARDS) - 1
        new = base | {"id": str(low), "count": low, "credit": "Somebody", "published": "2027-01-01T00:00:00Z", "source": "https://example.org/", "proofs": []}
        row = build.proved([*BOARDS, new])["topics"][0]["results"][1]
        self.assertEqual((row["says"], row["also"], row["how"]), (f"{build.words(low)} black squares are enough.", "Somebody", "program"))
        first = build.asked([*BOARDS, new])["open"][0]
        self.assertIn(f"between 5 and {low}", first["known"])
        self.assertIn(f"{low - 1} or fewer", first["settle"])


class EveryNumber(unittest.TestCase):
    """The finite part of the theorem, once more in Python."""

    def test_backwards(self):
        base = next(b for b in BOARDS if b["id"] == build.BASE)
        counts = build.backwards(base, 9000)
        self.assertEqual(counts[0], 12)
        self.assertTrue(all(abs(a - b) == 1 for a, b in zip(counts, counts[1:])))
        self.assertTrue(all(b == a + 12 for a, b in zip(counts[804:], counts[908:])))
        self.assertLessEqual(set(range(12, 742)), set(counts))

    def test_and_forwards_again(self):
        base = next(b for b in BOARDS if b["id"] == build.BASE)
        (x, y), h, n = base["ant"], base["heading"], 2000
        dx, dy = build.STEP[h]
        _, board, (u, v), g = walk(base["black"], (x - dx, y - dy), (h + 2) % 4, n)
        dx, dy = build.STEP[g]
        _, again, pos, heading = walk(board, (u - dx, v - dy), (g + 2) % 4, n)
        self.assertEqual((again, pos, heading), ({tuple(z) for z in base["black"]}, (x, y), h))


if __name__ == "__main__":
    unittest.main()
