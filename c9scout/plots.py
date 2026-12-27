"""Minimap figures for the app (plotly)."""

from __future__ import annotations

from collections.abc import Sequence

import numpy as np
import plotly.graph_objects as go
from PIL import Image

from c9scout.analysis import Spot
from c9scout.maps import get_map, minimap_path

PALETTE = ["#FF4655", "#00AEEF", "#ECE8E1", "#F2A65A", "#7FD1F5", "#C9A0DC", "#9BE7C4", "#BCB9B4"]


def _uv(map_name: str, xy: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    info = get_map(map_name)
    u = xy[:, 1] * info.x_mult + info.x_add
    v = xy[:, 0] * info.y_mult + info.y_add
    keep = (u >= 0) & (u <= 1) & (v >= 0) & (v <= 1)
    return u[keep], v[keep]


def base_figure(map_name: str, height: int = 620) -> go.Figure:
    img = Image.open(minimap_path(map_name))
    fig = go.Figure()
    fig.add_layout_image(dict(source=img, xref="x", yref="y", x=0, y=0, sizex=1, sizey=1,
                              sizing="stretch", layer="below", opacity=0.55))
    fig.update_xaxes(range=[0, 1], visible=False, constrain="domain")
    fig.update_yaxes(range=[1, 0], visible=False, scaleanchor="x")
    fig.update_layout(
        height=height, margin=dict(l=0, r=0, t=0, b=0), plot_bgcolor="#0F1923", paper_bgcolor="#0F1923",
        legend=dict(font=dict(color="#ECE8E1", size=12, family="Inter, Segoe UI"), bgcolor="rgba(0,0,0,0)", orientation="h",
                    yanchor="top", y=-0.02, xanchor="left", x=0),
    )
    return fig


def spots_figure(map_name: str, spots: Sequence[Spot], show_points: bool = True, height: int = 620) -> go.Figure:
    fig = base_figure(map_name, height)
    for i, s in enumerate(spots):
        color = PALETTE[i % len(PALETTE)]
        if show_points and len(s.points):
            u, v = _uv(map_name, s.points)
            fig.add_trace(go.Scatter(x=u, y=v, mode="markers", marker=dict(size=5, color=color, opacity=0.35),
                                     hoverinfo="skip", showlegend=False))
        cu, cv = _uv(map_name, np.array([[s.x, s.y]]))
        if len(cu):
            lo, hi = s.ci
            fig.add_trace(go.Scatter(
                x=cu, y=cv, mode="markers+text", text=[f"{s.rate:.0%}"], textposition="middle right",
                textfont=dict(color="#ECE8E1", size=13, family="Barlow Condensed, Inter"),
                marker=dict(size=12 + 26 * s.rate, color=color, line=dict(color="#0F1923", width=2), opacity=0.92, symbol="square"),
                name=f"{s.label}, {s.callout} ({s.rate:.0%})",
                hovertemplate=(f"<b>{s.label}</b> at {s.callout}<br>{s.rounds_with}/{s.rounds_total} rounds "
                               f"({lo:.0%}-{hi:.0%})<br>{s.games} maps · {s.players}<extra></extra>"),
            ))
    return fig


def points_figure(map_name: str, xy: np.ndarray, color: str = "#FF4655", name: str = "", height: int = 620) -> go.Figure:
    fig = base_figure(map_name, height)
    if len(xy):
        u, v = _uv(map_name, xy)
        fig.add_trace(go.Scatter(x=u, y=v, mode="markers", name=name, hoverinfo="skip",
                                 marker=dict(size=9, color=color, opacity=0.55, line=dict(color="white", width=0.5))))
    return fig
