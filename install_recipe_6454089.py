# Конвертация upstream-рецепта 6454089 в формат WGemCombiner и запись в recipes.txt
# рядом с запущенным комбайнером. Формат: уравнения "индекс = lhs + rhs" или просто "lhs+rhs",
# базовый камень — буква. Блоки разделяются пустой строкой. Комментарии # игнорируются.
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
        assert idx == len(nodes), f"индекс {idx} != {len(nodes)}"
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


def to_wgc_lines(nodes):
    """Формат WGemCombiner: первая строка — буква базового, далее 'lhs+rhs' без индексов.
    Combiner.cs сам присваивает индексы по порядку. Порядок операндов не важен (он сортирует)."""
    lines = []
    for t in nodes:
        if t[0] == "b":
            lines.append(t[1])
        else:
            lines.append(f"{t[1]}+{t[2]}")
    return lines


def main():
    meta, nodes = parse_upstream(SRC)
    gems = eval_nodes(nodes)
    root = gems[-1]
    print("Рецепт: cost=%d grade=%d Power=%.4f Growth=%.6f" % (
        root["cost"], root["grade"] + 1, power(root), meta["Growth"]))
    assert root["cost"] == int(meta["Value"]), "стоимость не совпала"
    assert abs(power(root) - meta["Power"]) / meta["Power"] < 1e-4, "Power не совпал"

    lines = to_wgc_lines(nodes)
    print("Строк в рецепте:", len(lines))
    print("Первые 5:", lines[:5])
    print("Последние 3:", lines[-3:])

    # Проверка: парсер WGemCombiner требует, чтобы индексы шли по порядку.
    # Наш формат без индексов — Combiner.cs присваивает их сам.
    # Также проверяем, что нет дубликатов пар (lhs<<16)+rhs — иначе ArgumentException.
    seen = set()
    for t in nodes:
        if t[0] == "c":
            a, b = sorted([t[1], t[2]], reverse=True)
            key = (a << 16) + b
            if key in seen:
                print("ВНИМАНИЕ: дубликат пары", a, b)
            seen.add(key)
    print("Дубликатов пар:", len(nodes) - len(seen) - sum(1 for t in nodes if t[0] == "b"))

    # Бэкап целевого файла
    backup = TARGET.with_suffix(".txt.bak-6454089")
    if not backup.exists():
        shutil.copy2(TARGET, backup)
        print("Бэкап:", backup)

    # Читаем текущее содержимое, добавляем блок
    current = TARGET.read_text(encoding="utf-8")
    block = "\n".join(lines)
    header = "# Рецепт 6454089 из gemforce-team/gem-recipes (Growth 0.647338, grade 21, слотов 21)\n# Добавлен 3 декабря 2026. Источник: recipes-upstream/mc6454089.txt\n"
    if "6454089" in current:
        print("Рецепт уже есть в файле — пропускаю запись")
        return
    new = current.rstrip() + "\n\n" + header + block + "\n"
    TARGET.write_text(new, encoding="utf-8")
    print("Записано в", TARGET)
    print("Размер файла:", TARGET.stat().st_size)


if __name__ == "__main__":
    main()
