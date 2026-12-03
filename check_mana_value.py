# Сравнение по МАНА VALUE (итоговая ценность камня), а не по displayed leech.
# Иван: два последних скриншота имеют одинаковую цену 3.219e35.
#   g97  — результат последовательных проходов рецепта 8
#   g100 — результат ОДНОГО прохода рецепта 32768
# Цена одинакова => сравниваем, что получили за те же деньги.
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


# Факт со скриншотов: grade, displayed leech, bloodbound, mana value, upgrade cost
shots = [
    ("старт",      87, 5.833e21, 155179.23, 9.825e30, 9.825e30),
    ("8 #1",       89, 2.139e22, 205867.96, 7.860e31, 7.860e31),
    ("8 #2",       91, 7.840e22, 273114.08, 6.288e32, 6.288e32),
    ("8 #3",       93, 2.874e23, 362326.03, 5.030e33, 5.030e33),
    ("8 #4",       95, 1.054e24, 480678.94, 4.024e34, 4.024e34),
    ("8 #5",       97, 3.863e24, 637691.63, 3.219e35, 3.219e35),
    ("32768",     100, 4.732e24, 674826.99, 3.219e35, 3.219e35),
]

print("Факт Ивана (mana value = цена камня):")
print("%-8s %5s %13s %12s %12s" % ("шаг", "grade", "displayed", "blood", "mana value"))
for name, g, dl, b, mv, uc in shots:
    print("%-8s %5d %13.4e %12.2f %12.4e" % (name, g, dl, b, mv))

print()
print("КЛЮЧ: mana value у g97 (после 5x8) и g100 (после 32768) ОДИНАКОВА = 3.219e35")
print("Значит оба пути стоили одинаково. Сравниваем результат:")
a = shots[5]
b_ = shots[6]
print("  5 проходов 8:  displayed %.4e  blood %.2f  grade %d" % (a[2], a[3], a[1]))
print("  один 32768:    displayed %.4e  blood %.2f  grade %d" % (b_[2], b_[3], b_[1]))
print("  отношение displayed: %.4f" % (b_[2] / a[2]))
print("  отношение blood:     %.4f" % (b_[3] / a[3]))
print()

# Сколько проходов 8 эквивалентны по цене одному 32768?
# mana value растёт как произведение множителей. Найдём сколько 8 дают ту же цену.
print("Сколько проходов 8 дают ту же mana value, что один 32768?")
nl0, b0, g0 = shots[0][2] / shots[0][3], shots[0][3], shots[0][1]
target_mv = shots[6][4]
cnl, cb, cg = nl0, b0, g0
# mana value в игре ~ displayed * cost_factor; используем отношение displayed как прокси
# но точнее: найдём k, при котором displayed после k проходов 8 == displayed после 32768
dl32, g32, nl32, b32 = apply(g0, nl0, b0, 32768)
print("  модель: один 32768 на стартовом g87 -> displayed %.4e grade %d" % (dl32, g32))
cur = nl0 * b0
k = 0
while cur < dl32 and k < 60:
    cur, cg, cnl, cb = apply(cg, cnl, cb, 8)
    k += 1
print("  модель: %d проходов 8 -> displayed %.4e grade %d (стоимость %d маны)" % (k, cur, cg, k * 8))
print("  32768 стоит 32768 маны; %d проходов 8 стоят %d маны" % (k, k * 8))
print("  выигрыш по мане: %.1f раз" % (32768 / (k * 8)))
