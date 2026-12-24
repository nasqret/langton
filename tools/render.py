"""Draw the pictures and animations from the coordinates.

    python3 tools/render.py              all boards in data/boards.json
    python3 tools/render.py 12 card      only these
    python3 tools/render.py stills       all still pictures, no films
    python3 tools/render.py firsts       small pictures of the starts for each number

Writes media. Needs Pillow, NumPy, ffmpeg and gifski.
"""

import json
import math
import subprocess
import sys
import tempfile
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from ant import STEP
from build import firsts, hundreds, load, num

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "media"
WHITE, BLACK, FRESH = (255, 255, 255), (23, 25, 26), (10, 114, 173)
GRID, START, ANT, SIGN, YELLOW = (221, 226, 227), (143, 150, 149), (193, 18, 28), (0, 91, 140), (247, 181, 0)
FONT = "/System/Library/Fonts/Supplemental/DIN Alternate Bold.ttf"
SS = 2                                           # supersampling
POWER = 2.5


def font(size):
    return ImageFont.truetype(FONT, round(size))


class Board:
    """The walk, with the step at which each black square was painted."""

    def __init__(self, b, radius=220):
        self.r = radius
        self.cells = np.zeros((2 * radius + 1, 2 * radius + 1), np.int32)   # [y, x]
        for x, y in b["black"]:
            self.cells[y + radius, x + radius] = 1
        self.x, self.y = b["ant"]
        self.h, self.t, self.count = b["heading"], 0, b["count"]
        xs = [x for x, _ in b["black"]] + [self.x]
        ys = [y for _, y in b["black"]] + [self.y]
        self.start = [min(xs), max(xs), min(ys), max(ys)]
        self.seen = list(self.start)

    def to(self, step):
        cells, r = self.cells, self.r
        x, y, h, n = self.x, self.y, self.h, self.count
        left, right, bottom, top = self.seen
        for t in range(self.t, step):
            if cells[y + r, x + r]:
                cells[y + r, x + r] = 0
                n -= 1
                h = (h + 3) & 3
            else:
                cells[y + r, x + r] = t + 2
                n += 1
                h = (h + 1) & 3
            left, right, bottom, top = min(left, x), max(right, x), min(bottom, y), max(top, y)
            x += STEP[h][0]
            y += STEP[h][1]
        self.x, self.y, self.h, self.count, self.t = x, y, h, n, max(step, self.t)
        self.seen = [left, right, bottom, top]
        return self

    def target(self, w, h, pad=2.5):
        left, right, bottom, top = self.seen
        cw, ch = right - left + 1, top - bottom + 1
        scale = min(w / (cw * 1.04 + 2 * pad), h / (ch * 1.04 + 2 * pad))
        return [(left + right + 1) / 2, (bottom + top + 1) / 2, scale]

    def draw(self, w, h, camera=None, outline=True):
        """An image of w by h pixels, drawn at twice the size and reduced."""
        cx, cy, s = camera or self.target(w, h)
        W, H, s = w * SS, h * SS, s * SS
        img = Image.new("RGB", (W, H), WHITE)
        X = lambda x: W / 2 + (x - cx) * s
        Y = lambda y: H / 2 - (y - cy) * s
        left, right, bottom, top = self.seen
        r = self.r
        part = self.cells[bottom + r:top + r + 1, left + r:right + r + 1][::-1]
        fresh = self.t - 16 * math.sqrt(self.t)
        rgb = np.full(part.shape + (3,), 255, np.uint8)
        rgb[part > 0] = BLACK
        rgb[(part > 1) & (part - 2 >= fresh)] = FRESH
        k = max(1, math.ceil(s))
        tile = Image.fromarray(rgb).resize((rgb.shape[1] * k, rgb.shape[0] * k), Image.NEAREST)
        x0, y0, x1, y1 = round(X(left)), round(Y(top + 1)), round(X(right + 1)), round(Y(bottom))
        if tile.size != (x1 - x0, y1 - y0):
            tile = tile.resize((max(1, x1 - x0), max(1, y1 - y0)), Image.BOX if s < 8 else Image.NEAREST)
        img.paste(tile, (x0, y0))
        d = ImageDraw.Draw(img)
        cell = s / SS
        if cell > 5:
            a = min(1, (cell - 5) / 6)
            line = tuple(round(255 + (g - 255) * a) for g in GRID)
            for i in range(math.floor(cx - W / 2 / s), math.ceil(cx + W / 2 / s) + 1):
                d.line([(round(X(i)), 0), (round(X(i)), H)], fill=line, width=2)
            for j in range(math.floor(cy - H / 2 / s), math.ceil(cy + H / 2 / s) + 1):
                d.line([(0, round(Y(j))), (W, round(Y(j)))], fill=line, width=2)
        if outline and self.t > 0:
            l, rr, b, t = self.start
            d.rectangle([X(l) - 4, Y(t + 1) - 4, X(rr + 1) + 4, Y(b) + 4], outline=START, width=2 * SS)
        size = max(s * 0.42, 6.5 * SS)
        px, py = X(self.x + 0.5), Y(self.y + 0.5)
        c, q = [(1, 0), (0, 1), (-1, 0), (0, -1)][self.h]
        shape = [(0, -1), (0.82, 0.86), (0, 0.42), (-0.82, 0.86)]
        pts = [(px + size * (u * c - v * q), py + size * (u * q + v * c)) for u, v in shape]
        if s < 16 * SS:
            d.line(pts + pts[:2], fill=WHITE, width=3 * SS, joint="curve")
        d.polygon(pts, fill=ANT)
        return img.resize((w, h), Image.LANCZOS)


