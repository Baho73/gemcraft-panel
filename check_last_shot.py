import sys
sys.path.insert(0, r"D:\Python\gems")
from recipes_study import RES, BASE, combine, power

recipes = {}
for fname in ["mgcomb-exact.txt", "mgcomb.txt", "mgcomb-leech.txt"]:
    for btext in [b for b in (RES / fname).read_text(encoding="utf-8").split("\n\n") if b.strip()]:
        lines = [l.strip() for l in btext.splitlines() if l.strip() and not l.strip().startswith(("#", "//"))]
        nodes = []
        for l in lines:
            if "+" in l:
                a, b = l.split("+")
                nodes.append(("c", int(a), int(b)))
            else:
                nodes.append(("b", l))
        cache = {}
        def go(i):
            if i in cache: return cache[i]
            t = nodes[i]
            g = dict(BASE[t[1]]) if t[0] == "b" else combine(go(t[1]), go(t[2]))
            cache[i] = g
            return g
        root = go(len(nodes) - 1)
        c = root["cost"]
        if c not in recipes or power(root) > power(recipes[c][1]):
            recipes[c] = (nodes, root)


def apply(sg, nl, sb, c):
    nodes = recipes[c][0]
    stone = dict(color=BASE["m"]["color"], spec=True, grade=sg, cost=1, dmg=0.0, blood=sb, crit=0.0, leech=nl)
    cache = {}
    first = [True]
    def go(i):
        if i in cache: return cache[i]
        t = nodes[i]
        if t[0] == "b":
            gg = stone if first[0] else dict(BASE[t[1]])
            first[0] = False
        else:
            gg = combine(go(t[1]), go(t[2]))
        cache[i] = gg
        return gg
    r = go(len(nodes) - 1)
    return r["leech"] * r["blood"], r["grade"] + 1, r["leech"], r["blood"]


nl = 3.863e24 / 637691.63
b = 637691.63
g = 97
print("Каждый рецепт на камне g97 (dl 3.863e24, blood 637691.63):")
print("    cost  grade          dl        blood     dl x")
for c in sorted(recipes):
    dl, gg, n, bb = apply(g, nl, b, c)
    print("%8d %6d %11.4e %12.2f %8.3f" % (c, gg, dl, bb, dl / 3.863e24))

print()
print("Факт последнего скриншота: g100, dl 4.732e24, blood 674826.99")
print("Это прирост dl x1.225, blood x1.058, grade +3 — не похоже ни на один рецепт.")
print()
# Проверим: может это UPGRADE (U), а не combine?
# Upgrade cost по скриншоту g97: 3.219 e35 — это стоимость апгрейда, не рецепта
# Mana value g97: 3.219e35, g100: 3.219e35 — одинаковая!
print("Mana value на скриншотах: g97 = 3.219e35, g100 = 3.219e35 — ОДИНАКОВАЯ.")
print("Upgrade cost: g97 = 3.219e35, g100 = 3.219e35 — тоже одинаковая.")
print("Значит последний скриншот — не результат рецепта 32768.")
