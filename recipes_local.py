# Локальный поиск: стартуем со встроенного рецепта (дерево), мутации = замена поддерева на другой
# камень той же стоимости из пула DP; принимаем если Power вырос. Цель: побить mgcomb при той же cost.
import math, random, time
from recipes_study import combine, power, BASE, parse_blocks, RES

random.seed(42)

def tree_from_recipe(lines):
    gems = []
    for l in lines:
        l = l.strip()
        if not l or l.startswith(('#', '//')):
            continue
        if '+' in l:
            a, b = l.split('+')
            gems.append(('c', int(a), int(b)))
        else:
            gems.append(('b', l))
    return gems

def eval_tree(gems, idx=None):
    cache = {}
    def go(i):
        if i in cache:
            return cache[i]
        t = gems[i]
        if t[0] == 'b':
            g = dict(BASE[t[1]])
        else:
            g = combine(go(t[1]), go(t[2]))
        cache[i] = g
        return g
    return go(len(gems) - 1 if idx is None else idx)

def main():
    # пул камней по стоимости из быстрого DP (TOPK=24, до 512) — пересчитаем компактно
    TOPK = 24
    pool = {1: [dict(BASE['m'])]}
    for cost in range(2, 513):
        cands, seen = [], set()
        for c1 in range(1, cost // 2 + 1):
            c2 = cost - c1
            if c1 not in pool or c2 not in pool:
                continue
            for g1 in pool[c1]:
                for g2 in pool[c2]:
                    g = combine(g1, g2)
                    k = (g['grade'], round(g['leech'], 7), round(g['blood'], 7))
                    if k in seen:
                        continue
                    seen.add(k)
                    cands.append(g)
        if cands:
            cands.sort(key=power, reverse=True)
            pool[cost] = cands[:TOPK]
    print('пул готов')

    # берём встроенные рецепты mgcomb-exact как деревья
    text = (RES / 'mgcomb-exact.txt').read_text(encoding='utf-8')
    blocks = [b for b in text.split('\n\n') if b.strip()]
    results = []
    for bi in range(0, len(blocks), 2):
        lines = blocks[bi].splitlines()
        gems = tree_from_recipe(lines)
        g0 = eval_tree(gems)
        c = g0['cost']
        p0 = power(g0)
        # локальный поиск: заменяем случайный узел на камень той же стоимости из пула
        best_g, best_p = g0, p0
        # представим дерево как список узлов с поддеревьями; мутация: выбрать узел, заменить его
        # поддерево на готовый камень из пула той же стоимости (как новый базовый лист-камень)
        # для простоты: работаем с рекурсией и кэшем стоимостей
        def subtree_costs(i, acc):
            t = gems[i]
            if t[0] == 'b':
                acc[i] = BASE[t[1]]['cost']
            else:
                subtree_costs(t[1], acc)
                subtree_costs(t[2], acc)
                acc[i] = acc[t[1]] + acc[t[2]]
            return acc
        costs = subtree_costs(len(gems) - 1, {})
        # кандидаты на замену: узлы чья стоимость есть в пуле и > 1
        nodes = [i for i in costs if costs[i] > 1 and costs[i] in pool]
        improved = True
        it = 0
        while improved and it < 200:
            improved = False
            it += 1
            for i in nodes:
                cc = costs[i]
                for cand in pool[cc]:
                    # заменим узел i на cand: пересчитаем дерево с заменой
                    def go(j):
                        if j == i:
                            return cand
                        t = gems[j]
                        if t[0] == 'b':
                            return dict(BASE[t[1]])
                        return combine(go(t[1]), go(t[2]))
                    g = go(len(gems) - 1)
                    p = power(g)
                    if p > best_p * 1.0001:
                        best_p = p
                        best_g = g
                        improved = True
        results.append((c, p0, best_p))
        print(f'cost={c:>5} встр={p0:.4e} после ЛП={best_p:.4e} выигрыш={best_p/p0:.4f}x')
    print('готово')

if __name__ == '__main__':
    main()
