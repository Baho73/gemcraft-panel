# Быстрый оптимизатор мана-рецептов: DP по стоимостям с ограниченным пулом (top-K по Power на стоимость)
# + Pareto по (leech, blood). Цель: максимум Power = Leech*Blood при данной стоимости.
# Сравниваем со встроенными mgcomb при тех же стоимостях (таблица Ивана).
import math
import sys
from recipes_study import combine, power, BASE, parse_blocks, RES

TOPK = 60  # сколько камней держим на каждую стоимость


def build(budget):
    pool = {1: [dict(BASE["m"])]}
    best = {1: dict(BASE["m"])}
    for cost in range(2, budget + 1):
        cands = []
        seen = set()
        for c1 in range(1, cost // 2 + 1):
            c2 = cost - c1
            if c1 not in pool or c2 not in pool:
                continue
            for g1 in pool[c1]:
                for g2 in pool[c2]:
                    g = combine(g1, g2)
                    k = (g["grade"], round(g["leech"], 8), round(g["blood"], 8))
                    if k in seen:
                        continue
                    seen.add(k)
                    cands.append(g)
        if not cands:
            continue
        # оставляем TOPK лучших по Power + немного Pareto-разнообразия по blood
        cands.sort(key=power, reverse=True)
        keep = cands[:TOPK]
        # добавим камни с максимальным blood (другой баланс) — до TOPK/3
        by_blood = sorted(cands, key=lambda g: g["blood"], reverse=True)[:TOPK // 3]
        for g in by_blood:
            if g not in keep:
                keep.append(g)
        pool[cost] = keep
        best[cost] = keep[0]
    return best


def main():
    budget = int(sys.argv[1]) if len(sys.argv) > 1 else 2048
    best = build(budget)
    builtin = {}
    for f in ["mgcomb-exact.txt", "mgcomb.txt", "mgcomb-leech.txt"]:
        for i, g in enumerate(parse_blocks((RES / f).read_text(encoding="utf-8"))):
            builtin[g["cost"]] = (f, i + 1, g)
    print(f"{'cost':>8} {'встр P':>12} {'опт P':>12} {'выигрыш':>8} {'Gr встр':>9} {'Gr опт':>9}")
    for c in sorted(best):
        if c not in builtin:
            continue
        f, n, g = builtin[c]
        gb = best[c]
        pb, po = power(g), power(gb)
        grb = math.log(pb) / math.log(c)
        gro = math.log(po) / math.log(c)
        print(f"{c:>8} {pb:>12.4e} {po:>12.4e} {po/pb:>7.3f}x {grb:>9.6f} {gro:>9.6f}")
    # также топ по Growth среди всех стоимостей <= budget
    print("\nЛучшие по Growth (ln P / ln C):")
    rows = [(math.log(power(g)) / math.log(c), c, power(g)) for c, g in best.items() if c > 1]
    for gr, c, p in sorted(rows, reverse=True)[:15]:
        print(f"  cost={c:>6} Power={p:.4e} Growth={gr:.6f}")


if __name__ == "__main__":
    main()
