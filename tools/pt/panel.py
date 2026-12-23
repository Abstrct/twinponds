#!/usr/bin/env python3
"""The playtest panel: ten California Games diehards, one frozen build, one report.

    panel.py freeze ROUND          copy the built ROM + symbols to build/pt/panels/ROUND
    panel.py brief ROUND ID        print a tester's whole brief (persona + protocol + setup)
    panel.py report friends        the same, for real people (playtests/friends/README.md)
    panel.py report ROUND          scorecards + findings -> playtests/ROUND/report.md and .html

A tester writes playtests/ROUND/<id>.json (scorecard, format in PLAYTEST.md) and <id>.md.
The frozen build has its own findings file, so rounds never mix.
"""
import glob
import html
import json
import os
import shutil
import statistics as st
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, '..', '..'))
EVENTS = ['badm', 'arch', 'fire', 'kite', 'penny', 'dive', 'sun']
AXES = ['fun', 'clear', 'fair', 'feel', 'funny', 'looks']
SEV = ['blocker', 'major', 'minor', 'note']


def pdir(r):
    return os.path.join(ROOT, 'build', 'pt', 'panels', r)


def tdir(r):
    return os.path.join(ROOT, 'playtests', r)


def people():
    return json.load(open(os.path.join(HERE, 'personas.json')))


def freeze(r):
    d = pdir(r)
    os.makedirs(d, exist_ok=True)
    os.makedirs(tdir(r), exist_ok=True)
    for a, b in (('twin_ponds.sfc', 'twin_ponds.sfc'), ('build/map.txt', 'map.txt'), ('src/vars.s', 'vars.s')):
        shutil.copy(os.path.join(ROOT, a), os.path.join(d, b))
    print('frozen', d)


def env(r):
    d = pdir(r)
    return "export PATH='%s':$PATH PT_ROM='%s/twin_ponds.sfc' PT_MAP='%s/map.txt' PT_VARS='%s/vars.s' PT_FINDINGS='%s/findings.jsonl'" % (os.path.dirname(sys.executable), d, d, d, d)


def brief(r, i):
    p = next(q for q in people() if q['id'] == i)
    s = open(os.path.join(HERE, 'PLAYTEST.md')).read()
    print(s.replace('{ID}', i).replace('{ROUND}', r).replace('{ENV}', env(r)).replace('{ROOT}', ROOT)
          .replace('{HANDS}', p['hands']).replace('{PERSONA}', '%s, %s player. %s\nYour focus: %s.' % (p['name'], p['level'], p['who'], p['tests'])))


def load(r):
    out = []
    if r == 'friends':          # real people: cards saved from playtests/friends/scorecard.html
        for f in sorted(glob.glob(os.path.join(tdir(r), '*.json'))):
            c = json.load(open(f))
            out.append(dict(id=os.path.basename(f)[:-5], name=c.get('name') or '?', level=c.get('level', '?'), card=c))
        return out, []
    for p in people():
        f = os.path.join(tdir(r), p['id'] + '.json')
        if os.path.exists(f):
            out.append(dict(p, card=json.load(open(f))))
    ff = os.path.join(pdir(r), 'findings.jsonl')
    fs = [json.loads(x) for x in open(ff)] if os.path.exists(ff) else []
    return out, fs


def mean(v):
    v = [x for x in v if isinstance(x, (int, float))]
    return round(st.mean(v), 1) if v else None


