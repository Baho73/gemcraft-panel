# Поиск рецептов >4M сборкой из N встроенных деревьев с ограничением пиковых слотов.
# Ключ: слоты = grade результата (подтверждено на всех встроенных).
# Лимит 36 слотов => grade до 36 => можно собрать дерево из многих частей.
# Метрика: Growth = ln(Power)/ln(cost). Ищем максимум при cost > 4M.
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
                out[c] = dict(root=root, nodes=nodes, peak=pk, nn=len(nodes))
    return out


def tree_stats(nodes):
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


def balanced_merge(parts):
    """Сбалансированное дерево из списка деревьев — минимизирует пик слотов."""
    cur = list(parts)
    while len(cur) > 1:
        nxt = []
        for i in range(0, len(cur) - 1, 2):
            nxt.append(merge_trees(cur[i], cur[i + 1]))
        if len(cur) % 2:
            nxt.append(cur[-1])
        cur = nxt
    return cur[0]


def chain_merge(parts):
    """Цепочка: ((((a+b)+c)+d)...). Пик слотов может быть выше."""
    cur = parts[0]
    for p in parts[1:]:
        cur = merge_trees(cur, p)
    return cur


def main():
    built = parse_all()
    base_growth = growth(built[3070075]["root"])
    print("Эталон 3070075: Growth=%.6f slots=%d" % (base_growth, built[3070075]["peak"]))

    # Пул частей: все встроенные от 8192 и выше
    parts_costs = [c for c in sorted(built) if c >= 8192]
    print("Частей в пуле:", len(parts_costs))

    results = []
    seen = set()

    # Перебор: N одинаковых частей рецепта C, N=2..12
    print("\n=== N одинаковых частей ===")
    for c in parts_costs:
        for n in range(2, 13):
            nc = c * n
            if nc <= 4194304 or nc > 500_000_000: continue
            parts = [built[c]["nodes"]] * n
            for name, fn in [("bal", balanced_merge), ("chain", chain_merge)]:
                merged = fn(parts)
                root, pk = tree_stats(merged)
                if pk > MAX_SLOTS: continue
                gr = growth(root)
                key = (nc, name, c, n)
                if key in seen: continue
                seen.add(key)
                results.append((gr, nc, root, pk, len(merged), "%dx%d %s" % (n, c, name)))

    results.sort(reverse=True)
    print("%10s %9s %6s %7s %9s  %s" % ("cost", "Growth", "slots", "nodes", "vs 3M", "состав"))
    for gr, nc, root, pk, nn, desc in results[:25]:
        print("%10d %9.6f %6d %7d %+8.4f%%  %s" % (nc, gr, pk, nn, (gr / base_growth - 1) * 100, desc))

    # Смешанные: разные части, сбалансированно
    print("\n=== Смешанные комбинации (2-4 части, сбалансированно) ===")
    results2 = []
    seen2 = set()
    big = [c for c in parts_costs if c >= 262144]
    for k in range(2, 5):
        for combo in itertools.combinations_with_replacement(big, k):
            nc = sum(combo)
            if nc <= 4194304 or nc > 500_000_000: continue
            if nc in seen2: continue
            parts = [built[c]["nodes"] for c in combo]
            merged = balanced_merge(parts)
            root, pk = tree_stats(merged)
            if pk > MAX_SLOTS: continue
            seen2.add(nc)
            results2.append((growth(root), nc, root, pk, len(merged), "+".join(map(str, combo))))
    results2.sort(reverse=True)
    for gr, nc, root, pk, nn, desc in results2[:20]:
        print("%10d %9.6f %6d %7d %+8.4f%%  %s" % (nc, gr, pk, nn, (gr / base_growth - 1) * 100, desc))

    print("\n=== Лучший в диапазонах (все варианты) ===")
    allres = sorted(results + results2, reverse=True)
    for lo, hi in [(4e6, 8e6), (8e6, 16e6), (16e6, 32e6), (32e6, 64e6), (64e6, 128e6), (128e6, 500e6)]:
        cand = [r for r in allres if lo <= r[1] < hi]
        if cand:
            gr, nc, root, pk, nn, desc = cand[0]
            print("  %5.0f-%5.0fM: cost=%d Growth=%.6f slots=%d (%s) vs 3M %+.4f%%" % (lo / 1e6, hi / 1e6, nc, gr, pk, desc, (gr / base_growth - 1) * 100))
        else:
            print("  %5.0f-%5.0fM: нет со слотами <=%d" % (lo / 1e6, hi / 1e6, MAX_SLOTS))


if __name__ == "__main__":
    main()
