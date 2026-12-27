
import re
from pathlib import Path

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st


# --------------------------------------------------
# PAGE CONFIGURATION
# --------------------------------------------------

st.set_page_config(
    page_title="Certifications & Skills Overview",
    page_icon="",
    layout="wide"
)


st.markdown("""
<style>
    .stApp {
        background-color: #F5F8FC;
        color: #123B68;
    }

    .block-container {
        padding-top: 2rem;
        padding-bottom: 3rem;
    }

    h1, h2, h3 {
        color: #123B68;
        font-weight: 700;
    }

    h1 {
        letter-spacing: -1px;
    }

    [data-testid="stSidebar"] {
        background-color: #123B68;
    }

    [data-testid="stSidebar"] * {
        color: #FFFFFF;
    }

    [data-testid="stMetric"] {
        background-color: #FFFFFF;
        border: 1px solid #DCE6F0;
        padding: 20px;
        border-radius: 12px;
    }

    [data-testid="stMetricLabel"] {
        color: #52677D;
    }

    [data-testid="stMetricValue"] {
        color: #123B68;
        font-weight: 700;
    }

    div[data-testid="stDataFrame"] {
        border: 1px solid #DCE6F0;
        border-radius: 10px;
    }

    hr {
        border-color: #DCE6F0;
    }
</style>
""", unsafe_allow_html=True)


# --------------------------------------------------
# FILE PATHS
# --------------------------------------------------

PROJECT_ROOT = Path(__file__).resolve().parents[1]

DATA_DIR = PROJECT_ROOT / "data-2026.12.26"

PROFILES_FILE = DATA_DIR / "input" / "profiles.csv"
CERTIFICATIONS_FILE = (
    DATA_DIR / "processed" / "all_trailblazer_certifications.csv"
)
BADGES_FILE = DATA_DIR / "processed" / "badges.csv"


# --------------------------------------------------
# HELPER FUNCTIONS
# --------------------------------------------------

def clean_profile_url(value):
    """Extract a plain URL from a URL or Markdown link."""

    if pd.isna(value):
        return ""

    value = str(value).strip()

    markdown_match = re.search(r"\((https?://[^)]+)\)", value)

    if markdown_match:
        return markdown_match.group(1).rstrip("/")

    return value.rstrip("/")


def load_csv(path):
    """Load a CSV file and show a useful error if it is missing."""

    if not path.exists():
        st.error(f"File not found: {path}")
        st.stop()

    return pd.read_csv(path)


def prepare_profile_data(df):
    """Prepare participant metadata."""

    df = df.copy()

    if "profile_url" not in df.columns:
        df["profile_url"] = ""

    df["profile_url_clean"] = df["profile_url"].apply(
        clean_profile_url
    )

    for column in ["cohort", "country", "status"]:
        if column not in df.columns:
            df[column] = "Unknown"

        df[column] = (
            df[column]
            .fillna("Unknown")
            .astype(str)
            .replace("", "Unknown")
        )

    return df


def prepare_achievement_data(df):
    """Prepare certification and badge records."""

    df = df.copy()

    if "profile_url" not in df.columns:
        df["profile_url"] = ""

    df["profile_url_clean"] = df["profile_url"].apply(
        clean_profile_url
    )

    # Exclude records without a usable profile URL.
    df = df[df["profile_url_clean"] != ""].copy()

    return df


