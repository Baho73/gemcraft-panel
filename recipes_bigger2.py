# Поиск рецептов >4M: DP-пул малых + сборка больших деревьев с ограничением слотов.
# Улучшение против recipes_bigger.py: не только combine двух встроенных,
# а замена поддеревьев на лучшие камни той же стоимости из DP-пула.
import sys, math, itertools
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
                out[c] = dict(root=root, nodes=nodes, peak=pk, nn=len(nodes), src=fname)
    return out


def tree_stats(nodes):
    cache = {}
    def go(i):
        if i in cache: return cache[i]
        t = nodes[i]
        if t[0] == "b": g = dict(BASE[t[1]])
        elif t[0] == "leaf": g = t[1]
        else: g = combine(go(t[1]), go(t[2]))
        cache[i] = g
        return g
    root = go(len(nodes) - 1)
    def rec(i):
        t = nodes[i]
        if t[0] in ("b", "leaf"): return 1
        return max(rec(t[1]), 1 + rec(t[2]))
    return root, rec(len(nodes) - 1)


def merge_trees(na, nb):
    off = len(na)
    merged = list(na)
    for t in nb:
        if t[0] == "c":
            merged.append(("c", t[1] + off, t[2] + off))
        else:
            merged.append(t)
    merged.append(("c", off - 1, len(merged) - 1))
    return merged


def growth(g):
    p = power(g)
    return math.log(p) / math.log(g["cost"]) if g["cost"] > 1 and p > 0 else 0.0


def build_pool(limit=2048, topk=8):
    """DP-пул лучших камней по Power для каждой стоимости до limit."""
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


def improve_tree(nodes, pool, rounds=3):
    """Локальный поиск: заменить поддерево на лучший камень той же стоимости из пула."""
    nodes = list(nodes)
    best_root, _ = tree_stats(nodes)
    best_p = power(best_root)
    for it in range(rounds):
        improved = False
        cur_nodes, _ = tree_stats(nodes)
        # стоимость каждого узла
        cache = {}
        def cost_of(i):
            if i in cache: return cache[i]
            t = nodes[i]
            if t[0] == "b": c = 1
            elif t[0] == "leaf": c = t[1]["cost"]
            else: c = cost_of(t[1]) + cost_of(t[2])
            cache[i] = c
            return c
        costs = [cost_of(i) for i in range(len(nodes))]
        for i in range(len(nodes)):
            c = costs[i]
            if c < 2 or c not in pool: continue
            old = nodes[i]
            for cand in pool[c]:
                nodes[i] = ("leaf", cand)
                r, pk = tree_stats(nodes)
                if pk <= MAX_SLOTS and power(r) > best_p * 1.0000001:
                    best_p = power(r)
                    best_root = r
                    improved = True
                    break
                nodes[i] = old
            else:
                nodes[i] = old
        if not improved:
            break
    return nodes, best_root


def main():
    built = parse_all()
    base_growth = growth(built[3070075]["root"])
    print("Эталон 3070075: Growth=%.6f slots=%d" % (base_growth, built[3070075]["peak"]))
    print("Строю DP-пул до 2048...")
    pool = build_pool(2048, 8)
    print("пул готов, стоимостей:", len(pool))

    big = [c for c in sorted(built) if c >= 262144]
    results = []
    seen = set()
    for ca, cb in itertools.combinations_with_replacement(big, 2):
        nc = ca + cb
        if nc <= 4194304 or nc > 200_000_000: continue
        merged = merge_trees(built[ca]["nodes"], built[cb]["nodes"])
        root, pk = tree_stats(merged)
        if pk > MAX_SLOTS: continue
        # улучшаем заменой поддеревьев
        imp_nodes, imp_root = improve_tree(merged, pool, rounds=2)
        _, pk2 = tree_stats(imp_nodes)
        gr = growth(imp_root)
        if nc in seen: continue
        seen.add(nc)
        results.append((gr, nc, imp_root, pk2, len(imp_nodes), "%d+%d" % (ca, cb), growth(root)))

    results.sort(reverse=True)
    print("\nТоп кандидатов >4M после улучшения поддеревьев:")
    print("%10s %9s %9s %6s %7s %9s  %s" % ("cost", "Growth", "было", "slots", "nodes", "vs 3M", "состав"))
    for gr, nc, root, pk, nn, desc, gr0 in results[:20]:
        print("%10d %9.6f %9.6f %6d %7d %+8.4f%%  %s" % (nc, gr, gr0, pk, nn, (gr / base_growth - 1) * 100, desc))

    print("\nЛучший в диапазонах:")
    for lo, hi in [(4e6, 8e6), (8e6, 16e6), (16e6, 32e6), (32e6, 64e6)]:
        cand = [r for r in results if lo <= r[1] < hi]
        if cand:
            gr, nc, root, pk, nn, desc, gr0 = cand[0]
            print("  %4.0f-%4.0fM: cost=%d Growth=%.6f slots=%d (%s) vs 3M %+.4f%%" % (lo / 1e6, hi / 1e6, nc, gr, pk, desc, (gr / base_growth - 1) * 100))
        else:
            print("  %4.0f-%4.0fM: нет со слотами <=%d" % (lo / 1e6, hi / 1e6, MAX_SLOTS))


if __name__ == "__main__":
    main()
