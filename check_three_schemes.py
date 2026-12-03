# Проверка: что именно опроверг эксперимент Ивана.
# Три РАЗНЫХ схемы, которые легко спутать:
#   A) 8 одинаковых готовых камней g87 объединить попарно (эксперимент Ивана)
#   B) один камень g87 прогнать через рецепт 8 один раз
#   C) один камень g87 прогнать через рецепт 8 восемь раз подряд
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
            g = stone if first[0] else dict(BASE[t[1]])
            first[0] = False
        else:
            g = combine(go(t[1]), go(t[2]))
        cache[i] = g
        return g
    r = go(len(nodes) - 1)
    return r["leech"] * r["blood"], r["grade"] + 1, r["leech"], r["blood"]


# Камень Ивана до тренировки: g87, displayed 5.833e21, blood 155179.23
nl, b, g = 5.833e21 / 155179.23, 155179.23, 87
print(f"Исходный камень: dl={nl*b:.4e} g{g} blood={b:.2f}")
print()

one = apply(g, nl, b, 8)
print(f"B) один рецепт 8:        dl={one[0]:.4e} g{one[1]}   факт Ивана 2.139e22")

stones = [dict(color=BASE["m"]["color"], spec=True, grade=g, cost=1, dmg=0.0, blood=b, crit=0.0, leech=nl) for _ in range(8)]
while len(stones) > 1:
    stones = [combine(stones[i], stones[i + 1]) for i in range(0, len(stones), 2)]
r = stones[0]
pair_dl = r["leech"] * r["blood"]
print(f"A) 8 камней попарно:     dl={pair_dl:.4e} g{r['grade']+1}   факт Ивана 1.985e22")
print()

print("C) 8 последовательных проходов рецепта 8 по ОДНОМУ камню:")
cnl, cb, cg = nl, b, g
for k in range(1, 9):
    dl, cg, cnl, cb = apply(cg, cnl, cb, 8)
    print(f"   проход {k}: dl={dl:.4e} g{cg}")
print()

d3, g3, _, _ = apply(g, nl, b, 3070075)
print(f"Один 3M на том же камне: dl={d3:.4e} g{g3}")
print()
print("Вывод: эксперимент Ивана опроверг схему A (объединение готовых камней),")
print("а не схему C (повторные проходы рецепта по одному камню). Это разные операции.")