def save_png(img, path, colours=112):
    """Small PNG. The ant covers few pixels, so its reds are kept explicitly."""
    palette = img.quantize(colours, dither=Image.Dither.NONE).getpalette()[:3 * colours]
    for other in (WHITE, BLACK):
        for i in range(8):
            palette += [round(a + (o - a) * i / 8) for a, o in zip(ANT, other)]
    table = Image.new("P", (1, 1))
    table.putpalette(palette)
    img.quantize(palette=table, dither=Image.Dither.NONE).save(path, optimize=True)


def plate(w, h, b, step=None):
    """The road sign under an animation: finder on the left, number on the right."""
    img = Image.new("RGB", (w * SS, h * SS), SIGN)
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([5 * SS, 5 * SS, (w - 5) * SS, (h - 5) * SS], radius=13 * SS, outline=WHITE, width=round(2.5 * SS))
    mid = h * SS / 2
    d.text((24 * SS, mid - 16 * SS), b["credit"], font=font(27 * SS), fill=WHITE, anchor="lm")
    small = "black squares at the start" if step is None else f"step {num(step)}"
    d.text((24 * SS, mid + 17 * SS), small, font=font(19 * SS), fill=WHITE, anchor="lm")
    d.text(((w - 24) * SS, mid + 2 * SS), str(b["count"]), font=font(62 * SS), fill=WHITE, anchor="rm")
    return img.resize((w, h), Image.LANCZOS)