def classify_badge_skill(row):
    """Classify Salesforce badges into broad skill areas."""

    badge_name = str(row.get("badge_name", "")).lower()
    description = str(row.get("description", "")).lower()

    text = badge_name + " " + description

    if any(word in text for word in [
        "agentforce", "artificial intelligence", "generative ai",
        "einstein", "prompt", "ai "
    ]):
        return "AI and Agentforce"

    if any(word in text for word in [
        "tableau", "analytics", "data cloud", "data management",
        "data modeling", "crm analytics", "visualization"
    ]):
        return "Data and Analytics"

    if any(word in text for word in [
        "administrator", "administration", "flow",
        "customization", "user management", "reports and dashboards"
    ]):
        return "Platform Administration"

    if any(word in text for word in [
        "apex", "developer", "development", "lightning web components",
        "lwc", "visualforce", "javascript", "soql"
    ]):
        return "Development"

    if any(word in text for word in [
        "integration", "architecture", "api", "architect",
        " MuleSoft".strip().lower(), "connectivity"
    ]):
        return "Integration and Architecture"

    if any(word in text for word in [
        "security", "identity", "access control",
        "sharing", "permissions"
    ]):
        return "Security"

    if any(word in text for word in [
        "sales cloud", "service cloud", "marketing cloud",
        "salesforce sales", "salesforce service",
        "marketing automation", "commerce cloud"
    ]):
        return "Sales, Service and Marketing"

    return "Other / Unclassified"


def style_chart(fig, height=380):
    """Apply BWBW brand styling to Plotly charts."""

    fig.update_layout(
        height=height,
        paper_bgcolor="#FFFFFF",
        plot_bgcolor="#FFFFFF",
        font=dict(
            color="#123B68",
            family="Arial"
        ),
        margin=dict(l=20, r=20, t=40, b=20),
        legend_title_text=""
    )

    fig.update_xaxes(
        showgrid=True,
        gridcolor="#E7EDF4",
        zeroline=False
    )

    fig.update_yaxes(
        showgrid=False,
        zeroline=False
    )

    return fig


# --------------------------------------------------
# LOAD DATA
# --------------------------------------------------

profiles = prepare_profile_data(load_csv(PROFILES_FILE))

certifications = prepare_achievement_data(
    load_csv(CERTIFICATIONS_FILE)
)

badges = prepare_achievement_data(
    load_csv(BADGES_FILE)
)


# --------------------------------------------------
# JOIN PARTICIPANT METADATA
# --------------------------------------------------

metadata_columns = [
    "profile_url_clean",
    "cohort",
    "country",
    "status"
]

profile_metadata = profiles[metadata_columns].drop_duplicates(
    subset=["profile_url_clean"]
)

certifications = certifications.merge(
    profile_metadata,
    on="profile_url_clean",
    how="left"
)

badges = badges.merge(
    profile_metadata,
    on="profile_url_clean",
    how="left"
)

for df in [certifications, badges]:
    for column in ["cohort", "country", "status"]:
        if column not in df.columns:
            df[column] = "Unknown"

        df[column] = df[column].fillna("Unknown")


# --------------------------------------------------
# PREPARE CERTIFICATION DATA
# --------------------------------------------------

if "date" not in certifications.columns:
    certifications["date"] = pd.NaT

certifications["date"] = pd.to_datetime(
    certifications["date"],
    errors="coerce"
)

certifications["month"] = (
    certifications["date"]
    .dt.to_period("M")
    .dt.to_timestamp()
)

for column in ["name", "product"]:
    if column not in certifications.columns:
        certifications[column] = "Unknown"

    certifications[column] = (
        certifications[column]
        .fillna("Unknown")
        .astype(str)
    )


# --------------------------------------------------
# PREPARE BADGE DATA
# --------------------------------------------------

for column in ["badge_name", "badge_type", "description"]:
    if column not in badges.columns:
        badges[column] = ""

    badges[column] = badges[column].fillna("").astype(str)

badges["skill_area"] = badges.apply(
    classify_badge_skill,
    axis=1
)

badges["badge_type"] = (
    badges["badge_type"]
    .str.upper()
    .replace("", "UNKNOWN")
)


# --------------------------------------------------
# SIDEBAR FILTERS
# --------------------------------------------------

st.sidebar.title("Dashboard Filters")

cohort_options = sorted(
    profiles["cohort"].dropna().unique().tolist()
)

country_options = sorted(
    profiles["country"].dropna().unique().tolist()
)

certification_name_options = sorted(
    certifications["name"].dropna().unique().tolist()
)

certification_product_options = sorted(
    certifications["product"].dropna().unique().tolist()
)

selected_cohorts = st.sidebar.multiselect(
    "Cohort",
    options=cohort_options,
    default=cohort_options
)

