# Сравнение: встроенные mgcomb-рецепты vs найденный оптимум (beam search) при тех же стоимостях.
# Вопрос Ивана: можно ли повысить ману на единицу стоимости против рецептов комбайнера?
import math
from recipes_study import parse_blocks, power, RES
from recipes_opt import beam_search

ivan_costs = [8, 15, 16, 32, 64, 128, 213, 256, 367, 512, 971, 1024, 1912, 2048]

builtin = {}
for f in ["mgcomb-exact.txt", "mgcomb.txt", "mgcomb-leech.txt"]:
    for i, g in enumerate(parse_blocks((RES / f).read_text(encoding="utf-8"))):
        builtin[g["cost"]] = (f, i + 1, g)

best = beam_search(2048)
print(f"{'cost':>6} {'встроенный P':>13} {'оптимум P':>13} {'выигрыш':>8} {'Growth встр':>11} {'Growth опт':>11}")
for c in ivan_costs:
    if c not in builtin or c not in best:
        continue
    f, n, g = builtin[c]
    gb = best[c]
    pb, po = power(g), power(gb)
    grb = math.log(pb) / math.log(c)
    gro = math.log(po) / math.log(c)
    print(f"{c:>6} {pb:>13.4e} {po:>13.4e} {po/pb:>7.3f}x {grb:>11.6f} {gro:>11.6f}")
