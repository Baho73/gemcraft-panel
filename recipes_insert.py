# Поиск рецептов >4M: почему склейка готовых не работает и что работает.
# Ключевой факт: combine двух камней с Δg=0 даёт Power x1.5042 при cost x2,
# т.е. Growth = ln(1.5042)/ln(2) = 0.589 — НИЖЕ 0.647 у встроенных.
# Встроенные рецепты строятся из базовых m с оптимальной структурой,
# где на каждом узле подобраны разные грейды для максимизации max/min-обмена.
#
# Правильный подход: расширить встроенное дерево, ДОБАВИВ базовые m
# в оптимальные позиции, а не приклеивая готовые камни.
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


def insert_base(nodes, pos, letter="m"):
    """Вставить базовый камень в позицию pos: узел pos становится combine(pos, new_base)."""
    n = list(nodes)
    new_idx = len(n)
    n.append(("b", letter))
    old = n[pos]
    n[pos] = ("c", pos, new_idx)  # нельзя: pos ссылается на себя
    # правильно: заменяем узел pos на новый узел combine(old_pos_content, new_base)
    # но old_pos_content должен остаться доступным. Переносим его в новый индекс.
    n = list(nodes)
    moved_idx = len(n)
    n.append(nodes[pos])          # копия старого узла pos
    base_idx = len(n)
    n.append(("b", letter))       # новый базовый
    comb_idx = len(n)
    n.append(("c", moved_idx, base_idx))
    # все ссылки на pos в других узлах заменяем на comb_idx
    for i in range(len(n)):
        t = n[i]
        if t[0] == "c":
            a, b = t[1], t[2]
            na = comb_idx if a == pos else a
            nb = comb_idx if b == pos else b
            n[i] = ("c", na, nb)
    # корень был последним; если pos был корнем, нужно обновить
    return n


def main():
    t0 = time.time()
    built = parse_all()
    base = built[3070075]
    bg = growth(base["root"])
    print("Эталон 3M: Growth=%.6f cost=%d slots=%d nodes=%d" % (bg, base["root"]["cost"], base["peak"], base["nn"]))
    print()

    # Стратегия: вставляем базовые m в узлы дерева 3M, увеличивая стоимость.
    # Каждый вставленный m добавляет 1 к стоимости и меняет структуру.
    # Ищем позицию, дающую максимальный Growth при новой стоимости.
    # Это медленно для 278 узлов, но попробуем один шаг.
    nodes = base["nodes"]
    gems = eval_nodes(nodes)
    root = gems[-1]
    print("Перебор позиций вставки одного базового m в дерево 3M:")
    best = None
    for pos in range(len(nodes)):
        if nodes[pos][0] != "b": continue  # вставляем только рядом с базовыми
        new_nodes = insert_base(nodes, pos)
        try:
            ng = eval_nodes(new_nodes)
            nr = ng[-1]
            pk = peak_of(new_nodes)
            if pk > MAX_SLOTS: continue
            gr = growth(nr)
            if best is None or gr > best[0]:
                best = (gr, nr["cost"], nr, pk, pos)
        except Exception:
            continue
    if best:
        gr, nc, nr, pk, pos = best
        print("  лучшая вставка в узел %d: cost=%d Growth=%.6f slots=%d (%+.4f%% vs 3M)" % (pos, nc, gr, pk, (gr / bg - 1) * 100))
    else:
        print("  не найдено")
    print("время %.1fs" % (time.time() - t0))


if __name__ == "__main__":
    main()
