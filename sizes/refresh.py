"""Refresh the data and the two public JS checkers inside the offline page."""
from pathlib import Path
import csv
import json

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
DATA = ROOT / 'data'

def read(name):
    return json.loads((DATA/name).read_text())

def load(name):
    with (HERE/name).open() as f:
        return [list(map(int,r)) for r in list(csv.reader(f))[1:]]

def references():
    names = {p['id']:p['short'] for p in read('people.json')['people']}
    refs = {}
    for r in read('race.json')['race']:
        if 12 <= r['count'] <= 741 and r['url'].startswith('https://'):
            refs.setdefault(r['count'],[]).append([names[r['who']],r['url']])
    for n in [133,142,143,144,145,146,152,*range(154,173)]:
        refs.setdefault(n,[['Cai',f'https://github.com/Peiyuan-Cai/langton-ant-spiral/blob/d658d4b2f5743271069ada8a3cf4618b59ef85aa/records/{n}/seed.json']])
    refs.setdefault(594,[['SyntaxDavi (L)', 'https://github.com/SyntaxDavi/langtons-ant-spirals']])
    return refs

def refresh():
    seed = next(b['black'] for b in read('boards.json')['boards'] if b['id']=='12')
    cert = read('certificates/12.json')
    sizes,direct = load('sizes.csv'),load('direct.csv')
    if ([r[0] for r in sizes] != list(range(12,742)) or
        [r[:2] for r in sizes] != [r[:2] for r in direct] or
        any(r[3] for r in direct)):
        raise ValueError('incomplete table')
    refs = references()
    data = dict(seed=sorted(seed), cert={k:cert[k] for k in ('from','band_x','band_y','segments')},
                rows=[r+[d[2]] for r,d in zip(sizes,direct)], proofs=dict(load('highways.csv')), refs=refs)
    def js(name):
        s = (ROOT / 'site/js' / name).read_text()
        return s.replace("import { STEP, Walk } from './ant.js';",'').replace('export ','')
    src = json.dumps(data,ensure_ascii=False,separators=(',',':')).replace('</','<\\/')
    page = HERE/'index.html'
    first,last = '// BEGIN GENERATED\n','// END GENERATED\n'
    left,rest = page.read_text().split(first)
    _,right = rest.split(last)
    generated = 'const data = '+src+';\nconst proof = (()=>{\n'+js('ant.js')+js('fold.js')+'\nreturn {Walk,check,highway};})();\n'
    page.write_text(left+first+generated+last+right)
    print(f'{len(sizes)} sizes, {len(refs)} with related sources, {len(sizes)-len(refs)} remaining')

if __name__ == '__main__':
    refresh()
