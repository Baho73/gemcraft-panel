# Разбор серии скриншотов Ивана от 3 декабря 2026.
# Ключ: displayed leech = native_leech * bloodbound, поэтому
# native = displayed / blood. Сравниваем ОБА стата отдельно.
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


# Факт со скриншотов: grade, displayed, bloodbound, mana value
shots = [
    (87, 5.833e21, 155179.23, 9.825e30),
    (89, 2.139e22, 205867.96, 7.860e31),
    (91, 7.840e22, 273114.08, 6.288e32),
    (93, 2.874e23, 362326.03, 5.030e33),
    (95, 1.054e24, 480678.94, 4.024e34),
    (97, 3.863e24, 637691.63, 3.219e35),
    (100, 4.732e24, 674826.99, 3.219e35),
]

print("Серия: 5 проходов рецепта 8, затем переход g97 -> g100")
print("step grade      displayed       blood   native=dl/blood   dl x   blood x  native x")
prev = None
for i, (g, dl, b, mv) in enumerate(shots):
    nl = dl / b
    if prev is None:
        print("%4d %5d %14.4e %11.2f %17.4e      -         -         -" % (i, g, dl, b, nl))
    else:
        pg, pdl, pb, _ = prev
        pnl = pdl / pb
        print("%4d %5d %14.4e %11.2f %17.4e %6.3f %9.4f %9.4f" % (i, g, dl, b, nl, dl / pdl, b / pb, nl / pnl))
    prev = (g, dl, b, mv)

print()
print("Множители рецепта 8 по модели: dl x3.666, blood x1.3266, native x2.7634")
print("Переход g97->g100 по факту:    dl x1.225, blood x1.0582, native x1.1576, grade +3")
print()
print("Ни один рецепт не даёт таких множителей. Проверка всех рецептов на g97:")
nl = shots[5][1] / shots[5][2]
b = shots[5][2]
best = None
for c in sorted(recipes):
    dl, gg, n, bb = apply(97, nl, b, c)
    ratio = dl / shots[6][1]
    if best is None or abs(ratio - 1) < abs(best[1] - 1):
        best = (c, ratio, dl, gg, bb)
print("  ближайший: cost=%d, dl=%.4e (факт %.4e), отн=%.3f, grade=%d, blood=%.2f" % (best[0], best[2], shots[6][1], best[1], best[3], best[4]))
print()
print("Что даёт рецепт 8 на g97 (модель): ")
dl8, g8, n8, b8 = apply(97, nl, b, 8)
print("  dl=%.4e grade=%d blood=%.2f" % (dl8, g8, b8))
print("  факт g100: dl=4.7320e+24 grade=100 blood=674826.99")
print("  => grade совпал (100), но dl и blood НЕ совпали.")
print()
print("Гипотеза: последний скриншот — камень, объединённый с ДРУГИМ камнем")
print("(не рецепт из базовых m), либо апгрейд U, либо иной рецепт.")
print("Mana value g97 и g100 одинакова (3.219e35) — это подозрительно:")
print("при росте displayed в 1.225 раза mana value должна была вырасти.")