selected_countries = st.sidebar.multiselect(
    "Country",
    options=country_options,
    default=country_options
)

selected_certifications = st.sidebar.multiselect(
    "Certification Name",
    options=certification_name_options,
    default=certification_name_options
)

selected_products = st.sidebar.multiselect(
    "Certification Product",
    options=certification_product_options,
    default=certification_product_options
)

st.sidebar.markdown("---")
st.sidebar.caption(
    "All filters work together. Clear a selection to broaden the view."
)


# --------------------------------------------------
# FILTER PARTICIPANTS
# --------------------------------------------------

filtered_profiles = profiles[
    profiles["cohort"].isin(selected_cohorts)
    & profiles["country"].isin(selected_countries)
].copy()

selected_profile_urls = set(
    filtered_profiles["profile_url_clean"]
)

# Apply participant filters and certification-specific filters.
filtered_certifications = certifications[
    certifications["profile_url_clean"].isin(selected_profile_urls)
    & certifications["name"].isin(selected_certifications)
    & certifications["product"].isin(selected_products)
].copy()

# Badge analysis uses the participant filters.
# Certification name/product filters do not change badge results.
filtered_badges = badges[
    badges["profile_url_clean"].isin(selected_profile_urls)
].copy()


# --------------------------------------------------
# PARTICIPANT COUNTS
# --------------------------------------------------

certification_counts = (
    filtered_certifications
    .groupby("profile_url_clean")
    .size()
)

badge_counts = (
    filtered_badges
    .groupby("profile_url_clean")
    .size()
)

certified_participant_count = len(certification_counts)
active_badge_participant_count = len(badge_counts)

total_certifications = len(filtered_certifications)
total_badges = len(filtered_badges)

participant_count = len(filtered_profiles)


# --------------------------------------------------
# DASHBOARD TITLE
# --------------------------------------------------

st.title("Certifications & Skills Overview")

st.markdown(
    "An overview of Salesforce certification achievements "
    "and learning activity across participants."
)

st.markdown("---")


# --------------------------------------------------
# KPI CARDS
# --------------------------------------------------

st.header("Learning Overview")

kpi1, kpi2, kpi3, kpi4, kpi5 = st.columns(5)

kpi1.metric(
    "Participants",
    f"{participant_count:,}"
)

kpi2.metric(
    "Active Participants",
    f"{active_badge_participant_count:,}"
)

kpi3.metric(
    "Certifications Earned",
    f"{total_certifications:,}"
)

kpi4.metric(
    "Certified Participants",
    f"{certified_participant_count:,}"
)

kpi5.metric(
    "Badges Earned",
    f"{total_badges:,}"
)


# --------------------------------------------------
# CERTIFICATION PROGRESS
# --------------------------------------------------

st.markdown("---")
st.header("Certification Progress")

if filtered_certifications.empty:
    st.info(
        "No certification records match the selected filters."
    )

else:
    dated_certifications = filtered_certifications.dropna(
        subset=["date"]
    ).copy()

    if dated_certifications.empty:
        st.info(
            "No valid certification dates are available "
            "for the selected filters."
        )

    else:
        monthly_counts = (
            dated_certifications
            .groupby("month")
            .size()
            .rename("certifications")
        )

        # Include every month between the first and last
        # certification date, including months with zero records.
        all_months = pd.date_range(
            start=monthly_counts.index.min(),
            end=monthly_counts.index.max(),
            freq="MS"
        )

        monthly_counts = monthly_counts.reindex(
            all_months,
            fill_value=0
        )

        monthly_data = pd.DataFrame({
            "Month": monthly_counts.index,
            "Certifications": monthly_counts.values
        })

        monthly_data["Cumulative Certifications"] = (
            monthly_data["Certifications"].cumsum()
        )

        col1, col2 = st.columns(2)

        with col1:
            st.subheader("Certifications Earned per Month")

            fig_monthly = px.bar(
                monthly_data,
                x="Month",
                y="Certifications",
                labels={
                    "Month": "Month",
                    "Certifications": "Certifications"
                }
            )

            fig_monthly.update_traces(
                marker_color="#27A9D2"
            )

            fig_monthly.update_xaxes(
                tickformat="%b %Y"
            )

            st.plotly_chart(
                style_chart(fig_monthly),
                use_container_width=True
            )

        with col2:
            st.subheader("Cumulative Certifications")

            fig_cumulative = go.Figure()

            fig_cumulative.add_trace(
                go.Scatter(
                    x=monthly_data["Month"],
                    y=monthly_data["Cumulative Certifications"],
                    mode="lines+markers",
                    name="Cumulative certifications",
                    line=dict(width=3, color="#123B68"),
                    marker=dict(size=7, color="#123B68"),
                    fill="tozeroy",
                    fillcolor="rgba(189, 238, 240, 0.45)"
                )
            )

            fig_cumulative.update_layout(
                xaxis_title="Month",
                yaxis_title="Total Certifications"
            )

            fig_cumulative.update_xaxes(
                tickformat="%b %Y"
            )

            st.plotly_chart(
                style_chart(fig_cumulative),
                use_container_width=True
            )


