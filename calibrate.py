# Калибровка модели по 4 скриншотам Ивана.
# Отображаемый leech = native_leech * blood_mult.
# При комбинировании игра смешивает NATIVE leech и blood отдельно.
# Проверяем: combine(stone_g87, recipe_1024) должен дать stone_g95.

def cc(v1, v2, hi, lo):
    return hi * max(v1, v2) + lo * min(v1, v2)

# Из скриншотов (displayed leech, blood multiplier)
stones = {
    87: (5.833e21, 155179.23),
    95: (4.931e23, 410225.93),
    103: (4.168e25, 1084460.42),
    105: (4.533e25, 1108095.56),
}

for g, (dl, bm) in stones.items():
    nl = dl / bm
    print(f"g{g}: displayed_leech={dl:.4e} blood_mult={bm:.2f} native_leech={nl:.4e}")

# Рецепт 1024 из mgcomb-exact: grade=9 (грейд 10 в игре), cost=1024
# Нужно знать native leech и blood рецепта. Из модели WGC рецепт строится из базовых m.
# Пересчитаем рецепт 1024 через нашу модель чтобы получить его native leech/blood.
import sys
sys.path.insert(0, r"D:\Python\gems")
from recipes_study import parse_blocks, RES, power

blocks = parse_blocks((RES / "mgcomb-exact.txt").read_text(encoding="utf-8"))
# mgcomb-exact: 14 блоков, чередование main/amp; cost=1024 это индекс 11 (0-based)
r = None
for i, g in enumerate(blocks):
    if g["cost"] == 1024:
        r = g
        print(f"\nРецепт 1024 (блок {i}): grade={r['grade']+1} leech={r['leech']:.6e} blood={r['blood']:.6e} power={power(r):.6e}")
        break
if r is None:
    print("рецепт 1024 не найден"); sys.exit(1)

# Проверка g87 -> g95 рецептом 1024 (Δg = 87-9 = 78 >= 2)
s87_nl = stones[87][0] / stones[87][1]
s87_b = stones[87][1]
r_nl = r["leech"]
r_b = r["blood"]

res_nl = cc(s87_nl, r_nl, 0.90, 0.38)
res_b = cc(s87_b, r_b, 0.80, 0.27)
res_dl = res_nl * res_b
print(f"\ng87 + рецепт 1024 (Δg>=2):")
print(f"  native_leech: {s87_nl:.4e} + {r_nl:.4e} -> {res_nl:.4e}")
print(f"  blood: {s87_b:.2f} + {r_b:.4e} -> {res_b:.2f}")
print(f"  displayed_leech预测: {res_dl:.4e}")
print(f"  displayed_leech факт (g95): {stones[95][0]:.4e}")
print(f"  отношение: {res_dl/stones[95][0]:.4f}")

# Может быть grade рецепта не 9? Попробуем разные Δg коэффициенты
print("\nПодбор коэффициентов под факт g95:")
target_nl = stones[95][0] / stones[95][1]
target_b = stones[95][1]
# res_nl = hi*s87_nl + lo*r_nl (если s87 > r) => hi = (target_nl - lo*r_nl)/s87_nl
for lo in [0.38, 0.44, 0.50]:
    hi = (target_nl - lo * r_nl) / s87_nl
    print(f"  leech: lo={lo} -> hi={hi:.4f}")
for lo in [0.27, 0.29, 0.31]:
    hi = (target_b - lo * r_b) / s87_b
    print(f"  blood: lo={lo} -> hi={hi:.4f}")
