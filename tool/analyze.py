import json, sys, os, statistics
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from engine import *

CHIPNAME = {'wildcard': 'Wildcard', 'freehit': 'Free Hit', 'bboost': 'Bench Boost', '3xc': 'Triple Captain', 'manager': 'Assistant Manager'}

def swapped(picks, gws, chips):
    # players brought in, counted from squad changes (wildcards included; free hit squads revert so skipped)
    prev, n = None, 0
    for g in gws:
        if chips.get(g) == 'freehit': continue
        sq = {x[0] for x in picks[g]['picks']}
        if prev is not None: n += len(sq - prev)
        prev = sq
    return n

def run(cur):
    pts, info = load_points(cur)
    league = json.load(open(f"{ROOT}/raw/league.json"))
    out, problems = [], []
    for eid, team, name, _tot in league['managers']:
        hist, picks = load_manager(eid)
        H = {r[0]: r for r in hist['current']}
        chips = {g: c for c, g in hist['chips']}
        gws = [g for g in range(1, cur + 1) if g in H]
        assert gws == list(range(1, cur + 1)), (eid, gws)
        actual_cum = {g: H[g][2] for g in gws}
        # validate: rebuild each GW's points from picks
        for g in gws:
            p = picks.get(g)
            if not p or p.get('missing'): problems.append(f"{eid} gw{g} picks missing"); continue
            pk = unswap([norm(x) for x in p['picks']], p['subs'])
            chip = p['chip']
            s = score_autosub(pk, g, pts, cap_mult=3 if chip == '3xc' else 2, bench_boost=(chip == 'bboost'))
            if s != p['points'] or p['points'] != H[g][1] or (g < cur and H[g][1] - H[g][4] != H[g][2] - (H[g-1][2] if g > 1 else 0)):
                problems.append(f"{eid} {name} gw{g}: engine {s} vs picks {p['points']} vs history {H[g][1]} chip {chip} subs {p['subs']}")
        lines = []
        for n in gws:
            p = picks.get(n)
            if not p or p.get('missing'): continue
            pk = unswap([norm(x) for x in p['picks']], p['subs'])
            a, b = [actual_cum[n]], [actual_cum[n]]
            for k in range(n + 1, cur + 1):
                a.append(a[-1] + score_autosub(pk, k, pts))
                b.append(b[-1] + score_bestxi(pk, k, pts))
            lines.append({'gw': n, 'auto': a, 'best': b, 'chip': CHIPNAME.get(p['chip'], p['chip']) if p['chip'] else None,
                          'squad': [info.get(x[0], str(x[0])) + ('(C)' if x[2] else '') for x in pk]})
        weekly = [{'gw': g, 'pts': H[g][1], 'hit': H[g][4], 'tr': H[g][3], 'bench': H[g][5], 'chip': CHIPNAME.get(chips.get(g), chips.get(g)) if g in chips else None} for g in gws]
        out.append({'id': eid, 'team': team, 'name': name, 'gws': gws, 'actual': [actual_cum[g] for g in gws],
                    'weekly': weekly, 'lines': lines,
                    'transfers': swapped(picks, gws, chips),
                    'transfers_all': sum(H[g][3] for g in gws),
                    'hits': sum(H[g][4] for g in gws),
                    'chips': [[CHIPNAME.get(c, c), g] for c, g in hist['chips']]})
    # metrics
    for m in out:
        tot = m['actual'][-1]
        for key in ('auto', 'best'):
            fr = {l['gw']: l[key][-1] for l in m['lines']}
            past = [n for n in fr if n < cur]
            m[key] = {
                'vs_gw1': tot - fr.get(1, tot) if 1 in fr else None,
                'avg_edge': round(statistics.mean(tot - fr[n] for n in past), 1) if past else None,
                'beat_pct': round(100 * sum(1 for n in past if tot > fr[n]) / len(past)) if past else None,
                'best_freeze': max(past, key=lambda n: fr[n]) if past else None,
                'best_freeze_total': max(fr[n] for n in past) if past else None,
            }
    import datetime
    return {'league': league['name'], 'current': cur, 'updated': datetime.date.today().strftime('%b %-d, %Y'), 'managers': out}, problems

if __name__ == '__main__':
    cur = int(sys.argv[1])
    data, problems = run(cur)
    json.dump(data, open(f"{ROOT}/tool/data.json", 'w'))
    print('problems:', len(problems))
    for p in problems: print(' ', p)
    for m in sorted(data['managers'], key=lambda m: -m['actual'][-1]):
        print(f"{m['name'][:20]:20} tot {m['actual'][-1]:4} tr {m['transfers']:3} hits {m['hits']:3} chips {m['chips']} vsGW1 {m['auto']['vs_gw1']} avg {m['auto']['avg_edge']} beat {m['auto']['beat_pct']}% bestfreeze GW{m['auto']['best_freeze']}={m['auto']['best_freeze_total']} | best-XI vsGW1 {m['best']['vs_gw1']}")
