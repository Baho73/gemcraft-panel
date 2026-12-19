"""График роста маны за последнюю неделю.

Данные: digit_frames/log.tsv (время суток без даты + значение маны).
Даты восстанавливаются назад от даты последней строки (mtime файла): при движении
назад скачок времени суток вверх означает переход через полночь.
Запуск: python mana_plot.py [дней=7] -> mana_week.png
"""
import math
import re
import statistics
import sys
from datetime import datetime, timedelta
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.dates as mdates

HERE = Path(__file__).parent
LOG = HERE / "digit_frames" / "log.tsv"


def stamp_seconds(s):
    m = re.match(r"^(\d{2})(\d{2})(\d{2})", s)
    if not m:
        return None
    return int(m.group(1)) * 3600 + int(m.group(2)) * 60 + int(m.group(3))


def parse_value(parts):
    """Принятое значение маны: 4-я колонка (val), либо 3-я в старом 3-колоночном формате."""
    if len(parts) >= 4:
        c = parts[3].strip()
        if not c or c.lower() == "none":
            return None
        try:
            v = float(c.replace(",", "."))
        except ValueError:
            return None
        return v if math.isfinite(v) and v > 0 else None
    if len(parts) == 3:
        c = parts[2].strip()
        if not c or c.lower() == "none":
            return None
        try:
            v = float(c.replace(",", "."))
        except ValueError:
            return None
        return v if math.isfinite(v) and v > 0 else None
    return None


def load(days):
    lines = LOG.read_text(encoding="utf-8", errors="replace").splitlines()
    rows = []  # (tod_seconds, value)
    for line in lines:
        parts = line.split("\t")
        t = stamp_seconds(parts[0]) if parts else None
        if t is None:
            continue
        v = parse_value(parts)
        if v is None:
            continue
        rows.append((t, v))

    cur = datetime.fromtimestamp(LOG.stat().st_mtime).date()
    dated = []
    prev_t = None
    for t, v in reversed(rows):
        # переход через полночь: время суток прыгнуло вперёд (назад идём — значит
        # предыдущая строка была вчера). Мелкий откат часов (<6ч) — не полночь.
        if prev_t is not None and t > prev_t + 6 * 3600:
            cur -= timedelta(days=1)
        dated.append((datetime.combine(cur, datetime.min.time()) + timedelta(seconds=t), v))
        prev_t = t
    dated.reverse()

    cutoff = dated[-1][0] - timedelta(days=days)
    return [(dt, v) for dt, v in dated if dt >= cutoff]


def clean(data, window=501, threshold=3.0):
    """Убрать редкие сбои OCR: точка отбрасывается, если её log10 отличается от
    локальной медианы (окно window точек) больше чем на threshold декад."""
    if not data:
        return data
    logs = [math.log10(v) for _, v in data]
    n = len(logs)
    out = []
    for i, (dt, v) in enumerate(data):
        lo = max(0, i - window // 2)
        hi = min(n, i + window // 2 + 1)
        if abs(logs[i] - statistics.median(logs[lo:hi])) <= threshold:
            out.append((dt, v))
    return out


def main(days=7.0):
    data = clean(load(days))
    if not data:
        print("нет данных")
        return
    xs = [d[0] for d in data]
    ys = [d[1] for d in data]

    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(12, 8), sharex=True)
    ax1.plot(xs, ys, color="tab:blue", lw=1)
    ax1.set_ylabel("мана (линейно)")
    ax1.set_title(f"Рост маны за последние {days:g} дн. (последняя точка: {xs[-1]:%d.%m %H:%M})")
    ax1.grid(alpha=0.3)

    ax2.plot(xs, ys, color="tab:orange", lw=1)
    ax2.set_yscale("log")
    ax2.set_ylabel("мана (лог. шкала)")
    ax2.set_xlabel("время (МСК)")
    ax2.grid(alpha=0.3, which="both")

    ax2.xaxis.set_major_formatter(mdates.DateFormatter("%d.%m %H:%M"))
    ax2.xaxis.set_major_locator(mdates.AutoDateLocator())
    ax2.set_xlim(xs[-1] - timedelta(days=days), xs[-1])
    fig.autofmt_xdate()
    out = HERE / "mana_week.png"
    fig.tight_layout()
    fig.savefig(out, dpi=130)
    print(f"точек: {len(data)}, сохранено: {out}")
    print(f"первая: {xs[0]:%Y-%m-%d %H:%M:%S} = {ys[0]:.4g}")
    print(f"последняя: {xs[-1]:%Y-%m-%d %H:%M:%S} = {ys[-1]:.4g}")


if __name__ == "__main__":
    main(float(sys.argv[1]) if len(sys.argv) > 1 else 7.0)
