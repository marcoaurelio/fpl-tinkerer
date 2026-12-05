"""FPL tinkerer engine: frozen-team simulations from picks + per-GW player points."""
import csv, json, glob, os, itertools

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

def I(x):
    try: return int(float(x))
    except: return 0

def load_points(maxgw):
    pts, info = {}, {}
    for g in range(1, maxgw + 1):
        f = f"{ROOT}/elo/gw{g}.csv"
        for r in csv.DictReader(open(f)):
            e = int(r['id'])
            pts[(e, g)] = (I(r['total_points']), I(r['minutes']))
            info[e] = r['web_name']
    return pts, info

LIM = {1: (1, 1), 2: (3, 5), 3: (2, 5), 4: (1, 3)}  # min,max starters per element_type

def valid(types):
    c = {t: types.count(t) for t in (1, 2, 3, 4)}
    return len(types) == 11 and all(LIM[t][0] <= c[t] <= LIM[t][1] for t in LIM)

def score_autosub(picks, g, pts, cap_mult=2, bench_boost=False):
    """picks: list of [element, type, is_c, is_vc] in position order (15).
    FPL auto-sub rules. Returns points."""
    P = lambda e: pts.get((e, g), (0, 0))
    played = lambda e: P(e)[1] > 0
    if bench_boost:
        xi = [p for p in picks]
    else:
        xi = list(picks[:11]); bench = list(picks[11:])
        gkb = bench[0]; outb = bench[1:]
        for i, p in enumerate(list(xi)):
            if played(p[0]): continue
            if p[1] == 1:
                if played(gkb[0]):
                    xi[i] = gkb; gkb = (None, 1, 0, 0)
                continue
            for j, b in enumerate(outb):
                if b is None or not played(b[0]): continue
                types = [q[1] for k, q in enumerate(xi) if k != i] + [b[1]]
                if valid(types):
                    xi[i] = b; outb[j] = None; break
    total = sum(P(p[0])[0] for p in xi if p[0] is not None)
    cap = next((p for p in picks if p[2]), None)
    vc = next((p for p in picks if p[3]), None)
    xi_ids = {p[0] for p in xi}
    if cap and played(cap[0]) and cap[0] in xi_ids:
        total += (cap_mult - 1) * P(cap[0])[0]
    elif vc and played(vc[0]) and vc[0] in xi_ids:
        total += (cap_mult - 1) * P(vc[0])[0]
    return total

def score_bestxi(picks, g, pts, cap_mult=2):
    """Best valid XI from the 15 (hindsight subs); captain stays the chosen one (vice if he didn't play)."""
    P = lambda e: pts.get((e, g), (0, 0))
    best = None
    bytype = {t: sorted([p for p in picks if p[1] == t], key=lambda p: -P(p[0])[0]) for t in (1, 2, 3, 4)}
    for d in range(3, 6):
        for m in range(2, 6):
            f = 10 - d - m
            if not (1 <= f <= 3): continue
            if d > len(bytype[2]) or m > len(bytype[3]) or f > len(bytype[4]): continue
            xi = bytype[1][:1] + bytype[2][:d] + bytype[3][:m] + bytype[4][:f]
            s = sum(P(p[0])[0] for p in xi)
            if best is None or s > best[0]: best = (s, xi)
    s, xi = best
    ids = {p[0] for p in xi}
    cap = next((p for p in picks if p[2]), None); vc = next((p for p in picks if p[3]), None)
    if cap and P(cap[0])[1] > 0:
        s += (cap_mult - 1) * P(cap[0])[0]   # captain counts even if not in best XI? keep fair: only if in XI
        if cap[0] not in ids: s -= (cap_mult - 1) * P(cap[0])[0]
    elif vc and P(vc[0])[1] > 0 and vc[0] in ids:
        s += (cap_mult - 1) * P(vc[0])[0]
    return s

def load_manager(eid):
    hist, picks = None, {}
    for line in open(f"{ROOT}/raw/{eid}.jsonl"):
        line = line.strip()
        if not line: continue
        d = json.loads(line)
        if d['type'] == 'history': hist = d
        elif d['type'] == 'picks': picks[d['gw']] = d
    return hist, picks

def norm(p):  # [element,multiplier,is_c,is_vc,type] -> (element,type,is_c,is_vc)
    return (p[0], p[4], p[2], p[3])

def unswap(pk, subs):
    """API picks have auto-subs applied; restore the lineup the manager set."""
    pk = list(pk)
    for inn, out in reversed(subs or []):
        i = next((k for k, p in enumerate(pk) if p[0] == inn), None)
        j = next((k for k, p in enumerate(pk) if p[0] == out), None)
        if i is not None and j is not None:
            pk[i], pk[j] = pk[j], pk[i]
    return pk
