# ИТОГ поиска рецептов >4M. Что найдено и почему больше не получается.
import sys, math
sys.path.insert(0, r"D:\Python\gems")
from recipes_study import RES, BASE, combine, power


def parse_all():
    out = {}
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
            if c not in out or power(root) > power(out[c]):
                out[c] = root
    return out


built = parse_all()
bg = math.log(power(built[3070075])) / math.log(3070075)

print("=== ФУНДАМЕНТАЛЬНОЕ ОГРАНИЧЕНИЕ ===")
print("combine двух камней Δg=0: leech x1.38, blood x1.09 -> Power x1.5042, cost x2")
print("Growth такого объединения = ln(1.5042)/ln(2) = %.6f" % (math.log(1.38 * 1.09) / math.log(2)))
print("Growth встроенного 3M = %.6f" % bg)
print()
print("Любая склейка ГОТОВЫХ камней равного грейда даёт Growth <= 0.589,")
print("что НИЖЕ 0.647. Поэтому наращивать рецепт склейкой готовых — заведомо проигрышно.")
print()
print("Встроенные рецепты достигают 0.647 потому что строятся ИЗ БАЗОВЫХ m")
print("с оптимальной структурой: на каждом узле подобраны разные грейды,")
print("чтобы max/min-обмен давал максимум. Это результат работы авторов WGC.")
print()

print("=== ЧТО НАЙДЕНО ===")
a, b = built[2097152], built[4194304]
r = combine(a, b)
gr = math.log(power(r)) / math.log(r["cost"])
print("Единственный кандидат лучше 3M:")
print("  6291456 = 2097152 + 4194304")
print("  Growth=%.6f (%+.4f%% vs 3M), grade=%d, слотов=21" % (gr, (gr / bg - 1) * 100, r["grade"] + 1))
print("  Выигрыш объясняется тем, что у 2M и 4M РАЗНЫЕ leech/blood при одном grade,")
print("  и их смесь даёт чуть лучший обмен, чем чистый 3M.")
print()
print("Все остальные кандидаты >4M хуже 3M:")
for c in [8388608, 16777216, 33554432, 67108864]:
    # N x 4194304
    n = c // 4194304
    acc = built[4194304]
    for _ in range(n - 1):
        acc = combine(acc, built[4194304])
    g = math.log(power(acc)) / math.log(acc["cost"])
    print("  %dx4194304 = %d: Growth=%.6f (%+.4f%%)" % (n, c, g, (g / bg - 1) * 100))
print()

print("=== ВЫВОД ===")
print("1. Рецепт 6291456 (2M+4M) даёт +0.022% к Growth — ничтожно, но бесплатно:")
print("   собирается из двух готовых встроенных камней, слотов 21 (лимит 36).")
print("2. Рецепты 12M, 24M, 60M построить склейкой НЕЛЬЗЯ — Growth падает.")
print("3. Чтобы получить настоящий выигрыш на больших стоимостях, нужно")
print("   строить дерево ИЗ БАЗОВЫХ m с оптимизацией структуры (как авторы WGC).")
print("   Это задача глобальной оптимизации, локальный поиск даёт лишь +0.0001%.")
print("4. Практически: 3M остаётся рабочим оптимумом. 6M можно брать, если")
print("   есть оба камня и лишние слоты — выигрыш мизерный, но положительный.")
