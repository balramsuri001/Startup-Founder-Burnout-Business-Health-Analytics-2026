from collections.abc import Callable
from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd
import plotly.graph_objects as go
import seaborn as sns
import streamlit as st

DATA_PATH = Path(__file__).resolve().with_name("cleaned.csv")

PALETTE = [
    "#1B6BF9",  # Blue
    "#06B6D4",  # Cyan / Teal
    "#F59E0B",  # Amber / Orange
    "#8B5CF6",  # Purple
    "#10B981",  # Emerald
    "#EF4444",  # Coral Red
    "#6366F1",  # Indigo
]

BURNOUT_ORDER = ["Low", "Moderate", "Severe"]
RISK_ORDER = ["Low", "Medium", "High"]


@st.cache_data(show_spinner=False)
def load_data() -> pd.DataFrame:
    if not DATA_PATH.is_file():
        st.error(f"Could not find the dashboard data file: {DATA_PATH.name}")
        st.stop()

    data = pd.read_csv(DATA_PATH)
    data.columns = [col.replace("_", " ").strip() for col in data.columns]

    float_columns = data.select_dtypes(include=["float64"]).columns
    data[float_columns] = data[float_columns].astype("float32")
    return data


def apply_timeframe(data: pd.DataFrame, timeframe: str) -> pd.DataFrame:
    """Applies a deterministic timeframe filter on Startup Age Months when available."""
    if "Startup Age Months" not in data.columns or data.empty:
        return data

    window_map = {
        "Last 12 Months": 12,
        "Last 6 Months": 6,
        "Last 3 Months": 3,
    }
    months = window_map.get(timeframe)
    if months is None:
        return data

    subset = data[data["Startup Age Months"] <= months]
    return subset if not subset.empty else data


def render_sidebar_filters(
    data: pd.DataFrame,
    filter_columns: list[tuple[str, str]] | None = None,
) -> pd.DataFrame:
    """Renders a single deduplicated filter block in the sidebar and returns filtered rows."""
    if filter_columns is None:
        filter_columns = [
            ("Industry", "Industry"),
            ("Founder Type", "Founder Type"),
            ("Funding Stage", "Funding Stage"),
            ("Burnout Level", "Burnout Level"),
        ]

    selected_filters: dict[str, list[str]] = {}
    with st.sidebar:
        st.markdown("### :material/filter_list: Filters")
        for col_name, label in filter_columns:
            if col_name in data.columns:
                options = sorted(data[col_name].dropna().astype(str).unique().tolist())
                selected_filters[col_name] = st.multiselect(
                    label,
                    options=options,
                    default=[],
                    placeholder="Choose options",
                    key=f"filter_{col_name.lower().replace(' ', '_')}",
                )
        st.divider()
        st.page_link("app_pages/about.py", label="About", icon=":material/info:")
        with st.popover("Settings", icon=":material/settings:"):
            st.toggle("Compact KPI cards", key="compact_kpi_cards")
            st.caption("Applies to the metric cards on this dashboard.")

    return apply_filters(data, selected_filters)


def apply_filters(
    data: pd.DataFrame,
    filters: dict[str, list],
) -> pd.DataFrame:
    filtered_data = data
    for column, selected_values in filters.items():
        if selected_values and column in filtered_data.columns:
            filtered_data = filtered_data[
                filtered_data[column].astype(str).isin(selected_values)
            ]
    return filtered_data


def sample_rows(data: pd.DataFrame, limit: int) -> pd.DataFrame:
    if len(data) <= limit:
        return data
    return data.sample(n=limit, random_state=42)


def stop_if_empty(data: pd.DataFrame) -> None:
    if data.empty:
        st.info("No records match the selected filters.")
        st.stop()


def ordered_categories(series: pd.Series, preferred_order: list[str]) -> list[str]:
    present = set(series.dropna().astype(str).unique())
    ordered = [item for item in preferred_order if item in present]
    extras = sorted(present - set(ordered))
    return ordered + extras


