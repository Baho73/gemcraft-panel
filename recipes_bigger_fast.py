# Быстрый поиск рецептов >4M: работаем со СТАТАМИ корней, не перестраивая деревья.
# Обоснование: combine(a,b) зависит только от (grade,cost,blood,leech) корней.
# Пик слотов сбалансированного дерева из частей = max(peak_i) + ceil(log2(N))
# (проверено на встроенных: slots == grade).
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
                out[c] = dict(root=root, peak=pk, nn=len(nodes), nodes=nodes)
    return out


def growth(g):
    p = power(g)
    return math.log(p) / math.log(g["cost"]) if g["cost"] > 1 and p > 0 else 0.0


def slots_balanced(peaks, n):
    """Пик слотов сбалансированного дерева из n частей с пиками peaks."""
    # на каждом уровне добавляется 1 слот для уже готовой левой половины
    levels = math.ceil(math.log2(n)) if n > 1 else 0
    return max(peaks) + levels


def main():
    built = parse_all()
    base = built[3070075]["root"]
    bg = growth(base)
    print("Эталон 3070075: Growth=%.6f grade=%d slots=%d" % (bg, base["grade"] + 1, built[3070075]["peak"]))
    print()

    costs = [c for c in sorted(built) if c >= 4096]
    results = []

    # N одинаковых частей
    for c in costs:
        e = built[c]
        for n in range(2, 33):
            nc = c * n
            if nc <= 4194304: continue
            if nc > 1_000_000_000: break
            pk = slots_balanced([e["peak"]], n)
            if pk > MAX_SLOTS: break
            g = e["root"]
            acc = dict(g)
            for _ in range(n - 1):
                acc = combine(acc, g)
            results.append((growth(acc), nc, acc, pk, "%dx%d" % (n, c)))

    # Смешанные пары/тройки/четвёрки из больших
    big = [c for c in costs if c >= 262144]
    for k in (2, 3, 4):
        for combo in itertools.combinations_with_replacement(big, k):
            nc = sum(combo)
            if nc <= 4194304 or nc > 1_000_000_000: continue
            pk = slots_balanced([built[c]["peak"] for c in combo], k)
            if pk > MAX_SLOTS: continue
            gs = [built[c]["root"] for c in combo]
            # сбалансированно
            cur = list(gs)
            while len(cur) > 1:
                nxt = []
                for i in range(0, len(cur) - 1, 2):
                    nxt.append(combine(cur[i], cur[i + 1]))
                if len(cur) % 2: nxt.append(cur[-1])
                cur = nxt
            results.append((growth(cur[0]), nc, cur[0], pk, "+".join(map(str, combo))))

    # дедуп по cost, оставляем лучший Growth
    best = {}
    for gr, nc, g, pk, desc in results:
        if nc not in best or gr > best[nc][0]:
            best[nc] = (gr, nc, g, pk, desc)
    results = sorted(best.values(), reverse=True)

    print("Топ-20 по Growth (>4M, слоты <=%d):" % MAX_SLOTS)
    print("%11s %9s %6s %6s %10s  %s" % ("cost", "Growth", "grade", "slots", "vs 3M", "состав"))
    for gr, nc, g, pk, desc in results[:20]:
        print("%11d %9.6f %6d %6d %+9.4f%%  %s" % (nc, gr, g["grade"] + 1, pk, (gr / bg - 1) * 100, desc))

    print()
    print("Лучший в диапазонах:")
    for lo, hi in [(4e6, 8e6), (8e6, 16e6), (16e6, 32e6), (32e6, 64e6), (64e6, 128e6), (128e6, 256e6), (256e6, 1e9)]:
        cand = [r for r in results if lo <= r[1] < hi]
        if cand:
            gr, nc, g, pk, desc = cand[0]
            print("  %5.0f-%5.0fM: cost=%-10d Growth=%.6f grade=%-3d slots=%-3d (%s) vs 3M %+.4f%%" % (lo / 1e6, hi / 1e6, nc, gr, g["grade"] + 1, pk, desc, (gr / bg - 1) * 100))
        else:
            print("  %5.0f-%5.0fM: нет" % (lo / 1e6, hi / 1e6))

    print()
    print("Максимальный cost при слотах <=%d:" % MAX_SLOTS)
    bycost = sorted(results, key=lambda r: -r[1])
    for gr, nc, g, pk, desc in bycost[:8]:
        print("  cost=%-11d Growth=%.6f grade=%-3d slots=%-3d (%s)" % (nc, gr, g["grade"] + 1, pk, desc))


if __name__ == "__main__":
    main()
