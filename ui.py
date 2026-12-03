"""Shared Streamlit navigation, page framing and metric presentation."""

from html import escape

import streamlit as st


PAGES = (
    ("app.py", "/", "Overview"),
    ("pages/2_Patterns.py", "/Patterns", "Explore data"),
    ("pages/1_Diagrams.py", "/Diagrams", "Study methods"),
)


def render_shell(*, active, eyebrow, title, description):
    """Use one navigation and heading hierarchy on every application page."""
    with st.sidebar:
        st.html('''
        <div class="sidebar-brand"><span class="sidebar-monogram" aria-hidden="true">HA</span>
          <div><strong>Hypertension Analytics</strong><small>CMP7005 · Research workspace</small></div>
        </div>
        <p class="sidebar-nav-label">EXPLORE THE STUDY</p>
        ''')
        with st.container(key=f"study-navigation-{active.lower().replace(' ', '-')}"):
            for script, route, label in PAGES:
                try:
                    st.page_link(script, label=label, width="stretch")
                except st.errors.StreamlitAPIException:
                    # AppTest can execute a page without its multipage entrypoint.
                    current = ' aria-current="page"' if label == active else ''
                    st.html(f'<a class="test-page-link" href="{route}"{current}>{label}</a>')
        st.html('<p class="sidebar-footnote">Educational analysis of the supplied dataset. No individual diagnosis or prediction.</p>')

    st.html(f'''
    <header class="app-masthead">
      <div class="app-masthead-brand"><span aria-hidden="true">HA</span><strong>Hypertension Analytics</strong></div>
      <span class="app-masthead-meta">CMP7005 / RESEARCH DASHBOARD</span>
    </header>
    <div class="page-intro">
      <span class="page-eyebrow">{escape(eyebrow)}</span>
      <h1>{escape(title)}</h1>
      <p>{escape(description)}</p>
    </div>
    ''')


def render_kpis(items):
    """Render a consistent four-column metric strip with explanatory labels."""
    with st.container(key="kpi-strip"):
        for index, (column, item) in enumerate(zip(st.columns(len(items)), items)):
            with column:
                with st.container(key=f"kpi-{index}", border=True):
                    st.metric(item["label"], item["value"], help=item.get("help"))
                    st.caption(item["note"])
