import time, math
from recipes_study import combine, power, BASE, parse_blocks, RES

t0 = time.time()
TOPK = 24
BUDGET = 512
pool = {1: [dict(BASE['m'])]}
best = {1: dict(BASE['m'])}
for cost in range(2, BUDGET + 1):
    cands, seen = [], set()
    for c1 in range(1, cost // 2 + 1):
        c2 = cost - c1
        if c1 not in pool or c2 not in pool:
            continue
        for g1 in pool[c1]:
            for g2 in pool[c2]:
                g = combine(g1, g2)
                k = (g['grade'], round(g['leech'], 7), round(g['blood'], 7))
                if k in seen:
                    continue
                seen.add(k)
                cands.append(g)
    if not cands:
        continue
    cands.sort(key=power, reverse=True)
    pool[cost] = cands[:TOPK]
    best[cost] = cands[0]
print('время', round(time.time() - t0, 1), 'с')

builtin = {}
for f in ['mgcomb-exact.txt', 'mgcomb.txt']:
    for i, g in enumerate(parse_blocks((RES / f).read_text(encoding='utf-8'))):
        builtin[g['cost']] = g
print(f"{'cost':>6} {'встр P':>12} {'опт P':>12} {'выигрыш':>8}")
for c in sorted(best):
    if c not in builtin:
        continue
    pb, po = power(builtin[c]), power(best[c])
    print(f'{c:>6} {pb:>12.4e} {po:>12.4e} {po/pb:>7.3f}x')
