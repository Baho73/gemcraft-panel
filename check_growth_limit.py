import sys, math
sys.path.insert(0, r"D:\Python\gems")
from recipes_study import RES, BASE, combine, power


def parse(fname):
    out = {}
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
        if c not in out or power(root) > power(out[c]):
            out[c] = root
    return out


built = {}
for f in ["mgcomb-exact.txt", "mgcomb.txt", "mgcomb-leech.txt"]:
    built.update(parse(f))

print("combine двух равных грейдов (Δg=0): leech x1.38, blood x1.09")
print("  Power x%.4f, cost x2 => Growth=%.6f" % (1.38 * 1.09, math.log(1.38 * 1.09) / math.log(2)))
print("  Это НИЖЕ 0.646991 у 3M => объединение одинаковых готовых камней невыгодно.")
print()

a, b = built[2097152], built[4194304]
print("Победитель 6291456 = 2097152 + 4194304:")
print("  2097152: grade=%d leech=%.4e blood=%.4e" % (a["grade"] + 1, a["leech"], a["blood"]))
print("  4194304: grade=%d leech=%.4e blood=%.4e" % (b["grade"] + 1, b["leech"], b["blood"]))
r = combine(a, b)
print("  Δg=%d" % abs(a["grade"] - b["grade"]))
print("  combine: grade=%d Power=%.4e Growth=%.6f" % (r["grade"] + 1, power(r), math.log(power(r)) / math.log(r["cost"])))
print()

# Проверим: что если собрать 6M не из двух готовых, а построить дерево с нуля
# через DP как встроенные? Встроенные строятся из базовых m, а не из готовых камней.
# Их Growth выше, потому что структура оптимизирована под max/min на каждом узле.
print("Ключ: встроенные рецепты строятся из базовых m с оптимальной структурой,")
print("а не объединением готовых камней. Поэтому их Growth выше.")
print()
print("Чтобы побить 3M, нужно строить дерево ИЗ БАЗОВЫХ m большей стоимости,")
print("а не склеивать готовые рецепты. Это задача для DP/локального поиска.")
print()

# Оценим потенциал: какой Growth достижим при cost 6M, 12M, 24M?
# Экстраполяция тренда встроенных: Growth растёт с cost, но замедляется
pts = [(c, math.log(power(g)) / math.log(c)) for c, g in sorted(built.items()) if c >= 1024]
print("Тренд Growth встроенных:")
for c, gr in pts:
    print("  cost=%9d Growth=%.6f" % (c, gr))
print()
# Аппроксимация: Growth ~ a + b*ln(cost)? или насыщается?
import statistics
xs = [math.log(c) for c, gr in pts[-8:]]
ys = [gr for c, gr in pts[-8:]]
n = len(xs)
mx, my = statistics.mean(xs), statistics.mean(ys)
b = sum((x - mx) * (y - my) for x, y in zip(xs, ys)) / sum((x - mx) ** 2 for x in xs)
a = my - b * mx
print("Линейная аппроксимация Growth = %.6f + %.6f*ln(cost)" % (a, b))
for target in [6e6, 12e6, 24e6, 48e6, 96e6]:
    pred = a + b * math.log(target)
    print("  cost=%9.0f -> предсказанный Growth=%.6f (vs 3M %.6f, %+.4f%%)" % (target, pred, 0.646991, (pred / 0.646991 - 1) * 100))
