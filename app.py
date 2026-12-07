from pathlib import Path

import streamlit as st

from dashboard_utils import configure_plot_theme

st.set_page_config(
    page_title="Startup Health Analytics",
    page_icon="🚀",
    layout="wide",
    initial_sidebar_state="expanded",
)

CSS_PATH = Path(__file__).resolve().with_name("style.css")
if CSS_PATH.is_file():
    st.markdown(f"<style>{CSS_PATH.read_text(encoding='utf-8')}</style>", unsafe_allow_html=True)

configure_plot_theme()

pages = [
    st.Page(
        "app_pages/executive_overview.py",
        title="Executive Startup Overview",
        icon=":material/home:",
        default=True,
    ),
    st.Page(
        "app_pages/founder_wellness.py",
        title="Founder Wellness & Burnout",
        icon=":material/favorite:",
    ),
    st.Page(
        "app_pages/startup_performance.py",
        title="Startup Performance & Growth",
        icon=":material/trending_up:",
    ),
    st.Page(
        "app_pages/startup_risk.py",
        title="Risk & Startup Survival",
        icon=":material/warning:",
    ),
    st.Page(
        "app_pages/about.py",
        title="About",
        icon=":material/info:",
    ),
]
page = st.navigation(pages, position="hidden")

with st.sidebar:
    st.markdown(
        """
        <div class="sidebar-brand">
            <div class="sidebar-brand-icon">🚀</div>
            <div class="sidebar-brand-name">Startup<br>Health Analytics</div>
        </div>
        """,
        unsafe_allow_html=True,
    )
    active_path = page.url_path or ""
    st.markdown(
        f"""
        <style>
        [data-testid="stSidebar"] a[data-testid="stPageLink-NavLink"][href="{active_path}"] {{
            background: #1B6BF9 !important;
            color: #FFFFFF !important;
            font-weight: 600 !important;
            box-shadow: 0 4px 12px rgba(27, 107, 249, 0.35);
        }}
        </style>
        """,
        unsafe_allow_html=True,
    )
    for nav_page in pages[:4]:
        st.page_link(nav_page, label=nav_page.title, icon=nav_page.icon)
    st.divider()

page.run()