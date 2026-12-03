# Целевой поиск: побить встроенный mana-рецепт стоимости 3 070 075 (mgcomb-leech #5).
# Стратегия: дерево встроенного рецепта + замена поддеревьев на лучшие камни той же стоимости
# из пула, построенного вокруг нужных стоимостей. Итеративно до сходимости.
import math, time, sys
from recipes_study import combine, power, BASE, parse_blocks, RES

TARGET_COST = 3070075

def tree_from_lines(lines):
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

def eval_tree(gems):
    cache = {}
    def go(i):
        if i in cache: return cache[i]
        t = gems[i]
        if t[0] == 'b':
            g = dict(BASE[t[1]])
        elif t[0] == 'leaf':
            g = t[1]
        else:
            g = combine(go(t[1]), go(t[2]))
        cache[i] = g
        return g
    return [go(i) for i in range(len(gems))]

def main():
    t0 = time.time()
    text = (RES / 'mgcomb-leech.txt').read_text(encoding='utf-8')
    blocks = [b for b in text.split('\n\n') if b.strip()]
    # mgcomb-leech: 6 блоков, каждый — один рецепт (без амп-пары); #5 = индекс 4
    lines = blocks[4].splitlines()
    gems = tree_from_lines(lines)
    nodes = eval_tree(gems)
    root = nodes[-1]
    print(f'встроенный: cost={root["cost"]} grade={root["grade"]+1} Power={power(root):.6e} Growth={math.log(power(root))/math.log(root["cost"]):.6f}')
    assert root['cost'] == TARGET_COST

    # соберём все стоимости поддеревьев
    costs = sorted({g['cost'] for g in nodes})
    print('уникальных стоимостей поддеревьев:', len(costs))

    # пул: для каждой стоимости держим топ по Power + Pareto по blood/leech
    # строим снизу вверх только для нужных стоимостей (и их разбиений)
    needed = set(costs)
    # добавим разбиения: для каждой нужной c все c1+c2=c где c1,c2 тоже нужны или малы
    # чтобы не взорваться, ограничим: строим пул для всех стоимостей до max(costs) но с TOPK маленьким
    # это дорого; вместо этого строим пул рекурсивно с мемоизацией и отсечением
    TOPK = 12
    pool = {}
    def get_pool(c):
        if c in pool: return pool[c]
        if c == 1:
            pool[1] = [dict(BASE['m'])]
            return pool[1]
        cands, seen = [], set()
        for c1 in range(1, c // 2 + 1):
            c2 = c - c1
            # ограничим глубину: если обе части не в needed и > 64, пропускаем? нет, нужно полноту
            p1, p2 = get_pool(c1), get_pool(c2)
            for g1 in p1:
                for g2 in p2:
                    g = combine(g1, g2)
                    k = (g['grade'], round(g['leech'], 6), round(g['blood'], 6))
                    if k in seen: continue
                    seen.add(k); cands.append(g)
        cands.sort(key=power, reverse=True)
        pool[c] = cands[:TOPK]
        return pool[c]
    # это рекурсия до 3 млн — нереально. Вместо: пул только для стоимостей поддеревьев + их половин
    # используем итеративный DP по отсортированным нужным стоимостям, разбиения только на нужные/малые
    print('строю пул по нужным стоимостям...')
    pool[1] = [dict(BASE['m'])]
    # DP для малых стоимостей до 4096
    for c in range(2, 4097):
        cands, seen = [], set()
        for c1 in range(1, c // 2 + 1):
            c2 = c - c1
            if c1 not in pool or c2 not in pool: continue
            for g1 in pool[c1]:
                for g2 in pool[c2]:
                    g = combine(g1, g2)
                    k = (g['grade'], round(g['leech'], 6), round(g['blood'], 6))
                    if k in seen: continue
                    seen.add(k); cands.append(g)
        if cands:
            cands.sort(key=power, reverse=True)
            pool[c] = cands[:TOPK]
    # для больших нужных стоимостей: разбиения на (малая часть <=4096) + (остаток, если он в costs или уже в пуле)
    for c in sorted(costs):
        if c <= 4096: continue
        cands, seen = [], set()
        for c1 in range(1, min(c // 2, 4096) + 1):
            c2 = c - c1
            if c1 not in pool: continue
            p2 = pool.get(c2)
            if p2 is None: continue
            for g1 in pool[c1]:
                for g2 in p2:
                    g = combine(g1, g2)
                    k = (g['grade'], round(g['leech'], 6), round(g['blood'], 6))
                    if k in seen: continue
                    seen.add(k); cands.append(g)
        if cands:
            cands.sort(key=power, reverse=True)
            pool[c] = cands[:TOPK]
    print('пул готов за', round(time.time()-t0,1), 'с; стоимостей:', len(pool))

    # локальный поиск: заменяем узел на лучший камень той же стоимости из пула
    best_power = power(root)
    improved_total = 0
    for it in range(30):
        improved = False
        nodes = eval_tree(gems)
        for i in range(len(gems)):
            c = nodes[i]['cost']
            if c < 2 or c not in pool: continue
            cur_p = power(nodes[i])
            for cand in pool[c]:
                if power(cand) <= cur_p * 1.000001: continue
                # заменим узел i на cand как новый лист
                old = gems[i]
                gems[i] = ('leaf', cand)
                new_nodes = eval_tree(gems)
                np_ = power(new_nodes[-1])
                if np_ > best_power * 1.0000001:
                    best_power = np_
                    improved = True
                    improved_total += 1
                    print(f'  итер {it}: узел {i} cost={c} -> Power корня {np_:.6e} (+{(np_/power(root)-1)*100:.3f}%)')
                    break
                else:
                    gems[i] = old
        if not improved:
            break
    print(f'итог: Power={best_power:.6e} выигрыш={best_power/power(root):.6f}x замен={improved_total} время={round(time.time()-t0,1)}с')

if __name__ == '__main__':
    main()
