# Чтение таблицы gemforce table_mgspec (формат GFON) и поиск лучшего spec >2048.
# Формат блока: pool_length, затем строки "value_father offset_father offset_mother" (base64),
# затем iteration_check. Стоимость = iteration+1. Камни восстанавливаются рекурсивно.
# Spec: pool_zero=2, базовые o (leech=1,blood=0) и b (leech=0,blood=1).
import sys, math
from pathlib import Path
sys.path.insert(0, r"D:\Python\gems")
from recipes_study import BASE, combine, power

B64 = "0123456789:;<=>?@ABCDEFGHIJKLMNOPQRSTUVWXYZ[\\]^_`abcdefghijklmno"
DEC = {c: i for i, c in enumerate(B64)}


def dec64(s):
    n = 0
    for m, c in enumerate(s):
        n += DEC[c] << (6 * m)
    return n


def read_table(path):
    """Возвращает dict cost -> list of gems (восстановленных).
    Формат GFON: блок 0 = pool_zero + базовые записи + iteration 0.
    Блок i (i>=1): pool_length, записи родителей, iteration_check=i.
    Стоимость камня = iteration+1. Родители: value_father (iteration), offset_father, offset_mother.
    value_mother = i - value_father (т.к. cost_f + cost_m = i+1 => (vf+1)+(vm+1)=i+1 => vm=i-vf-1).
    Но в коде gemforce: value_mother = i-1-value_father, где i — индекс пула (0-based для стоимости 1).
    Здесь iteration it соответствует стоимости it+1, пул索引 it. Родитель из пула vf (стоимость vf+1),
    мать из пула it-1-vf (стоимость it-vf). Сумма стоимостей: (vf+1)+(it-vf)=it+1. Верно.
    """
    text = Path(path).read_text(encoding="utf-8")
    blocks = [b for b in text.split("\n\n") if b.strip()]
    pz = int(blocks[0].strip().splitlines()[0])
    assert pz == 2, f"ожидался spec (pool_zero=2), got {pz}"
    base_o = dict(BASE["o"])
    base_b = dict(BASE["b"])
    # пул итерации 0 = стоимость 1: два базовых
    pools = {0: [base_o, base_b]}
    result = {}
    for blk in blocks[1:]:
        lines = [l.strip() for l in blk.splitlines() if l.strip()]
        if not lines: continue
        plen = int(lines[0])
        it = int(lines[-1])
        cost = it + 1
        recs = lines[1:-1]
        assert len(recs) == plen, f"cost {cost}: plen {plen} != {len(recs)}"
        gems = []
        for r in recs:
            parts = r.split()
            vf = dec64(parts[0])
            of = dec64(parts[1])
            om = dec64(parts[2])
            vm = it - 1 - vf
            father = pools[vf][of]
            mother = pools[vm][om]
            gems.append(combine(father, mother))
        pools[it] = gems
        best = max(gems, key=power)
        result[cost] = dict(best=best, pool=gems, plen=plen)
    return result


def main():
    t = read_table(r"D:\Python\gems\gemforce-tables\table_mgspec")
    print("Таблица table_mgspec: стоимостей %d, максимум %d" % (len(t), max(t)))
    print()
    print("Лучший spec по стоимости (Power = leech*blood, SCoeff = Power/cost^0.627216):")
    print("%8s %6s %10s %10s %9s %6s" % ("cost", "grade", "leech", "blood", "Power", "SCoeff"))
    rows = []
    for c in sorted(t):
        b = t[c]["best"]
        sc = power(b) / c ** 0.627216
        rows.append((c, b, sc))
        if c >= 256:
            print("%8d %6d %10.4f %10.4f %9.4f %9.6f" % (c, b["grade"] + 1, b["leech"], b["blood"], power(b), sc))
    print()
    # Лучший SCoeff среди всех
    best_sc = max(rows, key=lambda r: r[2])
    print("Максимальный SCoeff во всей таблице: cost=%d SCoeff=%.6f grade=%d" % (best_sc[0], best_sc[2], best_sc[1]["grade"] + 1))
    print()
    # Тренд после 2048
    print("Есть ли стоимости >2048 в таблице?", [c for c in sorted(t) if c > 2048][:20])
    print()
    # Сравним с встроенным mgspec-appr 2048
    print("Встроенный mgspec-appr 2048: Power=86.8205 SCoeff=0.727282")
    if 2048 in t:
        b = t[2048]["best"]
        print("Таблица 2048: Power=%.4f SCoeff=%.6f grade=%d" % (power(b), power(b) / 2048 ** 0.627216, b["grade"] + 1))


if __name__ == "__main__":
    main()
