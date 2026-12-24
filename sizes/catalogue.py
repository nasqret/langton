"""Exact-size spirals. Standard-library Python, run from a checkout of this repository."""
import argparse
import csv
import json
import sys
from multiprocessing import Pool
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'tools'))
from ant import STEP, repeats_forever, walk
from fold import check

DATA = HERE.parent / 'data'
SOURCE = next(b for b in json.loads((DATA / 'boards.json').read_text())['boards']
              if b['id'] == '12')
CERT = json.loads((DATA / 'certificates/12.json').read_text())
SEED = sorted(map(tuple, SOURCE['black']))
LAST = 6131

def require(test, msg):
    if not test:
        raise ValueError(msg)

def occurrence(n):
    if n == 97 or (n >= 115 and (n-115) % 12 == 0):
        return 2
    if n >= 113 and (n-113) % 12 in (0, 1):
        return 3
    return 1

def states():
    """Each black square carries the index of the deletion test it eventually needs."""
    x,y,h = 0,0,0
    labels = {p:-j for j,p in enumerate(SEED, 1)}
    yield 0,(x,y),h,labels
    for t in range(1,LAST+1):
        dx,dy = STEP[h]
        x,y = x-dx,y-dy
        if (x,y) in labels:  # previous departure saw white
            del labels[x,y]
            h = (h-1) % 4
        else:               # previous departure saw black
            labels[x,y] = t
            h = (h+1) % 4
        yield t,(x,y),h,labels

def normalize(black, pos, h, t):
    x,y = pos
    def rotate(z):
        a,b = z[0]-x,z[1]-y
        for _ in range(h):
            a,b = -b,a
        return [a,b]
    bx = [v-x for v in CERT['band_x']]
    by = [v-y for v in CERT['band_y']]
    for _ in range(h):
        bx,by = [1-by[1],1-by[0]],bx
    board = dict(ant=[0,0], heading=0, black=sorted(map(rotate,black)))
    cert = {'from':CERT['from']+t, 'band_x':bx, 'band_y':by,
            'segments':CERT['segments']}
    return board,cert

def make(lo=12, hi=741):
    hits,rows = {},[]
    for t,pos,h,marks in states():
        n = len(marks)
        if lo <= n <= hi:
            hits[n] = hits.get(n,0)+1
            if hits[n] == occurrence(n):
                b,c = normalize(marks,pos,h,t)
                rows.append((n,t,b,c,sorted(marks.values())))
    rows.sort()
    require([r[0] for r in rows] == list(range(lo,hi+1)), 'incomplete interval')
    return rows

def cases(needed):
    for j,z in enumerate(SEED,1):
        if -j in needed:
            yield -j,set(SEED)-{z},(0,0),0
    for t,pos,h,marks in states():
        if t in needed:
            require(marks[pos] == t, 'bad departure label')
            yield t,set(marks)-{pos},pos,h

def highway_test(case):
    label,black,pos,h = case
    for t in range(10000,500001,10000):
        _,black,pos,h = walk(black,pos,h,10000)
        if repeats_forever(black,pos,h) is not None:
            return label,t
    raise ValueError(f'no highway certified for deletion {label}')

def verify(row):
    n,t,b,c,labels = row
    facts = check(b,c)
    require(facts['black'] == len(set(labels)) == n, f'bad size {n}')
    # Independent first-read classification in normalized coordinates.
    turns,_,_,_ = walk(b['black'],(0,0),0,t+CERT['from'])
    active = set(map(tuple,b['black']))
    first = {}
    z,h = (0,0),0
    for i,left in enumerate(turns):
        if z in active:
            require(left,'a first read was white')
            active.remove(z)
            first[z] = i
        h = (h+1-2*left) % 4
        dx,dy = STEP[h]
        z = z[0]+dx,z[1]+dy
    require(not active, f'unread square at size {n}')
    return n,t,max(first.values())

def inverse_highway():
    require(SOURCE['ant'] == [0,0] and SOURCE['heading'] == 0 and
            len(set(SEED)) == len(SEED) == 12, 'source changed')
    check(SOURCE,CERT)
    _,b,z,h = walk(SEED,(0,-1),2,700)
    q = repeats_forever(b,z,h)
    require(len(b)==112 and q is not None and len(q)-2*sum(q)==12,
            'reverse highway check failed')

def table(name, header, values, write):
    path = HERE / name
    if write:
        with path.open('w',newline='') as f:
            w = csv.writer(f,lineterminator='\n')
            w.writerow(header)
            w.writerows(values)
    else:
        with path.open() as f:
            got = list(csv.reader(f))
        require(got == [header]+[list(map(str,r)) for r in values], f'{name} mismatch')

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('n',nargs='?',type=int)
    parser.add_argument('--jobs',type=int,default=1)
    group = parser.add_mutually_exclusive_group()
    group.add_argument('--check',action='store_true',help='replay all proofs')
    group.add_argument('--write',action='store_true',help='regenerate the two CSV files')
    group.add_argument('--emit',action='store_true',help='raw input for deletions.cpp')
    a = parser.parse_args()
    if a.n is not None and (not 12 <= a.n <= 741 or a.check or a.write):
        parser.error('choose 12 to 741, or omit the size for a full check')
    rows = make(a.n or 12,a.n or 741)
    if a.check or a.write:
        inverse_highway()
        needed = {j for *_,labels in rows for j in labels}
        with Pool(a.jobs) as pool:
            proofs = pool.map(verify,rows)
            tests = sorted(pool.imap_unordered(highway_test,cases(needed),chunksize=12))
        require([j for j,_ in tests] == sorted(needed), 'missing deletion cases')
        total = sum(len(row[-1]) for row in rows)
        require(len(proofs)==730 and total==274845, 'wrong totals')
        table('sizes.csv',['size','back_steps','last_first_read'],proofs,a.write)
        table('highways.csv',['label','highway_by'],tests,a.write)
        print(f'{len(proofs)} fold checks, all black squares read, reverse highway proved')
        print(f'{total} deletions covered by {len(tests)} exact highway checks')
    elif a.emit:
        for n,t,b,c,_ in rows:
            print(n,t,*(v for z in b['black'] for v in z))
    else:
        for n,t,b,c,_ in rows:
            print(json.dumps(dict(size=n, back_steps=t, board=b, certificate=c),
                             separators=(',',':')))

if __name__ == '__main__':
    main()
