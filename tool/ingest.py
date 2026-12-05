"""Turn FPL API JSON saved from the browser into raw/{entry}.jsonl lines.

Usage: python3 -I tool/ingest.py G [incoming_dir]
Expects, for every entry in raw/league.json:
  incoming/{E}_history.json   = text of https://fantasy.premierleague.com/api/entry/{E}/history/
  incoming/{E}_picks_{G}.json = text of https://fantasy.premierleague.com/api/entry/{E}/event/{G}/picks/
Checks first that each file is the right manager's (last week's stored total + points -
hit cost = the file's total, and no two managers with identical picks) and writes nothing
if any file is missing or fails.
Replaces that entry's history line and its GW G picks line; other gameweeks are kept.
If incoming/{E}_history.json is missing, the existing history line is updated from the
picks file instead (its entry_history row for G and its active chip), so only the 17
picks pages are needed each week.
"""
import json, os, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

def history_line(h):
    cur = [[r['event'], r['points'], r['total_points'], r['event_transfers'],
            r['event_transfers_cost'], r['points_on_bench']] for r in h['current']]
    chips = [[c['name'], c['event']] for c in h.get('chips', [])]
    return {"type": "history", "current": cur, "chips": chips}

def picks_line(p, g):
    eh = p['entry_history']
    assert eh['event'] == g, ('picks file is for GW', eh['event'], 'not', g)
    pk = sorted(p['picks'], key=lambda x: x['position'])
    assert len(pk) == 15
    return {"type": "picks", "gw": g, "chip": p.get('active_chip'),
            "subs": [[s['element_in'], s['element_out']] for s in p.get('automatic_subs', [])],
            "points": eh['points'], "cost": eh['event_transfers_cost'],
            "transfers": eh['event_transfers'], "bench": eh['points_on_bench'],
            "picks": [[x['element'], x['multiplier'], int(x['is_captain']), int(x['is_vice_captain']),
                       x['element_type']] for x in pk]}

def prev_total(path, g):
    """Real total after GW g-1 from the stored history line (0 before GW1)."""
    if g == 1: return 0
    h = next(json.loads(l) for l in open(path) if l.strip() and json.loads(l)['type'] == 'history')
    return {r[0]: r[2] for r in h['current']}.get(g - 1)

def main():
    g = int(sys.argv[1])
    inc = sys.argv[2] if len(sys.argv) > 2 else f"{ROOT}/incoming"
    league = json.load(open(f"{ROOT}/raw/league.json"))
    # Check every file before writing anything, so a bad file never half-updates raw/.
    missing, bad, seen, loaded = [], [], {}, {}
    for eid, team, name, *_ in league['managers']:
        pf = f"{inc}/{eid}_picks_{g}.json"
        if not os.path.exists(pf):
            missing.append(eid); continue
        try:
            praw = json.load(open(pf)); pl = picks_line(praw, g)
        except Exception as e:
            bad.append(f"{eid} {name}: unreadable picks file ({e})"); continue
        eh = praw['entry_history']
        pt = prev_total(f"{ROOT}/raw/{eid}.jsonl", g)
        if pt is None:
            bad.append(f"{eid} {name}: no GW{g-1} total stored; ingest GW{g-1} first")
        elif pt + eh['points'] - eh['event_transfers_cost'] != eh['total_points']:
            bad.append(f"{eid} {name}: GW{g-1} total {pt} + {eh['points']} - {eh['event_transfers_cost']} != {eh['total_points']} (wrong manager's page?)")
        sig = json.dumps(pl['picks'])
        if sig in seen: bad.append(f"{eid} {name}: same picks as {seen[sig]} (wrong manager's page?)")
        seen[sig] = eid
        loaded[eid] = praw
    if missing: print('MISSING files for:', missing)
    for b in bad: print('BAD', b)
    if missing or bad:
        print('nothing written'); sys.exit(1)
    for eid, *_ in league['managers']:
        praw = loaded[eid]
        hf = f"{inc}/{eid}_history.json"
        pl = picks_line(praw, g)
        path = f"{ROOT}/raw/{eid}.jsonl"
        if os.path.exists(hf):
            hl = history_line(json.load(open(hf)))
        else:
            old = next(json.loads(l) for l in open(path) if l.strip() and json.loads(l)['type'] == 'history')
            eh = praw['entry_history']
            row = [g, eh['points'], eh['total_points'], eh['event_transfers'], eh['event_transfers_cost'], eh['points_on_bench']]
            cur = [r for r in old['current'] if r[0] != g] + [row]
            chips = [c for c in old['chips'] if c[1] != g]
            if praw.get('active_chip'): chips.append([praw['active_chip'], g])
            hl = {"type": "history", "current": sorted(cur), "chips": sorted(chips, key=lambda c: c[1])}
        keep = []
        for line in open(path):
            if not line.strip(): continue
            d = json.loads(line)
            if d['type'] == 'history' or (d['type'] == 'picks' and d['gw'] == g): continue
            keep.append(d)
        rows = [hl] + sorted(keep + [pl], key=lambda d: d['gw'])
        with open(path, 'w') as f:
            for d in rows: f.write(json.dumps(d, separators=(',', ':'), ensure_ascii=False) + '\n')
    print('ingested GW', g, 'for', len(league['managers']), 'managers')

if __name__ == '__main__':
    main()
