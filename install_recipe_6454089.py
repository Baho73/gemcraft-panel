# Исправление формата: AddTextFileRecipes требует строки с "=" для уравнений.
# Без "=" строка уходит в EquationsFromParentheses, которая не понимает "0+0" -> ошибка.
# Переписываем блок 6454089 в формате "индекс = lhs + rhs".
import sys, re, shutil
from pathlib import Path
sys.path.insert(0, r"D:\Python\gems")
from recipes_study import BASE, combine, power

SRC = Path(r"D:\Python\gems\recipes-upstream\mc6454089.txt")
TARGET = Path(r"G:\Archive\E-970-backup-2026-09-30\Users\baho\OneDrive\Searches\Рабочий стол\WGemCombiner-v1.2.0\recipes.txt")


def parse_upstream(path):
    text = path.read_text(encoding="utf-8")
    meta = {}
    for k in ("Value", "Growth", "Grade", "Leech", "Bbound", "Power"):
        m = re.search(rf"^{k}:\s*([\d.]+)", text, re.M)
        if m: meta[k] = float(m.group(1))
    nodes = []
    for line in text.splitlines():
        m = re.match(r"^\(val\s*=\s*(\d+)\)\s*(\d+)\s*=\s*(.+)$", line.strip())
        if not m: continue
        idx, expr = int(m.group(2)), m.group(3).strip()
        assert idx == len(nodes)
        if "+" in expr:
            a, b = expr.split("+")
            nodes.append(("c", int(a), int(b)))
        else:
            nodes.append(("b", expr.split()[-1]))
    return meta, nodes


def eval_nodes(nodes):
    cache = {}
    def go(i):
        if i in cache: return cache[i]
        t = nodes[i]
        g = dict(BASE[t[1]]) if t[0] == "b" else combine(go(t[1]), go(t[2]))
        cache[i] = g
        return g
    return [go(i) for i in range(len(nodes))]


def to_wgc_equations(nodes):
    """Формат с индексами и '=': '0 = m', '1 = 0 + 0', ...
    Combiner.cs equationParser понимает '(val=N)? index = lhs+rhs | letter'."""
    lines = []
    for i, t in enumerate(nodes):
        if t[0] == "b":
            lines.append(f"{i} = {t[1]}")
        else:
            lines.append(f"{i} = {t[1]} + {t[2]}")
    return lines


def main():
    meta, nodes = parse_upstream(SRC)
    gems = eval_nodes(nodes)
    root = gems[-1]
    assert root["cost"] == int(meta["Value"])
    print("Рецепт cost=%d Growth=%.6f — OK" % (root["cost"], meta["Growth"]))

    lines = to_wgc_equations(nodes)
    print("Строк:", len(lines))
    print("Первые 5:", lines[:5])
    print("Последние 3:", lines[-3:])

    # Восстанавливаем из бэкапа (чистый файл с комментариями)
    backup = TARGET.with_suffix(".txt.bak-6454089")
    base_text = backup.read_text(encoding="utf-8")

    header = "# Рецепт 6454089 из gemforce-team/gem-recipes (Growth 0.647338, grade 21, слотов 21)\n# Добавлен 3 декабря 2026. Источник: recipes-upstream/mc6454089.txt\n"
    block = "\n".join(lines)
    new = base_text.rstrip() + "\n\n" + header + block + "\n"
    TARGET.write_text(new, encoding="utf-8")
    print("Записано:", TARGET, "размер", TARGET.stat().st_size)

    # Проверка парсером как Combiner.cs: индекс должен совпадать с порядком
    t = TARGET.read_text(encoding="utf-8")
    blocks = [b for b in t.split("\n\n") if b.strip()]
    last = blocks[-1]
    ls = [l.strip() for l in last.splitlines() if l.strip() and not l.strip().startswith("#")]
    gems2 = []
    for l in ls:
        m = re.match(r"^(\d+)\s*=\s*(.+)$", l)
        assert m, f"не распарсилось: {l}"
        idx, expr = int(m.group(1)), m.group(2).strip()
        assert idx == len(gems2), f"индекс {idx} != {len(gems2)}"
        if "+" in expr:
            a, b = [int(x) for x in expr.split("+")]
            if a < b: a, b = b, a
            gems2.append(combine(gems2[a], gems2[b]))
        else:
            gems2.append(dict(BASE[expr]))
    r2 = gems2[-1]
    import math
    print("Проверка: cost=%d grade=%d Power=%.4f Growth=%.6f" % (
        r2["cost"], r2["grade"] + 1, power(r2), math.log(power(r2)) / math.log(r2["cost"])))
    assert r2["cost"] == 6454089
    print("OK")


if __name__ == "__main__":
    main()
