# Поиск рецептов >4M с ограничением пиковых слотов.
# Механика: камень подставляется вместо первого базового m, cost умножается.
# Метрика: Growth = ln(Power)/ln(cost) — чем выше, тем лучше при равной цене камня.
# Слоты: пик post-order обхода дерева (как в WGC), лимит 36.
import sys, math, itertools
sys.path.insert(0, r"D:\Python\gems")
from recipes_study import RES, BASE, combine, power

MAX_SLOTS = 36


def parse_all():
    """Все встроенные mana-рецепты как деревья + точные статы + пик слотов."""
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
    """Соединить два дерева: корень = combine(root_a, root_b). Индексы b сдвинуты."""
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


def main():
    built = parse_all()
    print("Встроенные рецепты (точка отсчёта):")
    for c in sorted(built):
        if c < 262144: continue
        e = built[c]
        print("  cost=%9d g%-3d Growth=%.6f slots=%-3d nodes=%d" % (c, e["root"]["grade"] + 1, growth(e["root"]), e["peak"], e["nn"]))
    base_growth = growth(built[3070075]["root"])
    print("\nЭталон: 3070075 Growth=%.6f\n" % base_growth)

    # Кандидаты: combine двух встроенных деревьев (точные статы, не аппроксимация)
    big = [c for c in sorted(built) if c >= 8192]
    results = []
    seen = set()
    for ca, cb in itertools.combinations_with_replacement(big, 2):
        nc = ca + cb
        if nc <= 4194304: continue
        if nc > 200_000_000: continue
        na, nb = built[ca]["nodes"], built[cb]["nodes"]
        merged = merge_trees(na, nb)
        root, pk = tree_stats(merged)
        if pk > MAX_SLOTS: continue
        gr = growth(root)
        key = nc
        if key in seen: continue
        seen.add(key)
        results.append((gr, nc, root, pk, len(merged), "%d+%d" % (ca, cb)))

    results.sort(reverse=True)
    print("Кандидаты >4M, слоты <=%d, топ по Growth:" % MAX_SLOTS)
    print("%10s %8s %6s %7s %9s  %s" % ("cost", "Growth", "slots", "nodes", "vs 3M", "состав"))
    for gr, nc, root, pk, nn, desc in results[:25]:
        print("%10d %8.6f %6d %7d %+8.4f%%  %s" % (nc, gr, pk, nn, (gr / base_growth - 1) * 100, desc))

    # Лучшие по диапазонам стоимости
    print("\nЛучший рецепт в каждом диапазоне:")
    bands = [(4e6, 8e6), (8e6, 16e6), (16e6, 32e6), (32e6, 64e6), (64e6, 128e6)]
    for lo, hi in bands:
        cand = [r for r in results if lo <= r[1] < hi]
        if cand:
            gr, nc, root, pk, nn, desc = cand[0]
            print("  %5.0fM-%5.0fM: cost=%d Growth=%.6f slots=%d (%s) выигрыш vs 3M %+.4f%%" % (lo / 1e6, hi / 1e6, nc, gr, pk, desc, (gr / base_growth - 1) * 100))
        else:
            print("  %5.0fM-%5.0fM: нет кандидатов со слотами <=%d" % (lo / 1e6, hi / 1e6, MAX_SLOTS))


if __name__ == "__main__":
    main()
