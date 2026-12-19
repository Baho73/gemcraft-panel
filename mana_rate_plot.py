"""График скорости роста маны (мана в минуту) за последнюю неделю.

Скорость = (v2 - v1) / (минут между показаниями), по парам подряд идущих
принятых показаний из digit_frames/log.tsv. Берём только рост (v2 > v1) и
интервалы 2..30 мин (мельче — шум округления, длиннее — паузы игры).
Запуск: python mana_rate_plot.py [дней=7] -> mana_rate.png
"""
import math
import statistics
import sys
from datetime import datetime, timedelta

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.dates as mdates

import mana_plot as mp

HERE = mp.HERE


def rates(data, min_dt=2.0, max_dt=30.0):
    out = []
    for (t1, v1), (t2, v2) in zip(data, data[1:]):
        dm = (t2 - t1).total_seconds() / 60
        if dm < min_dt or dm > max_dt or v2 <= v1:
            continue
        rate = (v2 - v1) / dm
        out.append((t2, rate, rate / v1 * 100.0))
    return out


def rolling_median(points, window=25):
    xs, ys = [], []
    n = len(points)
    half = window // 2
    for i, (t, r, _) in enumerate(points):
        lo = max(0, i - half)
        hi = min(n, i + half + 1)
        xs.append(t)
        ys.append(statistics.median(p[1] for p in points[lo:hi]))
    return xs, ys


def main(days=7.0):
    data = mp.clean(mp.load(days))
    rs = rates(data)
    if not rs:
        print("нет данных о скорости")
        return
    # убрать выбросы скорости (>1.5 декады от локальной медианы)
    logs = [math.log10(r[1]) for r in rs]
    n = len(logs)
    half = 25
    keep = []
    for i, r in enumerate(rs):
        lo = max(0, i - half)
        hi = min(n, i + half + 1)
        if abs(logs[i] - statistics.median(logs[lo:hi])) <= 1.5:
            keep.append(r)
    rs = keep

    xs = [r[0] for r in rs]
    ys = [r[1] for r in rs]
    rel = [r[2] for r in rs]

    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(12, 8), sharex=True)
    ax1.scatter(xs, ys, s=6, alpha=0.35, color="tab:blue", label="замеры (2–30 мин)")
    mx, my = rolling_median(rs)
    ax1.plot(mx, my, color="tab:red", lw=2, label="скользящая медиана")
    ax1.set_yscale("log")
    ax1.set_ylabel("мана в минуту")
    ax1.set_title(f"Скорость роста маны за последние {days:g} дн. (медиана: {statistics.median(ys):.3g}/мин)")
    ax1.grid(alpha=0.3, which="both")
    ax1.legend(loc="upper left")

    ax2.scatter(xs, rel, s=6, alpha=0.35, color="tab:green", label="замеры")
    rx, ry = rolling_median([(r[0], r[2], 0) for r in rs])
    ax2.plot(rx, ry, color="tab:purple", lw=2, label="скользящая медиана")
    ax2.set_yscale("log")
    ax2.set_ylabel("% маны в минуту")
    ax2.set_xlabel("время (МСК)")
    ax2.grid(alpha=0.3, which="both")
    ax2.legend(loc="upper right")

    ax2.xaxis.set_major_formatter(mdates.DateFormatter("%d.%m %H:%M"))
    ax2.xaxis.set_major_locator(mdates.AutoDateLocator())
    ax2.set_xlim(data[-1][0] - timedelta(days=days), data[-1][0])
    fig.autofmt_xdate()
    fig.tight_layout()
    out = HERE / "mana_rate.png"
    fig.savefig(out, dpi=130)
    print(f"замеров: {len(rs)}, сохранено: {out}")
    print(f"последний замер: {xs[-1]:%Y-%m-%d %H:%M} = {ys[-1]:.3g}/мин ({rel[-1]:.3g}%/мин)")
    last_hour = [r for r, t in zip(rs, xs) if (xs[-1] - t).total_seconds() <= 3600]
    if last_hour:
        print(f"за последний час медиана: {statistics.median(p[1] for p in last_hour):.3g}/мин")
    # по дням
    byday = {}
    for t, r, _ in rs:
        byday.setdefault(t.date(), []).append(r)
    for d in sorted(byday):
        v = byday[d]
        print(f"{d}: n={len(v):3d} медиана {statistics.median(v):.3g}/мин")


if __name__ == "__main__":
    main(float(sys.argv[1]) if len(sys.argv) > 1 else 7.0)
