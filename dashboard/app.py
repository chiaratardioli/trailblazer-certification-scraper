
from pathlib import Path

import pandas as pd
import streamlit as st


# --------------------------------------------------
# PAGE CONFIGURATION
# --------------------------------------------------

st.set_page_config(
    page_title="Trailblazer Group Learning Overview",
    page_icon="",
    layout="wide",
)


# --------------------------------------------------
# CUSTOM DASHBOARD STYLING
# --------------------------------------------------

st.markdown("""
<style>
    /* Main page spacing */
    .block-container {
        padding-top: 2rem;
        padding-bottom: 3rem;
    }

    /* Main title */
    h1 {
        color: #F4F7FA;
        font-weight: 700;
        letter-spacing: -1px;
    }

    /* Section headings */
    h2 {
        color: #2DD4BF;
        font-weight: 600;
        padding-top: 1rem;
    }

    /* KPI cards */
    [data-testid="stMetric"] {
        background-color: #142235;
        border: 1px solid #263B50;
        padding: 20px;
        border-radius: 12px;
    }

    [data-testid="stMetricLabel"] {
        color: #AAB8C8;
    }

    [data-testid="stMetricValue"] {
        color: #2DD4BF;
        font-weight: 700;
    }

    /* Divider */
    hr {
        border-color: #263B50;
    }
</style>
""", unsafe_allow_html=True)


# --------------------------------------------------
# DATA PATHS
# --------------------------------------------------

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = PROJECT_ROOT / "data-2026.12.26" / "processed"


# --------------------------------------------------
# LOAD DATA
# --------------------------------------------------

@st.cache_data
def load_data():
    profile_summary = pd.read_csv(DATA_DIR / "profile_summary.csv")
    badges = pd.read_csv(DATA_DIR / "badges.csv")
    superbadges = pd.read_csv(DATA_DIR / "superbadges.csv")
    agentblazer = pd.read_csv(DATA_DIR / "agentblazer.csv")
    stamps = pd.read_csv(DATA_DIR / "stamps.csv")

    return profile_summary, badges, superbadges, agentblazer, stamps


# --------------------------------------------------
# DASHBOARD HEADER
# --------------------------------------------------

st.title("Trailblazer Group Learning Overview")

st.markdown(
    """
    Explore the learning progress, achievements and skills development
    of your Trailblazer group.
    """
)

# --------------------------------------------------
# LOAD AND CHECK DATA
# --------------------------------------------------

try:
    profile_summary, badges, superbadges, agentblazer, stamps = load_data()

    st.success(
        f"Successfully loaded data for {len(profile_summary)} profiles."
    )

except Exception as error:
    st.error(f"Could not load the dashboard data: {error}")
    st.stop()


# --------------------------------------------------
# PROFILE FILTER
# --------------------------------------------------

st.header("Dashboard Filters")

all_profiles = sorted(profile_summary["profile_name"].dropna().unique())

selected_profiles = st.multiselect(
    "Select profiles",
    options=all_profiles,
    default=all_profiles,
)

filtered_profiles = profile_summary[
    profile_summary["profile_name"].isin(selected_profiles)
]

filtered_badges = badges[
    badges["profile_name"].isin(selected_profiles)
]

filtered_superbadges = superbadges[
    superbadges["profile_name"].isin(selected_profiles)
]

filtered_agentblazer = agentblazer[
    agentblazer["profile_name"].isin(selected_profiles)
]

filtered_stamps = stamps[
    stamps["profile_name"].isin(selected_profiles)
]


# --------------------------------------------------
# GROUP SNAPSHOT
# --------------------------------------------------

st.header("Group Snapshot")

total_profiles = len(filtered_profiles)
total_badges = filtered_profiles["badge_count"].sum()
total_superbadges = filtered_profiles["superbadge_count"].sum()
total_points = filtered_profiles["points"].sum()
total_trails = filtered_profiles["completed_trails"].sum()

col1, col2, col3, col4, col5 = st.columns(5)

col1.metric("Profiles", f"{total_profiles:,}")
col2.metric("Badges earned", f"{total_badges:,}")
col3.metric("Superbadges", f"{total_superbadges:,}")
col4.metric("Total points", f"{total_points:,}")
col5.metric("Completed trails", f"{total_trails:,}")


# --------------------------------------------------
# TRAILBLAZER RANK DISTRIBUTION
# --------------------------------------------------

st.header("Trailblazer Rank Distribution")

rank_counts = (
    filtered_profiles["rank"]
    .value_counts()
    .rename_axis("Rank")
    .reset_index(name="Profiles")
)

rank_order = [
    "Hiker",
    "Explorer",
    "Adventurer",
    "Mountaineer",
    "Expeditioner",
    "Ranger",
    "Double Ranger",
    "Triple Ranger",
]

rank_counts["Rank"] = pd.Categorical(
    rank_counts["Rank"],
    categories=rank_order,
    ordered=True,
)

rank_counts = rank_counts.sort_values("Rank")

st.bar_chart(
    rank_counts,
    x="Rank",
    y="Profiles",
    horizontal=True,
    use_container_width=True,
)


# --------------------------------------------------
# GROUP POINTS LEADERBOARD
# --------------------------------------------------

st.header("Group Points Leaderboard")

points_leaderboard = (
    filtered_profiles[["profile_name", "points"]]
    .sort_values("points", ascending=False)
)

st.bar_chart(
    points_leaderboard,
    x="profile_name",
    y="points",
    horizontal=True,
    use_container_width=True,
)


# --------------------------------------------------
# BADGE DISTRIBUTION BY PROFILE
# --------------------------------------------------

st.header("Badges Earned by Profile")

badge_distribution = (
    filtered_profiles[["profile_name", "badge_count"]]
    .sort_values("badge_count", ascending=False)
)

st.bar_chart(
    badge_distribution,
    x="profile_name",
    y="badge_count",
    horizontal=True,
    use_container_width=True,
)


# --------------------------------------------------
# AGENTBLAZER DEVELOPMENT
# --------------------------------------------------

st.header("Agentblazer Development")

if not filtered_agentblazer.empty:
    agentblazer_levels = (
        filtered_agentblazer.groupby("level")
        .size()
        .reset_index(name="Achievements")
        .sort_values("Achievements", ascending=False)
    )

    st.bar_chart(
        agentblazer_levels,
        x="level",
        y="Achievements",
        horizontal=True,
        use_container_width=True,
    )

    st.caption(
        "Number of Agentblazer records at each level. "
        "A profile may contribute more than one record."
    )
else:
    st.info("No Agentblazer records found in the dataset.")


# --------------------------------------------------
# EVENT PARTICIPATION
# --------------------------------------------------

st.header("Event Participation")

if not filtered_stamps.empty:
    stamp_distribution = (
        filtered_stamps.groupby("profile_name")
        .size()
        .reset_index(name="Event Stamps")
        .sort_values("Event Stamps", ascending=False)
    )

    st.bar_chart(
        stamp_distribution,
        x="profile_name",
        y="Event Stamps",
        horizontal=True,
        use_container_width=True,
    )

    st.caption(
        "Number of event stamps collected by each profile."
    )
else:
    st.info("No event stamps found in the dataset.")


# --------------------------------------------------
# DATA EXPORT
# --------------------------------------------------

st.header("Download Group Report")

csv_data = filtered_profiles.to_csv(index=False).encode("utf-8")

st.download_button(
    label="Download Profile Summary (CSV)",
    data=csv_data,
    file_name="trailblazer_group_summary.csv",
    mime="text/csv",
)

st.caption(
    "The download includes only the profiles currently selected in the dashboard filter."
)