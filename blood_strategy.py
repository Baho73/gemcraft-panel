# Оптимальная стратегия апгрейда с учётом потери bloodbound.
# При combine: blood_res = hi*max(stone_b, recipe_b) + lo*min(...)
# Если stone >> recipe: blood_res ≈ hi * stone_b (потеря 1-hi = 20% при Δg>=2)
#Displayed leech = native_leech * blood. Потеря blood компенсируется ростом native leech от рецепта.
# Ищем рецепт максимизирующий displayed_res / displayed_stone с учётом реальной потери blood.

import sys, math
sys.path.insert(0, r"D:\Python\gems")
from recipes_study import parse_blocks, RES, BASE, combine, power

stones = {
    87: (5.833e21, 155179.23),
    95: (4.931e23, 410225.93),
    103: (4.168e25, 1084460.42),
    105: (4.533e25, 1108095.56),
}

recipes = {}
for fname in ["mgcomb-exact.txt", "mgcomb.txt", "mgcomb-leech.txt"]:
    text = (RES / fname).read_text(encoding="utf-8")
    for btext in [b for b in text.split("\n\n") if b.strip()]:
        lines = [l.strip() for l in btext.splitlines() if l.strip() and not l.strip().startswith(('#','//'))]
        nodes = []
        for l in lines:
            if '+' in l:
                a,b = l.split('+'); nodes.append(('c', int(a), int(b)))
            else:
                nodes.append(('b', l))
        cache = {}
        def go(i):
            if i in cache: return cache[i]
            t = nodes[i]
            g = dict(BASE[t[1]]) if t[0]=='b' else combine(go(t[1]), go(t[2]))
            cache[i]=g; return g
        root = go(len(nodes)-1)
        c = root['cost']
        if c not in recipes or power(root) > power(recipes[c][1]):
            recipes[c] = (nodes, root)

def apply_recipe(sg, nl, sb, nodes):
    stone = dict(color=BASE['m']['color'], spec=True, grade=sg, cost=1, dmg=0.0, blood=sb, crit=0.0, leech=nl)
    cache = {}; first = True
    def go(i):
        nonlocal first
        if i in cache: return cache[i]
        t = nodes[i]
        if t[0]=='b':
            g = stone if first else dict(BASE[t[1]])
            first = False
        else:
            g = combine(go(t[1]), go(t[2]))
        cache[i]=g; return g
    r = go(len(nodes)-1)
    return r['leech']*r['blood'], r['grade']+1, r['leech'], r['blood']

print("Эффективность рецептов с учётом потери blood:")
print(f"{'грейд':>5} {'стоим':>8} {'displayed до':>12} {'displayed после':>14} {'blood до':>10} {'blood после':>10} {'прирост':>8} {'blood пот%':>9}")
for sg, (dl, bm) in stones.items():
    nl = dl / bm
    rows = []
    for c, (nodes, root) in sorted(recipes.items()):
        dl_res, gr, new_nl, new_b = apply_recipe(sg, nl, bm, nodes)
        ratio = dl_res / dl
        blood_loss = (1 - new_b/bm) * 100
        rows.append((ratio, c, dl, dl_res, bm, new_b, blood_loss, gr))
    rows.sort(reverse=True)
    print(f"\n=== g{sg} ===")
    for ratio, c, dl0, dl1, b0, b1, bl, gr in rows[:10]:
        print(f"{sg:>5} {c:>8} {dl0:>12.4e} {dl1:>14.4e} {b0:>10.1f} {b1:>10.1f} {ratio:>7.2f}x {bl:>8.1f}%")