def sprites(cell=144):
    """The first start for each number of squares, ten in a row, a hundred in a file, black on clear."""
    boards = load()
    rows, by_id = firsts(boards), {b["id"]: b for b in boards}
    for low, high in hundreds(rows):
        img = Image.new("P", (10 * cell, (high // 10 - low // 10 + 1) * cell), 0)
        img.putpalette([*WHITE, *BLACK])
        d = ImageDraw.Draw(img)
        for r in rows:
            n = r["count"]
            if not low <= n <= high:
                continue
            black = by_id[r["board"]]["black"] if "board" in r else r["black"]
            xs, ys = [x for x, _ in black], [y for _, y in black]
            w, h = max(xs) - min(xs) + 1, max(ys) - min(ys) + 1
            k = max(1, (cell - 2) // max(w, h))
            left, top = n % 10 * cell + (cell - k * w) // 2, (n // 10 - low // 10) * cell + (cell - k * h) // 2
            for x, y in black:
                px, py = left + (x - min(xs)) * k, top + (max(ys) - y) * k
                d.rectangle([px, py, px + k - 1, py + k - 1], fill=1)
        img.save(OUT / f"firsts-{low}.png", transparency=0, bits=1, optimize=True)


def chapters(b):
    walk = Board(b)
    for i, c in enumerate(b["chapters"]):
        img = walk.to(c["step"]).draw(360, 270)
        save_png(img, OUT / f"{b['id']}-{i}.png")


def film(b, size=720, seconds=11, hold=2, fps=30):
    """MP4 at full size, GIF at reduced size."""
    foot = 92
    walk, camera = Board(b), None
    total = seconds * fps
    with tempfile.TemporaryDirectory() as tmp:
        mp4 = OUT / f"{b['id']}.mp4"
        run = subprocess.Popen(
            ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{size}x{size}",
             "-r", str(fps), "-i", "-", "-c:v", "libx264", "-preset", "slow", "-crf", "24", "-pix_fmt", "yuv420p",
             "-movflags", "+faststart", "-metadata", f"title={b['count']} black squares, {b['credit']}", str(mp4)],
            stdin=subprocess.PIPE)
        small = []
        for f in range(total + hold * fps):
            step = round(b["end"] * min(1, f / total) ** POWER)
            walk.to(step)
            goal = walk.target(size, size - foot)
            if camera is None:
                camera = goal
            a = 1 - math.exp(-7 / fps)
            camera = [camera[0] + (goal[0] - camera[0]) * a, camera[1] + (goal[1] - camera[1]) * a,
                      camera[2] * (goal[2] / camera[2]) ** a]
            frame = Image.new("RGB", (size, size), WHITE)
            frame.paste(walk.draw(size, size - foot, camera), (0, 0))
            frame.paste(plate(size, foot, b, step), (0, size - foot))
            run.stdin.write(frame.tobytes())
            if f % 3 == 0:
                name = f"{tmp}/{f:04d}.png"
                frame.resize((480, 480), Image.LANCZOS).save(name, compress_level=1)
                small.append(name)
        run.stdin.close()
        run.wait()
        subprocess.run(["gifski", "--quiet", "--fps", str(fps // 3), "--quality", "72", "-o", str(OUT / f"{b['id']}.gif"), *small], check=True)
    return b["id"], mp4.stat().st_size, (OUT / f"{b['id']}.gif").stat().st_size


def card(boards):
    """Preview picture for links, 1200 by 630."""
    shown = [b for b in boards if b["visibility"] == "public"]
    best = shown[0]
    # the first start on top, then the four smallest
    rows = [b for b in shown if b.get("first")] + [b for b in shown if not b.get("first")][:4]
    img = Image.new("RGB", (1200 * SS, 630 * SS), SIGN)
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([12 * SS, 12 * SS, 618 * SS, 618 * SS], radius=24 * SS, outline=WHITE, width=5 * SS)
    d.text((52 * SS, 78 * SS), "Langton's ant", font=font(50 * SS), fill=WHITE, anchor="lm")
    d.text((52 * SS, 134 * SS), "without a highway", font=font(50 * SS), fill=WHITE, anchor="lm")
    for i, b in enumerate(rows):
        first = b.get("first")
        y = (190 + 82 * i + (0 if first else 10)) * SS
        colour = WHITE
        if first:
            d.rounded_rectangle([34 * SS, y - 4 * SS, 596 * SS, y + 76 * SS], radius=10 * SS, fill=WHITE)
            colour = SIGN
            d.text((54 * SS, y + 62 * SS), "found the first, 16 December 2026", font=font(20 * SS), fill=colour, anchor="ls")
        name = b["credit"] if len(b["credit"]) < 22 else "Not a chance, a friend"
        d.text((54 * SS, y + (24 if first else 33) * SS), name, font=font(35 * SS), fill=colour, anchor="lm")
        d.text((576 * SS, y + 37 * SS), str(b["count"]), font=font(62 * SS), fill=colour, anchor="rm")
    img = img.resize((1200, 630), Image.LANCZOS)
    final = Board(best).to(best["end"])
    img.paste(final.draw(570, 630, final.target(570, 630, pad=6)), (630, 0))
    save_png(img, OUT / "card.png", 200)


def job(arg):
    kind, b = arg
    return chapters(b) if kind == "chapters" else film(b)


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    wanted = set(sys.argv[1:])
    everything = load(private=True)
    chosen = [b for b in everything if not wanted - {"stills"} or b["id"] in wanted]
    if not wanted - {"stills"} or "card" in wanted:
        card(everything)
    if not wanted - {"stills"} or "firsts" in wanted:
        sprites()
    films = [b for b in chosen if b["visibility"] == "public" and "stills" not in wanted]
    with ProcessPoolExecutor(5) as pool:
        list(pool.map(job, [("chapters", b) for b in chosen]))
        for name, mp4, gif in pool.map(job, [("film", b) for b in films]):
            print(f"{name}: video {mp4 / 1e6:.2f} MB, GIF {gif / 1e6:.2f} MB")