# --------------------------------------------------
# BADGE AND SKILLS ANALYSIS
# --------------------------------------------------

st.markdown("---")
st.header("Salesforce Skills Landscape")

st.markdown(
    "Badge activity is grouped into broad Salesforce skill areas. "
    "Participant reach shows how many people have earned at least "
    "one badge in each area."
)

if filtered_badges.empty:
    st.info(
        "No badge records match the selected Cohort and Country filters."
    )

else:
    skill_summary = (
        filtered_badges
        .groupby("skill_area")
        .agg(
            badges_earned=("badge_name", "count"),
            participants=("profile_url_clean", "nunique")
        )
        .reset_index()
    )

    skill_summary["participant_reach"] = (
        skill_summary["participants"]
        / max(participant_count, 1)
        * 100
    )

    skill_summary = skill_summary.sort_values(
        "participants",
        ascending=True
    )

    col1, col2 = st.columns(2)

    with col1:
        st.subheader("Participants by Skill Area")

        fig_skills = px.bar(
            skill_summary,
            x="participants",
            y="skill_area",
            orientation="h",
            labels={
                "participants": "Participants",
                "skill_area": "Skill Area"
            },
            text="participants"
        )

        fig_skills.update_traces(
            marker_color="#8064A8",
            textposition="outside"
        )

        st.plotly_chart(
            style_chart(fig_skills, height=420),
            use_container_width=True
        )

    with col2:
        st.subheader("Skill Adoption")

        adoption_data = skill_summary.sort_values(
            "participant_reach",
            ascending=False
        ).copy()

        adoption_data["Participant Reach"] = (
            adoption_data["participant_reach"].map(
                lambda value: f"{value:.1f}%"
            )
        )

        adoption_data = adoption_data.rename(
            columns={
                "skill_area": "Skill Area",
                "participants": "Participants",
                "badges_earned": "Badges Earned"
            }
        )

        st.dataframe(
            adoption_data[
                [
                    "Skill Area",
                    "Participants",
                    "Participant Reach",
                    "Badges Earned"
                ]
            ],
            hide_index=True,
            use_container_width=True
        )


# --------------------------------------------------
# LEARNING DEPTH BY SKILL AREA
# --------------------------------------------------

st.subheader("Learning Depth by Skill Area")

depth_data = (
    filtered_badges
    .groupby(["skill_area", "badge_type"])
    .size()
    .reset_index(name="badge_count")
)

if not depth_data.empty:
    fig_depth = px.bar(
        depth_data,
        x="badge_count",
        y="skill_area",
        color="badge_type",
        orientation="h",
        barmode="stack",
        labels={
            "badge_count": "Badges Earned",
            "skill_area": "Skill Area",
            "badge_type": "Badge Type"
        },
        color_discrete_sequence=[
            "#27A9D2",
            "#8064A8",
            "#F29A55",
            "#BDEEF0"
        ]
    )

    st.plotly_chart(
        style_chart(fig_depth, height=450),
        use_container_width=True
    )


