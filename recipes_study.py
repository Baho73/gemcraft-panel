# Изучение рецептов WGemCombiner: точная модель комбинирования из Gem.cs (исходники в корзине),
# пересчёт Power/Cost/SCoeff для встроенных mana-рецептов и сравнение с таблицей Ивана (Лист1 gemcraft.xlsx).
# Запуск: python recipes_study.py
import math
import re
from pathlib import Path

RES = Path(r"D:\$RECYCLE.BIN\S-1-5-21-2795330653-1748816140-3445252534-1001\$RPMF65E\WGemCombiner\Resources\recipes")

ORANGE, YELLOW, BLACK, RED = 1, 2, 4, 8
BASE = {
    "o": dict(color=ORANGE, cost=1, grade=0, dmg=8 / 11, leech=1.0, blood=0.0, crit=0.0),
    "y": dict(color=YELLOW, cost=1, grade=0, dmg=1.0, leech=0.0, blood=0.0, crit=1.0),
    "b": dict(color=BLACK, cost=1, grade=0, dmg=13 / 11, leech=0.0, blood=1.0, crit=0.0),
    "r": dict(color=RED, cost=1, grade=0, dmg=10 / 11, leech=0.0, blood=0.0, crit=0.0),
    "m": dict(color=ORANGE | BLACK | RED, cost=1, grade=0, dmg=0.0, leech=1.0, blood=1.0, crit=0.0),
    "k": dict(color=YELLOW | BLACK | RED, cost=1, grade=0, dmg=1.0, leech=0.0, blood=1.0, crit=1.0),
    "h": dict(color=BLACK | RED, cost=2, grade=1, dmg=0.0, leech=0.0, blood=1.0, crit=0.0),
    "g": dict(color=0, cost=1, grade=0, dmg=0.0, leech=0.0, blood=0.0, crit=0.0),
}


def cc(v1, v2, hi, lo):
    return hi * max(v1, v2) + lo * min(v1, v2)


def combine(g1, g2):
    # порядок как в Gem.cs: компонент1 — дешевле (при равенстве — младший цвет)
    if (g2["cost"], g2["color"]) < (g1["cost"], g1["color"]):
        g1, g2 = g2, g1
    color = g1["color"] | g2["color"]
    spec = g1.get("spec", False) or g2.get("spec", False) or g1["color"] != color or g2["color"] != color
    dg = abs(g1["grade"] - g2["grade"])
    if dg == 0:
        grade = g1["grade"] + 1
        kd, kb, kc, kl = (0.87, 0.71), (0.78, 0.31), (0.88, 0.5), (0.88, 0.5)
    elif dg == 1:
        grade = max(g1["grade"], g2["grade"])
        kd, kb, kc, kl = (0.86, 0.7), (0.79, 0.29), (0.88, 0.44), (0.89, 0.44)
    else:
        grade = max(g1["grade"], g2["grade"])
        kd, kb, kc, kl = (0.85, 0.69), (0.8, 0.27), (0.88, 0.44), (0.9, 0.38)
    g = dict(
        color=color, spec=spec, grade=grade, cost=g1["cost"] + g2["cost"],
        dmg=max(cc(g1["dmg"], g2["dmg"], *kd), g1["dmg"], g2["dmg"]),
        blood=cc(g1["blood"], g2["blood"], *kb),
        crit=cc(g1["crit"], g2["crit"], *kc),
        leech=cc(g1["leech"], g2["leech"], *kl),
    )
    return g


def power(g):
    if g["color"] == RED:
        return 0.0
    p = 1.0
    if g["color"] & BLACK:
        p *= g["blood"]
    if g["color"] & YELLOW:
        p *= g["dmg"] * g["crit"]
        if g["color"] & BLACK:
            p *= g["blood"]
    elif g["color"] & ORANGE:
        p *= g["leech"]
    return p


def scoeff(g):
    p = power(g)
    exp = 0.627216 if g["color"] & ORANGE else 1.414061
    return p / g["cost"] ** exp


