"""
Each function takes DataFrames and returns a go.Figure;
"""
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots

COMPOUND_COLORS = {
    "SOFT": "#e10600", "MEDIUM": "#f5d000", "HARD": "#e8e8e8",
    "INTERMEDIATE": "#39b54a", "WET": "#1e6fff",
}


def lap_comparison_chart(tel_a, tel_b, delta, name_a, name_b) -> go.Figure:
    fig = make_subplots(
        rows=4, cols=1, shared_xaxes=True, vertical_spacing=0.04,
        row_heights=[0.4, 0.2, 0.2, 0.2],
        subplot_titles=("Speed (km/h)", "Throttle (%)", "Brake", f"Delta ({name_b} vs {name_a}, s)"),
    )
    for tel, name, color in ((tel_a, name_a, "#1f77b4"), (tel_b, name_b, "#ff7f0e")):
        fig.add_trace(go.Scatter(x=tel["Distance"], y=tel["Speed"], name=name,
                                 line=dict(color=color)), row=1, col=1)
        fig.add_trace(go.Scatter(x=tel["Distance"], y=tel["Throttle"], name=name,
                                 line=dict(color=color), showlegend=False), row=2, col=1)
        fig.add_trace(go.Scatter(x=tel["Distance"], y=tel["Brake"].astype(int), name=name,
                                 line=dict(color=color, shape="hv"), showlegend=False), row=3, col=1)
    fig.add_trace(go.Scatter(x=tel_a["Distance"], y=delta, name="Delta",
                             line=dict(color="white"), showlegend=False), row=4, col=1)
    fig.update_xaxes(title_text="Distance (m)", row=4, col=1)
    fig.update_layout(height=800, template="plotly_dark", hovermode="x unified")
    return fig


def tyre_deg_chart(laps_df, drivers) -> go.Figure:
    d = laps_df[laps_df["Driver"].isin(drivers)]
    fig = px.scatter(
        d, x="TyreLife", y="LapTimeSec", color="Compound", symbol="Driver",
        color_discrete_map=COMPOUND_COLORS, trendline="ols",
        labels={"TyreLife": "Tyre age (laps)", "LapTimeSec": "Lap time (s)"},
    )
    fig.update_layout(template="plotly_dark", height=550)
    return fig


def strategy_chart(stints, drivers_order) -> go.Figure:
    fig = go.Figure()
    for comp, color in COMPOUND_COLORS.items():
        s = stints[stints["Compound"] == comp]
        if s.empty:
            continue
        fig.add_trace(go.Bar(
            y=s["Driver"], x=s["Laps"], base=s["StartLap"] - 1, orientation="h",
            name=comp, marker=dict(color=color, line=dict(color="black", width=1)),
            hovertemplate="%{y}: laps %{base}–%{x}<extra>" + comp + "</extra>",
        ))
    fig.update_layout(
        barmode="overlay", template="plotly_dark", height=650,
        xaxis_title="Lap", yaxis=dict(categoryorder="array",
                                      categoryarray=list(reversed(drivers_order))),
    )
    return fig


def driver_bar_chart(summary, column, label) -> go.Figure:
    fig = px.bar(summary.sort_values(column, ascending=False), x="Driver", y=column,
                 labels={column: label})
    fig.update_layout(template="plotly_dark", height=450)
    return fig
