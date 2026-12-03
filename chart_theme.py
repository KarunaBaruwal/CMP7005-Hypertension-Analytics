"""Shared, restrained Altair styling for the research dashboard."""

import altair as alt
import streamlit as st

INK = "#17283f"
MUTED = "#495a72"
BLUE = "#2457c5"
TEAL = "#08766b"
GRID = "#e6edf4"
SMALL = "#66778a"


def show_chart(chart, height):
    """Keep labels, units, gridlines and tooltips consistent across pages."""
    styled = (
        chart.properties(height=height)
        .configure(background="transparent", font="sans-serif")
        .configure_view(stroke=None)
        .configure_axis(
            domain=False, ticks=False, gridColor=GRID,
            labelColor=MUTED, labelFontSize=12, labelPadding=7,
            titleColor=INK, titleFontSize=12, titlePadding=10,
            titleFontWeight="normal",
        )
        .configure_legend(labelColor=MUTED, titleColor=INK, labelFontSize=11)
    )
    st.altair_chart(styled, width="stretch", theme=None)
