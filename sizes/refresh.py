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
    kind = {'ours':'', 'log':' (log)', 'start':'', 'claim':' (claim)'}
    for r in read('firsts.json')['firsts']:
        n = r['count']
        if not 12 <= n <= 741:
            continue
        label = 'Companion board' if r['kind']=='ours' else names[r['who']]+kind[r['kind']]
        if not r['url'].startswith('https://'):
            raise ValueError('bad source link')
        refs[n] = [[label,r['url']]]
        if r['kind']=='claim':
            refs[n].append(['Displayed board',f'https://nasqret.github.io/langton/#{n}'])
        if n==12:
            refs[n].append(['offroad-ant','https://github.com/gtjmpaamgdgtpdj/langton-ant-97'])
    if sorted(refs) != list(range(12,742)):
        raise ValueError('source index is incomplete')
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
