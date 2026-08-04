"""Reusable Plotly charts for maturity dashboard data."""

import plotly.graph_objects as go

from services.dashboard_service import DomainDashboardItem

PRIMARY_COLOR = "#0B3C6F"
SECONDARY_COLOR = "#1976D2"
OBJECTIVE_COLOR = "#E67E22"
CHART_BACKGROUND = "#FFFFFF"
CHART_TEXT = "#17324D"
GRID_COLOR = "#D7E5F5"


def create_maturity_radar(domains: tuple[DomainDashboardItem, ...]) -> go.Figure:
    """Create a 0–5 radar chart from domain scores."""
    labels = [domain.name for domain in domains]
    values = [domain.score for domain in domains]
    if labels:
        labels.append(labels[0])
        values.append(values[0])
    figure = go.Figure(
        data=[
            go.Scatterpolar(
                r=values,
                theta=labels,
                fill="toself",
                fillcolor="rgba(25, 118, 210, 0.24)",
                line={"color": SECONDARY_COLOR, "width": 2},
                name="Madurez actual",
            )
        ]
    )
    figure.update_layout(
        template="plotly_white",
        margin={"l": 40, "r": 40, "t": 40, "b": 40},
        paper_bgcolor=CHART_BACKGROUND,
        plot_bgcolor=CHART_BACKGROUND,
        font={"color": CHART_TEXT},
        polar={
            "bgcolor": CHART_BACKGROUND,
            "radialaxis": {
                "visible": True,
                "range": [0, 5],
                "dtick": 1,
                "gridcolor": GRID_COLOR,
                "linecolor": GRID_COLOR,
            },
            "angularaxis": {"gridcolor": GRID_COLOR, "linecolor": GRID_COLOR},
        },
        showlegend=False,
    )
    return figure


def create_domain_bar_chart(
    domains: tuple[DomainDashboardItem, ...],
    objective: float,
) -> go.Figure:
    """Create a domain-score bar chart with the target score as reference."""
    figure = go.Figure()
    figure.add_bar(
        x=[domain.name for domain in domains],
        y=[domain.score for domain in domains],
        marker_color=PRIMARY_COLOR,
        name="Puntaje actual",
    )
    figure.add_hline(
        y=objective,
        line_dash="dash",
        line_color=OBJECTIVE_COLOR,
        annotation_text=f"Objetivo {objective:.1f}",
        annotation_position="top left",
    )
    figure.update_layout(
        template="plotly_white",
        yaxis={"range": [0, 5], "title": "Puntaje de madurez"},
        xaxis={"title": None},
        margin={"l": 30, "r": 30, "t": 40, "b": 110},
        paper_bgcolor=CHART_BACKGROUND,
        plot_bgcolor=CHART_BACKGROUND,
        font={"color": CHART_TEXT},
        yaxis_gridcolor=GRID_COLOR,
        xaxis_gridcolor=GRID_COLOR,
        showlegend=False,
    )
    return figure


def create_level_distribution_chart(distribution: tuple[tuple[str, int], ...]) -> go.Figure:
    """Create a categorical bar chart of completed-assessment maturity levels."""
    figure = go.Figure(
        data=[
            go.Bar(
                x=[level for level, _ in distribution],
                y=[count for _, count in distribution],
                marker_color=SECONDARY_COLOR,
            )
        ]
    )
    figure.update_layout(
        paper_bgcolor=CHART_BACKGROUND,
        plot_bgcolor=CHART_BACKGROUND,
        font={"color": CHART_TEXT},
        yaxis={"title": "Cantidad de evaluados", "rangemode": "tozero", "gridcolor": GRID_COLOR},
        xaxis={"title": None, "gridcolor": GRID_COLOR},
        margin={"l": 40, "r": 30, "t": 30, "b": 70},
        showlegend=False,
    )
    return figure
