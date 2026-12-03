# Ключ: у Ивана в Лист1 ДВЕ таблицы: слева spec (ID 8..4194304, Value ~0.62-0.65),
# справа combine (ID 6..4194304, Value ~1.41-1.45 = log_cost(Power)).
# Правая: Value = ln(Power)/ln(cost) — Growth чистого камня! Проверим против mgcomb (Power=Leech*Blood).
import math
from recipes_study import parse_blocks, power, RES

ivan_r = {6: 1.410077, 8: 1.399942, 11: 1.417164, 16: 1.414061, 30: 1.424546, 32: 1.423699,
          56: 1.42828, 64: 1.427442, 128: 1.431338, 256: 1.434242, 512: 1.435661, 1024: 1.437381,
          2048: 1.438582, 2628: 1.439846, 4096: 1.439507, 5376: 1.44125, 8192: 1.440481,
          12497: 1.442339, 16384: 1.441497, 24157: 1.443506, 32768: 1.442596, 52273: 1.444261,
          65536: 1.443811, 105149: 1.445208, 131072: 1.444854, 218917: 1.44593, 262144: 1.445686,
          383431: 1.445528, 524288: 1.444112, 866147: 1.446079, 1048576: 1.44589,
          1594158: 1.446686, 2097152: 1.4463, 4062424: 1.446953, 4194304: 1.446793}

for f in ["mgcomb-exact.txt", "mgcomb.txt", "mgcomb-leech.txt", "leech.txt"]:
    print("=====", f)
    for i, g in enumerate(parse_blocks((RES / f).read_text(encoding="utf-8"))):
        c = g["cost"]
        if c not in ivan_r:
            continue
        p = power(g)
        growth = math.log(p) / math.log(c)
        v = ivan_r[c]
        print(f"  #{i+1:>2} cost={c:>8} Power={p:.4e} Growth={growth:.6f} Иван={v:.6f} Δ={growth-v:+.6f}")