def report(r):
    ts, fs = load(r)
    if not ts:
        sys.exit('no scorecards in ' + tdir(r))
    tab = {e: {a: mean([t['card'].get('events', {}).get(e, {}).get(a) for t in ts]) for a in AXES} for e in EVENTS}
    again = {e: [t['card'].get('events', {}).get(e, {}).get('again') for t in ts] for e in EVENTS}
    fs.sort(key=lambda f: (SEV.index(f['severity']), f['scene']))
    L = ['# Twin Ponds playtest: %s' % r, '',
         ('%d real people played. %d of them have played California Games.' % (len(ts), sum(bool(t['card'].get('played_cg')) for t in ts)) if r == 'friends' else
          '%d of the panel\'s ten testers took part. They are simulated (AI playing in character on a real frozen build), not real people.' % len(ts)), '',
         'Overall **%s/10**, "as good as California Games" **%s/10**, %d testers, %d findings.' % (
             mean([t['card'].get('overall') for t in ts]), mean([t['card'].get('vs_cg') for t in ts]), len(ts), len(fs)), '',
         '| Event | ' + ' | '.join(AXES) + ' | would replay |', '|---' * (len(AXES) + 2) + '|']
    for e in EVENTS:
        y = [x for x in again[e] if x is not None]
        L.append('| %s | %s | %d of %d |' % (e, ' | '.join(str(tab[e][a] if tab[e][a] is not None else '-') for a in AXES), sum(map(bool, y)), len(y)))
    L += ['', '| Tester | Level | Overall | vs CG | In their words |', '|---|---|---|---|---|']
    for t in ts:
        L.append('| %s | %s | %s | %s | %s |' % (t['name'], t['level'], t['card'].get('overall'), t['card'].get('vs_cg'), t['card'].get('quote', '').replace('|', '/')))
    if r == 'friends':
        for k, h in (('fix_first', 'Fix these first'), ('loved', 'Best things')):
            L += ['', '## ' + h, ''] + ['- %s (%s)' % (x, t['name']) for t in ts for x in t['card'].get(k, [])]
        L += ['', '## Songs they recognised', ''] + ['- %s: %s' % (t['name'], t['card']['music']) for t in ts if t['card'].get('music')]
    L += ['', '## Findings', '']
    for f in fs:
        L.append('- **%s** %s `%s` %s (%s)%s' % (f['severity'], f['kind'], f['scene'], f['title'], f['tester'], '' if f['repro_verified'] else ' _repro unverified_'))
    open(os.path.join(tdir(r), 'report.md'), 'w').write('\n'.join(L) + '\n')
    E = html.escape

    def cell(v):
        return '<td>-</td>' if v is None else '<td style="--v:%d%%"><i></i>%s</td>' % (v * 10, v)
    H = ['<!doctype html><meta charset="utf-8"><title>Twin Ponds playtest: %s</title><style>body{font:15px/1.5 system-ui;max-width:1060px;margin:32px auto;padding:0 16px;color:#22301f;background:#f7f4ea}'
         'table{border-collapse:collapse;width:100%%;margin:12px 0 28px}td,th{text-align:left;padding:7px 9px;border-bottom:1px solid #d9d2bb;position:relative}td i{position:absolute;left:4px;bottom:3px;height:3px;width:calc(var(--v)*.9);background:#2f7d4a}'
         '.f{display:grid;grid-template-columns:230px 1fr;gap:14px;border-top:1px solid #d9d2bb;padding:12px 0}.f img{width:100%%;image-rendering:pixelated}.blocker,.major{color:#a3271c}</style>' % E(r),
         '<h1>Twin Ponds playtest: %s</h1><p>%s</p><p>%s</p>' % (E(r), E(L[2]), E(L[4].replace('**', ''))),
         '<table><tr><th>Event<th>' + '<th>'.join(AXES) + '<th>would replay</tr>']
    for e in EVENTS:
        y = [x for x in again[e] if x is not None]
        H.append('<tr><td>%s</td>%s<td>%d of %d</td></tr>' % (e, ''.join(cell(tab[e][a]) for a in AXES), sum(map(bool, y)), len(y)))
    H.append('</table><table><tr><th>Tester<th>Level<th>Overall<th>vs CG<th>In their words</tr>')
    for t in ts:
        c = t['card']
        H.append('<tr><td>%s</td><td>%s</td><td>%s</td><td>%s</td><td>%s</td></tr>' % tuple(E(str(x)) for x in (t['name'], t['level'], c.get('overall'), c.get('vs_cg'), c.get('quote', ''))))
    H.append('</table>')
    for k, h in (('fix_first', 'Fix these first'), ('loved', 'Best things')) if r == 'friends' else ():
        H.append('<h2>%s</h2><ul>%s</ul>' % (h, ''.join('<li>%s (%s)</li>' % (E(x), E(t['name'])) for t in ts for x in t['card'].get(k, []))))
    if r == 'friends':
        H.append('<h2>Songs they recognised</h2><ul>%s</ul>' % ''.join('<li>%s: %s</li>' % (E(t['name']), E(t['card']['music'])) for t in ts if t['card'].get('music')))
    H.append('<h2>Findings</h2>' if fs else '')
    for f in fs:
        H.append('<div class="f"><img src="../../%s" alt=""><div><b class="%s">%s</b> %s, %s<br><b>%s</b><br>%s</div></div>' % (
            E(f['screen']), f['severity'], f['severity'], E(f['scene']), E(f['tester']), E(f['title']), E(f['detail'])))
    open(os.path.join(tdir(r), 'report.html'), 'w').write('\n'.join(H))
    print('\n'.join(L[:14 + len(ts)]))
    print('->', os.path.join(tdir(r), 'report.html'))


if __name__ == '__main__':
    a = sys.argv[1:]
    if len(a) < 2:
        sys.exit(__doc__)
    {'freeze': lambda: freeze(a[1]), 'brief': lambda: brief(a[1], a[2]), 'report': lambda: report(a[1])}[a[0]]()
