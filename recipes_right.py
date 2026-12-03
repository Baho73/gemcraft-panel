# Правая таблица Ивана: ID 6,8,11,16,30,32,56,64... — это СТОИМОСТИ АМП-камней? Нет.
# Value ~1.41-1.45. Проверим гипотезу: это Growth = log_cost(Power) для KILL-gem (жёлтый, blood^2)?
# Или для mana с учётом того, что в игре мана-камень качает leech*blood, а таблица считает
# Power = dmg*crit*blood^2 (kill). Но ID 6,11,30,56 — нестандартные стоимости => рецепты amps!
# В mgspec-exact amps имеют стоимости 1,2,6,8,16,36,72,156,326. Не совпадает.
# Попробуем: правая = log growth ЛЕВОГО камня, но с Power включающим damage (dmg*leech*blood)?
import math
from recipes_study import parse_blocks, power, RES

ivan_r = {6: 1.410077, 8: 1.399942, 11: 1.417164, 16: 1.414061, 30: 1.424546, 32: 1.423699,
          56: 1.42828, 64: 1.427442, 128: 1.431338, 256: 1.434242, 512: 1.435661, 1024: 1.437381,
          2048: 1.438582, 2628: 1.439846, 4096: 1.439507, 5376: 1.44125, 8192: 1.440481,
          12497: 1.442339, 16384: 1.441497, 24157: 1.443506, 32768: 1.442596, 52273: 1.444261,
          65536: 1.443811, 105149: 1.445208, 131072: 1.444854, 218917: 1.44593, 262144: 1.445686,
          383431: 1.445528, 524288: 1.444112, 866147: 1.446079, 1048576: 1.44589,
          1594158: 1.446686, 2097152: 1.4463, 4062424: 1.446953, 4194304: 1.446793}

# все файлы, все камни (и main и amp), ищем cost из правой таблицы
files = ["mgspec-exact.txt", "mgspec-appr.txt", "mgcomb-exact.txt", "mgcomb.txt", "mgcomb-leech.txt",
         "leech.txt", "kgspec-exact.txt", "kgspec-appr.txt", "kgcomb-exact.txt", "kgcomb.txt", "bbound.txt"]
for f in files:
    try:
        blocks = parse_blocks((RES / f).read_text(encoding="utf-8"))
    except Exception as e:
        print(f, "parse error:", e)
        continue
    for i, g in enumerate(blocks):
        c = g["cost"]
        if c not in ivan_r:
            continue
        p = power(g)
        if p <= 1:
            continue
        gr = math.log(p) / math.log(c)
        v = ivan_r[c]
        if abs(gr - v) < 0.02:
            print(f"MATCH {f} #{i+1}: cost={c} Growth={gr:.6f} Иван={v:.6f} Δ={gr-v:+.6f}")
