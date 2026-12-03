# Проверка upstream-рецептов >4M из gemforce-team/gem-recipes.
# Это рецепты, построенные ТЕМ ЖЕ способом, что встроенные (из базовых m),
# а не склейкой готовых камней. Их нет в локальной копии WGemCombiner.
import sys, math, re
from pathlib import Path
sys.path.insert(0, r"D:\Python\gems")
from recipes_study import BASE, combine, power

UP = Path(r"D:\Python\gems\recipes-upstream")


def parse_upstream(path):
    """Формат: заголовок Value/Growth/Grade/Leech/Bbound/Power, затем Equations."""
    text = path.read_text(encoding="utf-8")
    meta = {}
    for k in ("Value", "Growth", "Grade", "Leech", "Bbound", "Power"):
        m = re.search(rf"^{k}:\s*([\d.]+)", text, re.M)
        if m: meta[k] = float(m.group(1))
    nodes = []
    for line in text.splitlines():
        m = re.match(r"^\(val\s*=\s*(\d+)\)\s*(\d+)\s*=\s*(.+)$", line.strip())
        if not m: continue
        val, idx, expr = int(m.group(1)), int(m.group(2)), m.group(3).strip()
        assert idx == len(nodes), f"ожидался индекс {len(nodes)}, строка: {line}"
        if "+" in expr:
            a, b = expr.split("+")
            nodes.append(("c", int(a), int(b)))
        else:
            # 'g1 m' или просто 'm'
            letter = expr.split()[-1]
            nodes.append(("b", letter))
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
    peak = rec(len(nodes) - 1)
    return meta, root, peak, len(nodes), nodes


def main():
    print("Upstream-рецепты gemforce (построены из базовых m, как встроенные):")
    print("%10s %9s %9s %6s %6s %7s  %s" % ("cost", "Growth", "мой Growth", "grade", "slots", "nodes", "сверка"))
    rows = []
    for f in sorted(UP.glob("mc*.txt")):
        meta, root, pk, nn, nodes = parse_upstream(f)
        gr = math.log(power(root)) / math.log(root["cost"])
        ok = abs(gr - meta.get("Growth", gr)) < 1e-5 and root["cost"] == int(meta.get("Value", 0))
        rows.append((root["cost"], gr, root, pk, nn, meta))
        print("%10d %9.6f %9.6f %6d %6d %7d  %s" % (
            root["cost"], meta.get("Growth", 0), gr, root["grade"] + 1, pk, nn,
            "OK" if ok else "РАСХОЖДЕНИЕ"))
    print()
    bg = 0.646991
    print("Сравнение с эталоном 3M (Growth=%.6f):" % bg)
    for c, gr, root, pk, nn, meta in sorted(rows):
        print("  cost=%-9d Growth=%.6f  %+.4f%%  grade=%d slots=%d nodes=%d" % (
            c, gr, (gr / bg - 1) * 100, root["grade"] + 1, pk, nn))
    print()
    # множители для применения к камню
    print("Множители при подстановке камня (на g87 base nl=3.759e16 b=155179.23):")
    for c, gr, root, pk, nn, meta in sorted(rows):
        # пересчитаем с подстановкой
        f = UP / ("mc%d.txt" % c)
        _, _, _, _, nodes = parse_upstream(f)
        stone = dict(color=BASE["m"]["color"], spec=True, grade=87, cost=1, dmg=0.0,
                     blood=155179.23, crit=0.0, leech=5.833e21 / 155179.23)
        cache = {}
        first = [True]
        def go(i):
            if i in cache: return cache[i]
            t = nodes[i]
            if t[0] == "b":
                g = stone if first[0] else dict(BASE[t[1]])
                first[0] = False
            else:
                g = combine(go(t[1]), go(t[2]))
            cache[i] = g
            return g
        r = go(len(nodes) - 1)
        dl0 = 5.833e21
        print("  cost=%-9d dl x%-10.4g blood x%-8.4f grade +%d" % (
            c, r["leech"] * r["blood"] / dl0, r["blood"] / 155179.23, r["grade"] + 1 - 87))


if __name__ == "__main__":
    main()