def parse_blocks(text):
    blocks = []
    for chunk in re.split(r"\n\s*\n", text.strip()):
        lines = [l.strip() for l in chunk.splitlines() if l.strip() and not l.strip().startswith(("#", "//"))]
        gems = []  # каждая строка-буква — НОВЫЙ базовый камень (Combiner.cs: new BaseGem на каждую букву)
        for l in lines:
            m = re.match(r"^(?:\(val=\d+\)\s*)?(\d+)\s*=\s*(.+)$", l)
            expr = None
            if m:
                idx, expr = int(m.group(1)), m.group(2).strip()
                assert idx == len(gems), f"ожидался индекс {len(gems)}, строка: {l}"
            elif re.match(r"^\d+\+\d+$", l):  # сжатый формат: номер строки опущен
                expr = l
            if expr is not None:
                a, b = expr.split("+")
                gems.append(combine(gems[int(a)], gems[int(b)]))
            elif l in BASE:
                gems.append(dict(BASE[l]))
            else:
                raise ValueError(f"непонятная строка: {l}")
        blocks.append(gems[-1])
    return blocks


def main():
    rows = []
    paired = ("mgspec-exact.txt", "mgspec-appr.txt", "mgcomb-exact.txt", "mgcomb.txt", "mgcomb-leech.txt")
    single = ("leech.txt",)  # чистые оранж-камни без амп-пары
    for fname in paired:
        blocks = parse_blocks((RES / fname).read_text(encoding="utf-8"))
        for i in range(0, len(blocks), 2):
            main_g, amp = blocks[i], blocks[i + 1]
            rows.append((fname, i // 2 + 1, main_g, amp))
    for fname in single:
        blocks = parse_blocks((RES / fname).read_text(encoding="utf-8"))
        for i, g in enumerate(blocks):
            rows.append((fname, i + 1, g, None))
    print(f"{'файл':18} {'№':>2} {'грейд':>5} {'стоим.':>9} {'Power':>12} {'SCoeff':>9} {'амп г/с':>9} {'амп SC':>8}")
    for fname, n, g, amp in rows:
        if amp is None:
            print(f"{fname:18} {n:>2} {g['grade']+1:>5} {g['cost']:>9} {power(g):>12.4e} {scoeff(g):>9.6f} {'—':>9} {'—':>8}")
        else:
            print(f"{fname:18} {n:>2} {g['grade']+1:>5} {g['cost']:>9} {power(g):>12.4e} {scoeff(g):>9.6f} "
                  f"{str(amp['grade']+1)+'/'+str(amp['cost']):>9} {scoeff(amp):>8.4f}")
    # сверка с таблицей Ивана: ID 8 -> 0.624746, 16 -> 0.627216, 32 -> 0.631281, 64 -> 0.634415 ...
    ivan = {8: 0.624746, 15: 0.627271, 16: 0.627216, 32: 0.631281, 64: 0.634415, 128: 0.635184,
            256: 0.636912, 512: 0.638590, 1024: 0.640140, 2048: 0.641230, 4096: 0.642200,
            8192: 0.643070, 16384: 0.643650, 32768: 0.644250, 65536: 0.644810, 131072: 0.645190,
            262144: 0.645640, 1048576: 0.646200, 2097152: 0.646540, 4194304: 0.646840}
    print("\nСверка стоимостей с таблицей Ивана (ID = стоимость):")
    for fname, n, g, amp in rows:
        if g["cost"] in ivan:
            d = scoeff(g) - ivan[g["cost"]]
            print(f"  {fname} #{n}: cost={g['cost']}, мой SCoeff={scoeff(g):.6f}, у Ивана {ivan[g['cost']]:.6f}, Δ={d:+.6f}")
    # гипотеза: Value Ивана = leech / cost^0.627216 без blood-фактора (Power только Leech)
    print("\nГипотеза: Value = Leech/cost^0.627216 (без Blood):")
    for fname, n, g, amp in rows:
        if g["cost"] in ivan and g["color"] & ORANGE:
            v = g["leech"] / g["cost"] ** 0.627216
            d = v - ivan[g["cost"]]
            if abs(d) < 0.01:
                print(f"  {fname} #{n}: cost={g['cost']}, leech-only={v:.6f}, у Ивана {ivan[g['cost']]:.6f}, Δ={d:+.6f}")


if __name__ == "__main__":
    main()
