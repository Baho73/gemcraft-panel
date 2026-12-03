# Таблица Ивана — это mana-gem SPEC (mgspec): Value = Power/cost^0.627216 c учётом амп-камня?
# Проверяем: spec-рецепт + амп в усилителе. В игре итог = Power_main * (Power_amp)^k? Нет —
# в WGC spec-камень ставят в башню, амп рядом. Проверим гипотезу Value_main_with_amp:
# value = (Power_main / cost_main^p) где cost_main включает амп? Или value учитывает grade?
# Сначала просто: для mgspec пар (main, amp) посчитаем разные комбинации против Ивана.
import math
from recipes_study import parse_blocks, power, RES

ivan = {8: 0.624746, 16: 0.627216, 32: 0.631281, 64: 0.634415, 128: 0.635184, 256: 0.636912,
        512: 0.638586, 1024: 0.640144, 2048: 0.641233}

for f in ["mgspec-exact.txt", "mgspec-appr.txt"]:
    blocks = parse_blocks((RES / f).read_text(encoding="utf-8"))
    print("=====", f)
    for i in range(0, len(blocks), 2):
        g, amp = blocks[i], blocks[i + 1]
        c = g["cost"]
        if c not in ivan:
            continue
        pm, pa = power(g), power(amp)
        cm, ca = c, amp["cost"]
        v = ivan[c]
        # гипотезы нормировки
        h = {
            "P/c^.6272": pm / cm ** 0.627216,
            "P/(c+ca)^.6272": pm / (cm + ca) ** 0.627216,
            "P*Pa/(c+ca)^.6272": pm * pa / (cm + ca) ** 0.627216,
            "P*Pa/c^.6272": pm * pa / cm ** 0.627216,
            "P*(1+Pa)/c^.6272": pm * (1 + pa) / cm ** 0.627216,
        }
        print(f"  cost={c:>5} amp={ca:>4} Power={pm:.4e} Pa={pa:.3f} Иван={v:.6f}")
        for name, val in h.items():
            print(f"    {name:22} = {val:.6f}  Δ={val - v:+.6f}")
