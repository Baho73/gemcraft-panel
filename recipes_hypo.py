# Проверка гипотезы: таблица Ивана (Лист1) = mana-gem spec-рецепты, Value = Power/cost^0.627216,
# где Power = Leech * Blood (без квадрата blood — т.к. нет жёлтого).
# Перебираем варианты модели против известных пар (cost, value) Ивана.
import itertools
from recipes_study import parse_blocks, power, RES, ORANGE, BLACK, YELLOW

ivan = {8: 0.624746, 15: 0.627271, 16: 0.627216, 32: 0.631281, 64: 0.634415, 128: 0.635184,
        213: 0.637331, 256: 0.636912, 367: 0.638829, 512: 0.638586, 971: 0.640207,
        1024: 0.640144, 1912: 0.641314, 2048: 0.641233, 4096: 0.6422, 8192: 0.643069,
        16384: 0.643645, 32768: 0.644252, 65536: 0.644807, 131072: 0.645187, 262144: 0.645635,
        724411: 0.646248, 1048576: 0.646195, 1451480: 0.64666, 2097152: 0.646537,
        3070075: 0.646991, 4194304: 0.646842}

files = ["mgspec-exact.txt", "mgspec-appr.txt", "mgcomb-exact.txt", "mgcomb.txt", "mgcomb-leech.txt", "leech.txt"]
allg = []
for f in files:
    for i, g in enumerate(parse_blocks((RES / f).read_text(encoding="utf-8"))):
        allg.append((f, i + 1, g))

print("Совпадения cost с таблицей Ивана и разные метрики:")
print(f"{'файл':20} {'№':>3} {'cost':>9} {'Power':>11} {'P/c^.6272':>10} {'L/c^.6272':>10} {'LB/c^.6272':>10} {'Иван':>9}")
for f, n, g in allg:
    c = g["cost"]
    if c not in ivan:
        continue
    p = power(g)
    l = g["leech"]
    lb = g["leech"] * (g["blood"] or 1)
    e = c ** 0.627216
    print(f"{f:20} {n:>3} {c:>9} {p:>11.4e} {p/e:>10.6f} {l/e:>10.6f} {lb/e:>10.6f} {ivan[c]:>9.6f}")
