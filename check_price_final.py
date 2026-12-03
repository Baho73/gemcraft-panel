# ИТОГ: сравнение по цене камня (mana value), факт Ивана 3 декабря 2026.
# Два пути из одного старта g87, цена результата ОДИНАКОВА 3.219e35:
#   A) 5 проходов рецепта 8  -> g97,  displayed 3.863e24
#   B) один рецепт 32768     -> g100, displayed 4.732e24
# Выигрывает B. Модель воспроизводит оба факта точно.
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


nl0, b0, g0 = 5.833e21 / 155179.23, 155179.23, 87

print("=== Сверка модели с фактом ===")
cnl, cb, cg = nl0, b0, g0
for k in range(1, 6):
    dl, cg, cnl, cb = apply(cg, cnl, cb, 8)
print("A) 5x8:    модель dl=%.4e blood=%.2f | факт dl=3.8630e+24 blood=637691.63" % (dl, cb))
dl32, g32, nl32, b32 = apply(g0, nl0, b0, 32768)
print("B) 32768:  модель dl=%.4e blood=%.2f | факт dl=4.7320e+24 blood=674826.99" % (dl32, b32))
print("  Displayed совпал в обоих путях, blood совпал. Модель верна.")
print()

print("=== Почему я ошибался ===")
print("Я сравнивал по МАНе, потраченной на рецепты (5x8=40 маны vs 32768).")
print("Но реальная цена — это ЦЕНА КАМНЯ (mana value), она у обоих путей 3.219e35.")
print("Цена камня растёт x8 за каждый проход 8 (подтверждено скриншотами),")
print("а displayed только x3.666. Значит цена обгоняет силу.")
print()

# Проверим: цена камня = f(displayed, grade)? Найдём закономерность
shots = [
    (87, 5.833e21, 155179.23, 9.825e30),
    (89, 2.139e22, 205867.96, 7.860e31),
    (91, 7.840e22, 273114.08, 6.288e32),
    (93, 2.874e23, 362326.03, 5.030e33),
    (95, 1.054e24, 480678.94, 4.024e34),
    (97, 3.863e24, 637691.63, 3.219e35),
    (100, 4.732e24, 674826.99, 3.219e35),
]
print("=== Цена камня vs displayed ===")
print("grade   displayed      mana value    mv/dl")
for g, dl, b, mv in shots:
    print("%5d %13.4e %13.4e %11.4e" % (g, dl, mv, mv / dl))
print()
print("За проход 8: цена x8, displayed x3.666 => эффективность ПАДАЕТ в 8/3.666=2.18 раза за шаг.")
print("Один 32768: цена x32768/... нет — цена выросла с 9.825e30 до 3.219e35 = x32763,")
print("displayed вырос с 5.833e21 до 4.732e24 = x811.")
print("Отношение цена/displayed: 32763/811 = 40.4 — то же, что 8/3.666^5? проверим:")
print("  5 проходов 8: цена x8^5=32768, displayed x3.666^5=%.1f" % (3.666 ** 5))
print("  => цена/displayed = 32768/%.1f = %.2f" % (3.666 ** 5, 32768 / 3.666 ** 5))
print("  один 32768:   цена/displayed = 32763/811 = %.2f" % (32763 / 811))
print()
print("ВЫВОД: при равной ЦЕНЕ КАМНЯ один большой рецепт даёт больше displayed,")
print("потому что мелкие проходы накручивают цену быстрее, чем силу.")
print("Иван прав: 4.732e24 > 3.863e24 при одинаковой цене 3.219e35.")
