# Оптимизация мана-рецептов: цель Ивана — максимум маны на единицу суммарной стоимости.
# Модель WGC (Gem.cs): Power = Leech*Blood (mana), стоимость = число базовых камней.
# Метрики: Growth = ln(P)/ln(C) (таблица Ивана слева) и SCoeff = P/C^0.627216 (spec-нормировка).
# Задача: при фиксированном бюджете C найти рецепт с макс Power; сравнить со встроенными mgcomb.
# Подход: beam search по парам (комбинациям) с дедупликацией по (grade, cost, округлённые статы).
import math
from recipes_study import combine, power, BASE, ORANGE, BLACK, RED

MANA = ORANGE | BLACK | RED


def key(g):
    return (g["grade"], g["cost"], round(g["leech"], 9), round(g["blood"], 9))


def beam_search(budget, width=4000, max_grade=24):
    """Все камни стоимости <= budget; храним лучшие по Power на (cost, grade) + Pareto по leech/blood."""
    # pool[cost] = список недоминируемых камней (по leech и blood при данном grade)
    pool = {1: [dict(BASE["m"])]}
    best_by_cost = {1: dict(BASE["m"])}
    seen = {key(BASE["m"])}
    for cost in range(2, budget + 1):
        cands = []
        for c1 in range(1, cost // 2 + 1):
            c2 = cost - c1
            if c1 not in pool or c2 not in pool:
                continue
            for g1 in pool[c1]:
                for g2 in pool[c2]:
                    if g1["grade"] > max_grade or g2["grade"] > max_grade:
                        continue
                    g = combine(g1, g2)
                    k = key(g)
                    if k in seen:
                        continue
                    seen.add(k)
                    cands.append(g)
        # недоминируемые: при одном grade оставляем Pareto по (leech, blood)
        by_grade = {}
        for g in cands:
            by_grade.setdefault(g["grade"], []).append(g)
        keep = []
        for grade, gs in by_grade.items():
            gs.sort(key=lambda g: (-g["leech"], -g["blood"]))
            pareto = []
            best_blood = -1
            for g in gs:
                if g["blood"] > best_blood:
                    pareto.append(g)
                    best_blood = g["blood"]
            keep.extend(pareto)
        if keep:
            pool[cost] = keep
            best_by_cost[cost] = max(keep, key=power)
    return best_by_cost


def main():
    import sys
    budget = int(sys.argv[1]) if len(sys.argv) > 1 else 512
    best = beam_search(budget)
    print(f"{'cost':>8} {'grade':>5} {'Power':>12} {'Growth':>9} {'SCoeff':>9}")
    for c in sorted(best):
        g = best[c]
        p = power(g)
        gr = math.log(p) / math.log(c) if c > 1 else 0
        sc = p / c ** 0.627216
        print(f"{c:>8} {g['grade']+1:>5} {p:>12.4e} {gr:>9.6f} {sc:>9.6f}")


if __name__ == "__main__":
    main()
