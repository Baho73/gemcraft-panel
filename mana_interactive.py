"""Интерактивный HTML-дашборд маны за ВСЁ время (с начала логов).

4 графика на общей оси: мана (лин.), мана (лог), мана/мин, % маны/мин.
Тянуть мышью — панорама, колесо — зум, наведение — значения; снизу ползунок.
Данные: digit_frames/log.tsv (даты восстановлены от mtime файла).
Запуск: python mana_interactive.py -> mana_dashboard.html
"""
import numpy as np
import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots

import mana_plot as mp
import mana_rate_plot as mr


def clean_df(days=100000.0):
    data = mp.load(days)
    df = pd.DataFrame(data, columns=["t", "v"])
    df["lg"] = np.log10(df["v"])
    med = df["lg"].rolling(501, center=True, min_periods=1).median()
    df = df[(df["lg"] - med).abs() <= 3.0].reset_index(drop=True)
    return df


def rate_df(df, min_dt=2.0, max_dt=30.0):
    t = df["t"].values
    v = df["v"].values
    dt = np.diff(t).astype("timedelta64[ms]").astype(np.int64) / 60000.0
    ok = (dt >= min_dt) & (dt <= max_dt) & (np.diff(v) > 0)
    rate = np.zeros(len(v) - 1)
    rate[ok] = np.diff(v)[ok] / dt[ok]
    rel = np.zeros(len(v) - 1)
    rel[ok] = rate[ok] / v[:-1][ok] * 100.0
    out = pd.DataFrame({"t": t[1:][ok], "rate": rate[ok], "rel": rel[ok]})
    # выбросы скорости
    out["lg"] = np.log10(out["rate"])
    med = out["lg"].rolling(25, center=True, min_periods=1).median()
    out = out[(out["lg"] - med).abs() <= 1.5].reset_index(drop=True)
    return out


def main():
    df = clean_df()
    rs = rate_df(df)
    print(f"точек маны: {len(df)}, замеров скорости: {len(rs)}")
    print(f"период: {df['t'].iloc[0]} -> {df['t'].iloc[-1]}")

    fig = make_subplots(
        rows=4, cols=1, shared_xaxes=True, vertical_spacing=0.045,
        subplot_titles=("Мана (линейно)", "Мана (лог. шкала)",
                        "Мана в минуту", "% маны в минуту"),
    )
    hover_t = ""

    fig.add_trace(go.Scattergl(
        x=df["t"], y=df["v"], mode="lines", name="мана",
        line=dict(color="#1f77b4", width=1),
        hovertemplate="мана: %{y:.3e}<extra></extra>",
    ), row=1, col=1)
    fig.add_trace(go.Scattergl(
        x=df["t"], y=df["v"], mode="lines", name="мана (лог)",
        line=dict(color="#ff7f0e", width=1),
        hovertemplate="мана: %{y:.3e}<extra></extra>",
    ), row=2, col=1)

    fig.add_trace(go.Scattergl(
        x=rs["t"], y=rs["rate"], mode="markers", name="замеры 2–30 мин",
        marker=dict(color="#1f77b4", size=4, opacity=0.35),
        hovertemplate="скорость: %{y:.3e}/мин<extra></extra>",
    ), row=3, col=1)
    med_r = rs["rate"].rolling(25, center=True, min_periods=1).median()
    fig.add_trace(go.Scattergl(
        x=rs["t"], y=med_r, mode="lines", name="медиана",
        line=dict(color="#d62728", width=1.5),
        hovertemplate="медиана: %{y:.3e}/мин<extra></extra>",
    ), row=3, col=1)

    fig.add_trace(go.Scattergl(
        x=rs["t"], y=rs["rel"], mode="markers", name="замеры",
        marker=dict(color="#2ca02c", size=4, opacity=0.35),
        hovertemplate="% маны: %{y:.3g}%/мин<extra></extra>",
    ), row=4, col=1)
    med_rel = rs["rel"].rolling(25, center=True, min_periods=1).median()
    fig.add_trace(go.Scattergl(
        x=rs["t"], y=med_rel, mode="lines", name="медиана %",
        line=dict(color="#9467bd", width=1.5),
        hovertemplate="медиана: %{y:.3g}%/мин<extra></extra>",
    ), row=4, col=1)

    fig.update_yaxes(type="log", row=2, col=1)
    fig.update_yaxes(type="log", title_text="мана в минуту", row=3, col=1)
    fig.update_yaxes(type="log", title_text="% маны в минуту", row=4, col=1)
    fig.update_yaxes(title_text="мана", row=1, col=1)
    fig.update_yaxes(title_text="мана", row=2, col=1)
    fig.update_xaxes(title_text="время (МСК)", row=4, col=1)
    fig.update_xaxes(rangeslider_visible=True, row=4, col=1)
    fig.update_xaxes(hoverformat="%d.%m.%Y %H:%M")

    fig.update_layout(
        title=f"Мана и скорость её роста — всё время ({df['t'].iloc[0]:%d.%m.%Y} — {df['t'].iloc[-1]:%d.%m.%Y})",
        height=1500,
        hovermode="x unified",
        dragmode="pan",
        template="plotly_white",
        legend=dict(orientation="h", yanchor="bottom", y=1.02),
        margin=dict(l=60, r=20, t=90, b=50),
    )

    out = mp.HERE / "mana_dashboard.html"
    fig.write_html(out, include_plotlyjs=True, full_html=True, config=dict(
        scrollZoom=True, displaylogo=False,
        modeBarButtonsToRemove=["lasso2d", "select2d"],
    ))
    print("сохранено:", out, f"({out.stat().st_size/1e6:.1f} MB)")


if __name__ == "__main__":
    main()
