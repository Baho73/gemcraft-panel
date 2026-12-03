# Чтение полной таблицы gemforce table_mgcappr (combine, до 32768) и поиск лучших рецептов.
# Формат GFON: pool_zero=1 (combine), базовый m. Блок i: pool_length, записи родителей, iteration=i.
# Стоимость = i+1. Родители: value_father (iteration), offset_father, offset_mother; vm = i-1-vf.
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


def read_combine_table(path, max_cost=None):
    text = Path(path).read_text(encoding="utf-8", errors="replace")
    blocks = [b for b in text.split("\n\n") if b.strip()]
    pz = int(blocks[0].strip().splitlines()[0])
    assert pz == 1, f"ожидался combine (pool_zero=1), got {pz}"
    pools = {0: [dict(BASE["m"])]}
    result = {}
    for blk in blocks[1:]:
        lines = [l.strip() for l in blk.splitlines() if l.strip()]
        if not lines: continue
        plen = int(lines[0])
        it = int(lines[-1])
        cost = it + 1
        if max_cost and cost > max_cost: break
        recs = lines[1:-1]
        gems = []
        for r in recs:
            parts = r.split()
            vf = dec64(parts[0]); of = dec64(parts[1]); om = dec64(parts[2])
            vm = it - 1 - vf
            father = pools[vf][of]
            mother = pools[vm][om]
            gems.append(combine(father, mother))
        pools[it] = gems
        best = max(gems, key=power)
        result[cost] = dict(best=best, plen=plen)
        if cost % 4096 == 0:
            print(f"  cost {cost}: pool {plen}, best Power {power(best):.4e} Growth {math.log(power(best))/math.log(cost):.6f}", flush=True)
    return result


def main():
    print("Читаю полную таблицу table_mgcappr (combine до 32768)...")
    t = read_combine_table(r"D:\Python\gems\gemforce-tables\table_mgcappr")
    print(f"\nЗагружено стоимостей: {len(t)}, максимум {max(t)}")
    print()
    # Лучшие по Growth среди больших
    rows = []
    for c in sorted(t):
        if c < 4096: continue
        b = t[c]["best"]
        gr = math.log(power(b)) / math.log(c)
        rows.append((gr, c, b, t[c]["plen"]))
    rows.sort(reverse=True)
    print("Топ-20 по Growth (cost >= 4096):")
    print("%10s %9s %6s %10s %10s %9s %6s" % ("cost", "Growth", "grade", "leech", "blood", "Power", "pool"))
    for gr, c, b, pl in rows[:20]:
        print("%10d %9.6f %6d %10.4f %10.4f %9.4e %6d" % (c, gr, b["grade"]+1, b["leech"], b["blood"], power(b), pl))
    print()
    # Сравнение с известными
    for ref in [3070075, 6454089]:
        if ref in t:
            b = t[ref]["best"]
            print(f"Референс {ref}: Growth={math.log(power(b))/math.log(ref):.6f} grade={b['grade']+1}")
        else:
            print(f"Референс {ref}: НЕ в таблице (макс {max(t)})")


if __name__ == "__main__":
    main()
