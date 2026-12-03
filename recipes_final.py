# ПРОРЫВ: левая таблица Ивана (Value 0.62..) = Growth = ln(Power)/ln(cost) КАМНЯ-КОМБАЙНА mgcomb!
# (Growth чистого spec? нет — IsSpec=True даёт SCoeff; но у Ивана значение совпало с ln-ростом mgcomb).
# Значит левая таблица = mana combine (mgcomb), Value = log_cost(Power).
# Правая таблица (1.41..) = ? Проверим: ln(Power*Blood)/ln(cost)? или Power с blood^2 (kill-стиль)?
# Для mana-камня в игре мана = leech*blood, а WGC Power уже это. Правая ~1.44 ≈ ln(P)/ln(c) если P больше.
# Попробуем P_alt = leech * blood^2 (как kill gem считает blood дважды).
import math
from recipes_study import parse_blocks, power, RES, ORANGE, BLACK

ivan_l = {8: 0.624746, 15: 0.627271, 16: 0.627216, 32: 0.631281, 64: 0.634415, 128: 0.635184,
          213: 0.637331, 256: 0.636912, 367: 0.638829, 512: 0.638586, 971: 0.640207,
          1024: 0.640144, 1912: 0.641314, 2048: 0.641233, 4096: 0.6422, 8192: 0.643069,
          16384: 0.643645, 32768: 0.644252, 65536: 0.644807, 131072: 0.645187, 262144: 0.645635,
          724411: 0.646248, 1048576: 0.646195, 1451480: 0.64666, 2097152: 0.646537,
          3070075: 0.646991, 4194304: 0.646842}
ivan_r = {6: 1.410077, 8: 1.399942, 11: 1.417164, 16: 1.414061, 30: 1.424546, 32: 1.423699,
          56: 1.42828, 64: 1.427442, 128: 1.431338, 256: 1.434242, 512: 1.435661, 1024: 1.437381,
          2048: 1.438582, 2628: 1.439846, 4096: 1.439507, 5376: 1.44125, 8192: 1.440481,
          12497: 1.442339, 16384: 1.441497, 24157: 1.443506, 32768: 1.442596, 52273: 1.444261,
          65536: 1.443811, 105149: 1.445208, 131072: 1.444854, 218917: 1.44593, 262144: 1.445686,
          383431: 1.445528, 524288: 1.444112, 866147: 1.446079, 1048576: 1.44589,
          1594158: 1.446686, 2097152: 1.4463, 4062424: 1.446953, 4194304: 1.446793}

print("ЛЕВАЯ таблица = Growth mgcomb (проверка точности):")
for f in ["mgcomb-exact.txt", "mgcomb.txt", "mgcomb-leech.txt"]:
    for i, g in enumerate(parse_blocks((RES / f).read_text(encoding="utf-8"))):
        c = g["cost"]
        if c not in ivan_l:
            continue
        gr = math.log(power(g)) / math.log(c)
        print(f"  {f} #{i+1}: cost={c:>8} Growth={gr:.6f} Иван={ivan_l[c]:.6f} Δ={gr-ivan_l[c]:+.6f}")

print("\nПРАВАЯ таблица: гипотеза Growth с blood^2:")
for f in ["mgcomb-exact.txt", "mgcomb.txt", "mgcomb-leech.txt"]:
    for i, g in enumerate(parse_blocks((RES / f).read_text(encoding="utf-8"))):
        c = g["cost"]
        if c not in ivan_r:
            continue
        p2 = g["leech"] * g["blood"] ** 2
        gr2 = math.log(p2) / math.log(c)
        print(f"  {f} #{i+1}: cost={c:>8} G(b^2)={gr2:.6f} Иван={ivan_r[c]:.6f} Δ={gr2-ivan_r[c]:+.6f}")
