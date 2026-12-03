# Поиск рецептов >4M построением дерева ИЗ БАЗОВЫХ m (не склейкой готовых).
# Метод: расширяем встроенный рецепт 3M/4M, заменяя поддеревья на лучшие из DP-пула,
# и достраиваем стоимость до целевой добавлением оптимальных поддеревьев.
# Ограничение: пик слотов <= 36.
import sys, math, time
sys.path.insert(0, r"D:\Python\gems")
from recipes_study import RES, BASE, combine, power

MAX_SLOTS = 36


def parse_all():
    out = {}
    for fname in ["mgcomb-exact.txt", "mgcomb.txt", "mgcomb-leech.txt"]:
        for btext in [b for b in (RES / fname).read_text(encoding="utf-8").split("\n\n") if b.strip()]:
            lines = [l.strip() for l in btext.splitlines() if l.strip() and not l.strip().startswith(("#", "//"))]
            nodes = []
            for l in lines:
                if "+" in l:
                    a, b = l.split("+")
                    nodes.append(("c", int(a), int(b)))
                else:
                    nodes.append(("b", l))
            cache = {}
            def go(i):
                if i in cache: return cache[i]
                t = nodes[i]
                g = dict(BASE[t[1]]) if t[0] == "b" else combine(go(t[1]), go(t[2]))
                cache[i] = g
                return g
            root = go(len(nodes) - 1)
            def rec(i):
                t = nodes[i]
                if t[0] == "b": return 1
                return max(rec(t[1]), 1 + rec(t[2]))
            pk = rec(len(nodes) - 1)
            c = root["cost"]
            if c not in out or power(root) > power(out[c]["root"]):
                out[c] = dict(root=root, nodes=nodes, peak=pk, nn=len(nodes))
    return out


def eval_nodes(nodes):
    cache = {}
    def go(i):
        if i in cache: return cache[i]
        t = nodes[i]
        if t[0] == "b": g = dict(BASE[t[1]])
        elif t[0] == "leaf": g = dict(t[1])
        else: g = combine(go(t[1]), go(t[2]))
        cache[i] = g
        return g
    return [go(i) for i in range(len(nodes))]


def peak_of(nodes):
    def rec(i):
        t = nodes[i]
        if t[0] in ("b", "leaf"): return 1
        return max(rec(t[1]), 1 + rec(t[2]))
    return rec(len(nodes) - 1)


def growth(g):
    p = power(g)
    return math.log(p) / math.log(g["cost"]) if g["cost"] > 1 and p > 0 else 0.0


def build_pool(limit, topk=6):
    pool = {1: [dict(BASE["m"])]}
    for c in range(2, limit + 1):
        cands, seen = [], set()
        for c1 in range(1, c // 2 + 1):
            c2 = c - c1
            if c1 not in pool or c2 not in pool: continue
            for g1 in pool[c1]:
                for g2 in pool[c2]:
                    g = combine(g1, g2)
                    k = (g["grade"], round(g["leech"], 6), round(g["blood"], 6))
                    if k in seen: continue
                    seen.add(k)
                    cands.append(g)
        if cands:
            cands.sort(key=power, reverse=True)
            pool[c] = cands[:topk]
    return pool


def append_subtree(nodes, sub_nodes):
    """Добавить поддерево к корню: новый корень = combine(старый корень, корень поддерева)."""
    off = len(nodes)
    merged = list(nodes)
    for t in sub_nodes:
        if t[0] == "c":
            merged.append(("c", t[1] + off, t[2] + off))
        else:
            merged.append(t)
    merged.append(("c", off - 1, len(merged) - 1))
    return merged


def main():
    t0 = time.time()
    built = parse_all()
    base = built[3070075]
    bg = growth(base["root"])
    print("Эталон 3M: Growth=%.6f slots=%d nodes=%d" % (bg, base["peak"], base["nn"]))

    print("Строю DP-пул до 4096...")
    pool = build_pool(4096, 6)
    print("пул готов за %.1fs, стоимостей %d" % (time.time() - t0, len(pool)))

    # Стратегия: берём встроенный 3M как ядро, добавляем поддеревья из пула
    # так чтобы итоговая стоимость попала в целевой диапазон, и максимизируем Growth.
    # Добавление поддерева стоимости s к камню стоимости C:
    #   новая стоимость C+s, новый Power = combine(root, pool_best[s])
    # Перебираем s из пула, выбираем лучший прирост Growth.
    targets = [6e6, 12e6, 24e6, 48e6]
    print("\nДостройка от 3M добавлением поддеревьев из пула:")
    for target in targets:
        need = int(target) - 3070075
        best = None
        # одно поддерево нужной стоимости (если есть в пуле)
        for s in sorted(pool):
            if s > need: break
            for cand in pool[s]:
                new_root = combine(base["root"], cand)
                # стоимость должна быть точно target? нет, ищем ближайшую снизу
                nc = 3070075 + s
                if nc > target: continue
                gr = growth(new_root)
                pk = max(base["peak"], 1 + 1)  # добавление одного листа-камня
                if pk > MAX_SLOTS: continue
                if best is None or gr > best[0]:
                    best = (gr, nc, new_root, pk, "3M+%d" % s)
        if best:
            gr, nc, r, pk, desc = best
            print("  цель %5.0fM: cost=%-9d Growth=%.6f slots=%d (%s) vs 3M %+.4f%%" % (target / 1e6, nc, gr, pk, desc, (gr / bg - 1) * 100))
        else:
            print("  цель %5.0fM: не найдено" % (target / 1e6))

    # Более честно: строим дерево с нуля жадно, как встроенные рецепты
    # Встроенные используют цепочку (m+m)+m... с оптимизированными вставками.
    # Попробуем: начать с лучшего малого и наращивать, выбирая на каждом шаге
    # поддерево из пула, максимизирующее Growth итога.
    print("\nЖадная достройка от 4M (лучший встроенный большой):")
    cur = built[4194304]
    cur_nodes = list(cur["nodes"])
    cur_root = cur["root"]
    print("  старт cost=%d Growth=%.6f" % (cur_root["cost"], growth(cur_root)))
    for step in range(12):
        best = None
        for s in sorted(pool):
            if s > 4096: break
            for cand in pool[s]:
                nr = combine(cur_root, cand)
                nc = cur_root["cost"] + s
                gr = growth(nr)
                pk = max(cur["peak"], 2)
                if pk > MAX_SLOTS: continue
                if best is None or gr > best[0]:
                    best = (gr, nc, nr, pk, s, cand)
        if best is None: break
        gr, nc, nr, pk, s, cand = best
        # добавляем как leaf (готовый камень из пула) — это допустимо,
        # т.к. пул построен из базовых m
        cur_nodes.append(("leaf", cand))
        cur_nodes.append(("c", len(cur_nodes) - 2, len(cur_nodes) - 1))
        cur_root = nr
        cur = dict(root=nr, peak=pk, nn=len(cur_nodes))
        print("  +%d -> cost=%-9d Growth=%.6f slots=%d (%+.4f%% vs 3M)" % (s, nc, gr, pk, (gr / bg - 1) * 100))
        if nc > 50e6: break

    print("\nвремя %.1fs" % (time.time() - t0))


if __name__ == "__main__":
    main()
