"""Which gameweeks are ready to add?

Usage: python3 -I tool/status.py incoming/event-status.json
The file is the text of https://fantasy.premierleague.com/api/event-status/ saved verbatim.
Prints one line: "READY 14" (or "READY 14 15" if more than one is due), or "WAIT ..." with
the reason. Exit code 0 for READY, 3 for WAIT.
"""
import json, os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

def stored_gw():
    league = json.load(open(f"{ROOT}/raw/league.json"))
    gws = []
    for eid, *_ in league['managers']:
        g = [json.loads(l)['gw'] for l in open(f"{ROOT}/raw/{eid}.jsonl") if l.strip() and json.loads(l)['type'] == 'picks']
        gws.append(max(g))
    return min(gws)

def main():
    st = json.load(open(sys.argv[1]))
    rows = st.get('status', [])
    if not rows: print('WAIT event-status has no rows'); sys.exit(3)
    ev = max(r['event'] for r in rows)
    final = all(r.get('bonus_added') is True and r.get('points') == 'r' for r in rows if r['event'] == ev) \
        and st.get('leagues') != 'Updating'
    last_final = ev if final else ev - 1
    have = stored_gw()
    todo = list(range(have + 1, last_final + 1))
    if todo: print('READY', *todo); sys.exit(0)
    why = f"GW{ev} not final yet (bonus or league tables pending)" if not final else f"GW{ev} already on the page"
    print(f'WAIT page has GW{have}; {why}'); sys.exit(3)

if __name__ == '__main__':
    main()
