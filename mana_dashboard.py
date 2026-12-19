"""Все графики маны на одном листе за 14 дней.

Панели (общая ось времени):
  1) мана линейно; 2) мана лог-шкала; 3) мана в минуту; 4) % маны в минуту.
Данные: digit_frames/log.tsv. Запуск: python mana_dashboard.py [дней=14] -> mana_dashboard.png
"""
import math
import statistics
import sys
from datetime import timedelta

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.dates as mdates

import mana_plot as mp
import mana_rate_plot as mr


def clean_rates(rs, half=25, threshold=1.5):
    logs = [math.log10(r[1]) for r in rs]
    n = len(logs)
    out = []
    for i, r in enumerate(rs):
        lo = max(0, i - half)
        hi = min(n, i + half + 1)
        if abs(logs[i] - statistics.median(logs[lo:hi])) <= threshold:
            out.append(r)
    return out


def main(days=14.0):
    data = mp.clean(mp.load(days))
    if not data:
        print("нет данных")
        return
    rs = clean_rates(mr.rates(data))
    xs = [d[0] for d in data]
    ys = [d[1] for d in data]
    t_end = xs[-1]
    t_start = t_end - timedelta(days=days)

    fig, axes = plt.subplots(4, 1, figsize=(13, 15), sharex=True)

    ax = axes[0]
    ax.plot(xs, ys, color="tab:blue", lw=1)
    ax.set_ylabel("мана (линейно)")
    ax.set_title(f"Мана и скорость её роста за {days:g} дн. (последняя точка: {t_end:%d.%m %H:%M})")
    ax.grid(alpha=0.3)

    ax = axes[1]
    ax.plot(xs, ys, color="tab:orange", lw=1)
    ax.set_yscale("log")
    ax.set_ylabel("мана (лог. шкала)")
    ax.grid(alpha=0.3, which="both")

    ax = axes[2]
    if rs:
        rx = [r[0] for r in rs]
        ry = [r[1] for r in rs]
        ax.scatter(rx, ry, s=6, alpha=0.35, color="tab:blue", label="замеры (2–30 мин)")
        mx, my = mr.rolling_median(rs)
        ax.plot(mx, my, color="tab:red", lw=2, label="скользящая медиана")
        ax.legend(loc="upper left")
    ax.set_yscale("log")
    ax.set_ylabel("мана в минуту")
    ax.grid(alpha=0.3, which="both")

    ax = axes[3]
    if rs:
        rx = [r[0] for r in rs]
        rel = [r[2] for r in rs]
        ax.scatter(rx, rel, s=6, alpha=0.35, color="tab:green", label="замеры")
        mx, my = mr.rolling_median([(r[0], r[2], 0) for r in rs])
        ax.plot(mx, my, color="tab:purple", lw=2, label="скользящая медиана")
        ax.legend(loc="upper right")
    ax.set_yscale("log")
    ax.set_ylabel("% маны в минуту")
    ax.set_xlabel("время (МСК)")
    ax.grid(alpha=0.3, which="both")

    ax.xaxis.set_major_formatter(mdates.DateFormatter("%d.%m %H:%M"))
    ax.xaxis.set_major_locator(mdates.AutoDateLocator())
    ax.set_xlim(t_start, t_end)
    fig.autofmt_xdate()

    out = mp.HERE / "mana_dashboard.png"
    fig.tight_layout()
    fig.savefig(out, dpi=130)
    print(f"точек маны: {len(data)}, замеров скорости: {len(rs)}, сохранено: {out}")
    print(f"период: {t_start:%Y-%m-%d %H:%M} -> {t_end:%Y-%m-%d %H:%M}")
    print(f"мана: {ys[0]:.3g} -> {ys[-1]:.3g}")
    if rs:
        print(f"скорость: последняя {rs[-1][1]:.3g}/мин ({rs[-1][2]:.3g}%/мин), медиана {statistics.median(r[1] for r in rs):.3g}/мин")


if __name__ == "__main__":
    main(float(sys.argv[1]) if len(sys.argv) > 1 else 14.0)
