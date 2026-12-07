"""Проверка beam search по разбиениям на leech table до 8.4M.
Сравниваем лучший Growth при beam=20 vs полный перебор (mc6454089 G=0.647338).
"""
import sys, math
from pathlib import Path
sys.path.insert(0, r"D:\Python\gems")
from recipes_study import BASE, combine, power

B64 = "0123456789:;<=>?@ABCDEFGHIJKLMNOPQRSTUVWXYZ[\\]^_`abcdefghijklmno"
DEC = {c: i for i, c in enumerate(B64)}

def dec64(s):
    n = 0
    for m, c in enumerate(s):
        n += DEC.get(c, 0) << (6 * m)
    return n

def load_table(path, max_cost):
    t = Path(path).read_text(encoding="utf-8", errors="replace")
    blocks = [b for b in t.split("\n\n") if b.strip()]
    pools = [[dict(BASE["m"])]]
    for bi in range(1, min(len(blocks), max_cost + 1)):
        b = blocks[bi]
        lines = [l.strip() for l in b.splitlines() if l.strip()]
        plen = int(lines[0])
        gems = []
        for r in lines[1:plen + 1]:
            p = r.split()
            vf = dec64(p[0]); of = dec64(p[1]); om = dec64(p[2])
            vm = bi - 1 - vf
            gems.append(combine(pools[vf][of], pools[vm][om]))
        pools.append(gems)
        if bi % 2000000 == 0:
            print(f"  loaded {bi}", flush=True)
    return pools

def beam_build(base_pools, start, end, beam_width):
    """Строим пулы от start до end используя только топ-beam_width разбиений."""
    pools = list(base_pools)  # копия базы
    for cost in range(start, end + 1):
        j0 = max(1, cost // 11)
        eoc = cost // 2
        # Оцениваем каждое разбиение по произведению лучших Power частей
        splits = []
        for c1 in range(j0, eoc + 1):
            c2 = cost - c1
            if c1 >= len(pools) or c2 >= len(pools):
                continue
            p1 = pools[c1]; p2 = pools[c2]
            if not p1 or not p2:
                continue
            bp1 = max(power(g) for g in p1)
            bp2 = max(power(g) for g in p2)
            splits.append((bp1 * bp2, c1))
        splits.sort(reverse=True)
        splits = splits[:beam_width]
        
        cands = []
        for _, c1 in splits:
            c2 = cost - c1
            for g1 in pools[c1]:
                for g2 in pools[c2]:
                    dg = abs(g1["grade"] - g2["grade"])
                    if dg > 2:
                        continue
                    cands.append(combine(g1, g2))
        # Pareto + cap
        if cands:
            cands.sort(key=lambda g: power(g), reverse=True)
            cands = cands[:32]
        pools.append(cands)
        if cost % 100000 == 0:
            best_g = max((math.log(power(g))/math.log(cost) for g in cands if power(g) > 0), default=0)
            print(f"  beam cost {cost}: pool {len(cands)}, best G={best_g:.6f}", flush=True)
    return pools

if __name__ == "__main__":
    print("Loading reference table...", flush=True)
    ref = load_table(r"D:\Python\gems\gemforce-tables\table_leech_full", 8388608)
    print(f"Reference: {len(ref)} costs", flush=True)
    
    # Лучший в reference
    best_ref = (0, 0)
    for c in range(1, len(ref)):
        for g in ref[c]:
            p = power(g)
            if p > 0:
                gr = math.log(p) / math.log(c + 1)
                if gr > best_ref[0]:
                    best_ref = (gr, c + 1)
    print(f"Ref best: cost={best_ref[1]} G={best_ref[0]:.6f}", flush=True)
    
    # Beam build от 8388609 до 8500000 (небольшой диапазон для проверки)
    print("\nBeam=20 build from 8388609 to 8500000...", flush=True)
    beam_pools = beam_build(ref, 8388609, 8500000, 20)
    
    best_beam = (0, 0)
    for c in range(8388609, len(beam_pools)):
        for g in beam_pools[c]:
            p = power(g)
            if p > 0:
                gr = math.log(p) / math.log(c + 1)
                if gr > best_beam[0]:
                    best_beam = (gr, c + 1)
    print(f"\nBeam best: cost={best_beam[1]} G={best_beam[0]:.6f}", flush=True)
    print(f"Ref best:  cost={best_ref[1]} G={best_ref[0]:.6f}", flush=True)
    print(f"Match: {abs(best_beam[0] - best_ref[0]) < 0.0001}", flush=True)