# --------------------------------------------------
# BADGE TYPE DISTRIBUTION
# --------------------------------------------------

st.subheader("Badge Type Distribution")

badge_type_summary = (
    filtered_badges
    .groupby("badge_type")
    .size()
    .reset_index(name="badges_earned")
    .sort_values("badges_earned", ascending=False)
)

if not badge_type_summary.empty:
    fig_badge_types = px.bar(
        badge_type_summary,
        x="badge_type",
        y="badges_earned",
        labels={
            "badge_type": "Badge Type",
            "badges_earned": "Badges Earned"
        },
        text="badges_earned"
    )

    fig_badge_types.update_traces(
        marker_color="#F29A55",
        textposition="outside"
    )

    st.plotly_chart(
        style_chart(fig_badge_types),
        use_container_width=True
    )


# --------------------------------------------------
# BADGE CLASSIFICATION REVIEW
# --------------------------------------------------

with st.expander("Review Badge-to-Skill Classification"):
    st.markdown(
        "This table shows how individual badge names have been "
        "classified. Categories are based on badge names and "
        "descriptions and should be reviewed before using them "
        "as formal skills reporting."
    )

    classification_review = (
        filtered_badges[
            ["badge_name", "badge_type", "skill_area"]
        ]
        .drop_duplicates()
        .sort_values(["skill_area", "badge_name"])
    )

    st.dataframe(
        classification_review,
        hide_index=True,
        use_container_width=True
    )


# --------------------------------------------------
# PARTICIPANT DETAILS
# --------------------------------------------------

st.markdown("---")
st.header("Participant Details")

participant_details = filtered_profiles[
    [
        "profile_name",
        "cohort",
        "country",
        "status",
        "profile_url"
    ]
].copy()

participant_details["certifications_earned"] = (
    participant_details["profile_url"]
    .apply(clean_profile_url)
    .map(certification_counts)
    .fillna(0)
    .astype(int)
)

participant_details["badges_earned"] = (
    participant_details["profile_url"]
    .apply(clean_profile_url)
    .map(badge_counts)
    .fillna(0)
    .astype(int)
)

participant_details = participant_details.rename(
    columns={
        "profile_name": "Participant",
        "cohort": "Cohort",
        "country": "Country",
        "status": "Status",
        "certifications_earned": "Certifications",
        "badges_earned": "Badges"
    }
)

participant_details = participant_details[
    [
        "Participant",
        "Cohort",
        "Country",
        "Status",
        "Certifications",
        "Badges"
    ]
].sort_values("Participant")

st.dataframe(
    participant_details,
    hide_index=True,
    use_container_width=True
)

csv_data = participant_details.to_csv(
    index=False
).encode("utf-8")

st.download_button(
    label="Download Participant Data (CSV)",
    data=csv_data,
    file_name="participant_learning_overview.csv",
    mime="text/csv"
)


# --------------------------------------------------
# METHODOLOGY
# --------------------------------------------------

st.markdown("---")

with st.expander("Methodology and Data Notes"):
    st.markdown("""
    **Participants**
    - Participants are taken from the input profile list.
    - Participants remain visible even if they have no public achievements.

    **Certifications**
    - Each certification record is counted individually.
    - Certification charts use the certification date.
    - Months with zero certifications are included between the first
      and last recorded certification dates.
    - Certification Name and Certification Product filters apply
      to certification metrics and charts.

    **Badges and skills**
    - Badge analysis uses the selected Cohort and Country filters.
    - Certification filters do not change badge analysis.
    - Badges are grouped into broad skill areas using their names
      and descriptions.
    - Unclear classifications remain in Other / Unclassified.
    - Badge counts indicate recorded learning activity, not
      demonstrated professional proficiency.

    **Data limitations**
    - Public badge data does not currently provide reliable
      earning dates for every badge.
    - Badge trends over time are therefore not displayed.
    - Skill classifications are indicative and should be reviewed.
    """)

st.caption(
    "Salesforce Trailblazer public profile data | "
    "Learning activity and certification overview"
)
