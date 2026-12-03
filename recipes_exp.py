# Подбор экспоненты: Value Ивана = Power / cost^p. Для каждого рецепта с известной парой (cost, value)
# считаем p = ln(Power/value)/ln(cost). Если модель верна — p одинаков для всех строк одной семьи.
import math
from recipes_study import parse_blocks, power, RES

ivan = {8: 0.624746, 15: 0.627271, 16: 0.627216, 32: 0.631281, 64: 0.634415, 128: 0.635184,
        213: 0.637331, 256: 0.636912, 367: 0.638829, 512: 0.638586, 971: 0.640207,
        1024: 0.640144, 1912: 0.641314, 2048: 0.641233, 4096: 0.6422, 8192: 0.643069,
        16384: 0.643645, 32768: 0.644252, 65536: 0.644807, 131072: 0.645187, 262144: 0.645635,
        724411: 0.646248, 1048576: 0.646195, 1451480: 0.64666, 2097152: 0.646537,
        3070075: 0.646991, 4194304: 0.646842}

for f in ["mgcomb-exact.txt", "mgcomb.txt", "mgcomb-leech.txt", "leech.txt", "mgspec-exact.txt", "mgspec-appr.txt"]:
    print("=====", f)
    for i, g in enumerate(parse_blocks((RES / f).read_text(encoding="utf-8"))):
        c = g["cost"]
        if c not in ivan or c < 8:
            continue
        p = power(g)
        if p <= 0:
            continue
        exp = math.log(p / ivan[c]) / math.log(c)
        # также вариант: value = leech-only
        l = g["leech"]
        expl = math.log(l / ivan[c]) / math.log(c) if l > 0 else float("nan")
        print(f"  #{i+1:>2} cost={c:>8} grade={g['grade']+1:>2}  p(Power)={exp:.6f}  p(Leech)={expl:.6f}")