def show_page_header(title: str, description: str) -> str:
    st.session_state.setdefault("dashboard_notification_read", False)
    st.session_state.setdefault("profile_name", "Business Strategist")
    st.session_state.setdefault("profile_email", "")
    st.session_state.setdefault("profile_role", "Founder")

    col_left, col_select, col_badge = st.columns([4.2, 1.35, 0.75], vertical_alignment="center")
    with col_left:
        st.markdown(f'<p class="dash-header-title">{title}</p>', unsafe_allow_html=True)
        st.markdown(f'<p class="dash-header-subtitle">{description}</p>', unsafe_allow_html=True)
    with col_select:
        timeframe = st.selectbox(
            "Timeframe",
            options=["Last 12 Months", "Last 6 Months", "Last 3 Months"],
            index=0,
            label_visibility="collapsed",
        )
    with col_badge:
        with st.container(horizontal=True, horizontal_alignment="right", gap="small"):
            with st.popover(
                "Notifications",
                icon=":material/notifications:",
                help="View dashboard notifications",
                key="header_notifications",
            ):
                st.markdown("#### Notifications")
                if st.session_state["dashboard_notification_read"]:
                    st.caption("You're all caught up.")
                    if st.button(
                        "Show latest update",
                        icon=":material/mark_email_unread:",
                        key="show_dashboard_notification",
                    ):
                        st.session_state["dashboard_notification_read"] = False
                        st.rerun()
                else:
                    with st.container(border=True):
                        st.markdown("**Dashboard ready**")
                        st.caption("Filters and timeframe update the charts.")
                    if st.button(
                        "Mark as read",
                        icon=":material/done_all:",
                        key="mark_dashboard_notification_read",
                    ):
                        st.session_state["dashboard_notification_read"] = True
                        st.rerun()

            name_parts = st.session_state["profile_name"].split()
            initials = "".join(part[0] for part in name_parts[:2]).upper() or "DU"
            with st.popover(
                initials,
                help="Open your profile",
                key=f"header_profile_{initials}",
            ):
                st.markdown("#### Your profile")
                st.caption("Profile changes are saved for this browser session.")

                role_options = ["Founder", "Operator", "Investor", "Analyst"]
                profile_role = st.session_state["profile_role"]
                role_index = role_options.index(profile_role) if profile_role in role_options else 0
                with st.form("profile_editor"):
                    display_name = st.text_input(
                        "Name",
                        value=st.session_state["profile_name"],
                        key="profile_form_name",
                    )
                    email = st.text_input(
                        "Email (optional)",
                        value=st.session_state["profile_email"],
                        key="profile_form_email",
                    )
                    role = st.selectbox(
                        "Role",
                        options=role_options,
                        index=role_index,
                        key="profile_form_role",
                    )
                    submitted = st.form_submit_button("Save profile", type="primary")

                if submitted:
                    if not display_name.strip():
                        st.error("Enter a name to save your profile.")
                    else:
                        st.session_state["profile_name"] = display_name.strip()
                        st.session_state["profile_email"] = email.strip()
                        st.session_state["profile_role"] = role
                        st.toast("Profile saved.")
                        st.rerun()
    st.divider()
    return timeframe


def show_metric_cards(
    metrics: list[tuple[str, str, str] | tuple[str, str, str, str, str]],
) -> None:
    cols = st.columns(len(metrics), gap="small")
    compact = st.session_state.get("compact_kpi_cards", False)
    for col, item in zip(cols, metrics):
        if len(item) == 5:
            label, value, delta, icon, badge_bg = item
        else:
            label, value, delta = item
            icon, badge_bg = "📊", "#EFF6FF"

        delta_class = "kpi-delta-neutral"
        if delta.startswith("↑") or delta.startswith("+"):
            delta_class = "kpi-delta-pos"
        elif delta.startswith("↓") or delta.startswith("-"):
            delta_class = "kpi-delta-neg"

        with col:
            with st.container(border=True):
                st.markdown(
                    f"""
                    <div class="kpi-card{' kpi-card--compact' if compact else ''}">
                        <div class="kpi-icon-badge" style="background-color: {badge_bg};">
                            {icon}
                        </div>
                        <div>
                            <div class="kpi-label">{label}</div>
                            <div class="kpi-value">{value}</div>
                            <div class="{delta_class}">{delta}</div>
                        </div>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )


def configure_plot_theme() -> None:
    plt.style.use("default")
    sns.set_theme(
        style="whitegrid",
        rc={
            "axes.facecolor": "#FFFFFF",
            "figure.facecolor": "#FFFFFF",
            "grid.color": "#E2E8F0",
            "grid.linestyle": "--",
            "grid.alpha": 0.7,
            "axes.edgecolor": "#CBD5E1",
            "axes.linewidth": 0.8,
            "text.color": "#0F172A",
            "xtick.color": "#475569",
            "ytick.color": "#475569",
        },
    )


def show_plot(figure: plt.Figure, title: str | None = None) -> None:
    figure.tight_layout()
    with st.container(border=True):
        if title:
            st.markdown(f'<p class="chart-card-title">{title}</p>', unsafe_allow_html=True)
        st.pyplot(figure, width="stretch")
    plt.close(figure)


def show_interactive_plot(figure: go.Figure, title: str | None = None) -> None:
    figure.update_layout(
        template="plotly_white",
        paper_bgcolor="rgba(0, 0, 0, 0)",
        plot_bgcolor="rgba(0, 0, 0, 0)",
        font={"family": "Inter, sans-serif", "color": "#334155"},
        margin={"l": 16, "r": 16, "t": 12 if title else 24, "b": 16},
        legend_title_text="",
    )
    with st.container(border=True):
        if title:
            st.markdown(f'<p class="chart-card-title">{title}</p>', unsafe_allow_html=True)
        st.plotly_chart(
            figure,
            width="stretch",
            config={"displaylogo": False},
        )


def show_chart_grid(charts: list[Callable[[], None]]) -> None:
    for row_start in range(0, len(charts), 2):
        columns = st.columns(2, gap="medium")
        for column, render_chart in zip(columns, charts[row_start : row_start + 2]):
            with column:
                render_chart()