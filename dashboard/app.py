
import re
from pathlib import Path

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st


# ==================================================
# 1. PAGE CONFIGURATION
# ==================================================

st.set_page_config(
    page_title="Bring Women Back to Work | Learning Overview",
    page_icon="",
    layout="wide"
)


# ==================================================
# 2. BWBW BRAND COLOURS
# ==================================================

NAVY = "#123B68"
BLUE = "#27A9D2"
TURQUOISE = "#BDEEF0"
PURPLE = "#8064A8"
ORANGE = "#F29A55"

BACKGROUND = "#F5F8FC"
WHITE = "#FFFFFF"
TEXT = "#123B68"
MUTED = "#52677D"
BORDER = "#DCE6F0"

SKILL_COLOURS = {
    "AI and Agentforce": PURPLE,
    "Data and Analytics": BLUE,
    "Platform Administration": "#65C6C9",
    "Development": NAVY,
    "Integration and Architecture": ORANGE,
    "Security": "#A18BC1",
    "Sales, Service and Marketing": "#4D91C8",
    "Other / Unclassified": "#AAB8C8"
}

BADGE_TYPE_COLOURS = {
    "MODULE": BLUE,
    "PROJECT": PURPLE,
    "SUPERBADGE": ORANGE,
    "EVENT": "#65C6C9",
    "UNKNOWN": "#AAB8C8"
}


# ==================================================
# 3. GLOBAL STYLING
# ==================================================

st.markdown("""
<style>
    .stApp {
        background-color: #F5F8FC;
        color: #123B68;
    }

    .block-container {
        padding-top: 2rem;
        padding-bottom: 3rem;
        max-width: 1500px;
    }

    h1, h2, h3 {
        color: #123B68;
        font-weight: 700;
    }

    h1 {
        letter-spacing: -1px;
    }

    h2 {
        padding-top: 1rem;
    }

    [data-testid="stSidebar"] {
        background-color: #123B68;
    }

    [data-testid="stSidebar"] * {
        color: #FFFFFF;
    }

    [data-testid="stSidebar"] [data-baseweb="select"] * {
        color: #123B68;
    }

    [data-testid="stMetric"] {
        background-color: #FFFFFF;
        border: 1px solid #DCE6F0;
        padding: 20px;
        border-radius: 12px;
        min-height: 115px;
    }

    [data-testid="stMetricLabel"] {
        color: #52677D;
    }

    [data-testid="stMetricValue"] {
        color: #123B68;
        font-weight: 700;
    }

    [data-testid="stDataFrame"] {
        border: 1px solid #DCE6F0;
        border-radius: 10px;
    }

    div[data-testid="stDownloadButton"] button {
        background-color: #123B68;
        color: #FFFFFF;
        border: none;
        border-radius: 8px;
    }

    div[data-testid="stDownloadButton"] button:hover {
        background-color: #27A9D2;
        color: #FFFFFF;
    }

    hr {
        border-color: #DCE6F0;
    }

    .brand-subtitle {
        color: #52677D;
        font-size: 1.05rem;
        margin-top: -12px;
    }

    .brand-tagline {
        color: #8064A8;
        font-weight: 600;
        font-size: 0.95rem;
        letter-spacing: 0.3px;
    }

    .section-description {
        color: #52677D;
        font-size: 0.95rem;
    }
</style>
""", unsafe_allow_html=True)


# ==================================================
# 4. FILE PATHS
# ==================================================

PROJECT_ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = PROJECT_ROOT / "data"
PROCESSED_DIR = DATA_DIR / "processed"

PARTICIPANTS_FILE = PROCESSED_DIR / "all_participants.csv"
CERTIFICATIONS_FILE = (
    PROCESSED_DIR / "all_trailblazer_certifications.csv"
)
BADGES_FILE = PROCESSED_DIR / "badges.csv"
SUPERBADGES_FILE = PROCESSED_DIR / "superbadges.csv"
AGENTBLAZER_FILE = PROCESSED_DIR / "agentblazer.csv"


# ==================================================
# 5. HELPER FUNCTIONS
# ==================================================

def load_csv(path, required=True):
    """Load a CSV file, optionally allowing it to be absent."""

    if not path.exists():
        if required:
            st.error(f"Required data file not found: {path}")
            st.stop()

        return pd.DataFrame()

    try:
        return pd.read_csv(
            path,
            dtype={"profile_id": str},
            encoding="utf-8-sig"
        )
    except pd.errors.EmptyDataError:
        return pd.DataFrame()


def ensure_columns(df, columns, default=pd.NA):
    """Add missing columns without changing existing data."""

    df = df.copy()

    for column in columns:
        if column not in df.columns:
            df[column] = default

    return df


def normalize_id(value):
    """Normalize participant IDs for reliable matching."""

    if pd.isna(value):
        return ""

    return str(value).strip()


def clean_text_column(df, column, default="Unknown"):
    """Fill missing text values."""

    if column not in df.columns:
        df[column] = default

    df[column] = (
        df[column]
        .fillna(default)
        .astype(str)
        .replace("", default)
    )

    return df


def prepare_participant_data(df):
    """Prepare the consolidated participant master list."""

    df = ensure_columns(
        df,
        [
            "profile_id",
            "profile_name",
            "profile_url",
            "cohort",
            "country",
            "participant_status",
            "last_attempt_at",
            "last_successful_scrape",
            "certifications_status",
            "rank_status",
            "badges_status",
            "agentblazer_status",
            "stamps_status",
            "overall_status"
        ]
    )

    df["profile_id"] = df["profile_id"].apply(normalize_id)

    df = df[df["profile_id"] != ""].copy()

    for column in [
        "profile_name",
        "cohort",
        "country",
        "participant_status",
        "overall_status"
    ]:
        df = clean_text_column(df, column)

    df = df.drop_duplicates(
        subset=["profile_id"],
        keep="last"
    )

    return df


def prepare_achievement_data(df):
    """Prepare certifications and badges using stable IDs."""

    df = df.copy()

    df = ensure_columns(df, ["profile_id"])

    df["profile_id"] = df["profile_id"].apply(normalize_id)

    # Records without a stable ID cannot be safely matched.
    df = df[df["profile_id"] != ""].copy()

    return df


def classify_badge_skill(row):
    """Classify Salesforce badges into broad skill areas."""

    badge_name = str(row.get("badge_name", "")).lower()
    description = str(row.get("description", "")).lower()

    text = badge_name + " " + description

    if any(word in text for word in [
        "agentforce", "artificial intelligence",
        "generative ai", "einstein", "prompt", "ai "
    ]):
        return "AI and Agentforce"

    if any(word in text for word in [
        "tableau", "analytics", "data cloud",
        "data management", "data modeling",
        "crm analytics", "visualization"
    ]):
        return "Data and Analytics"

    if any(word in text for word in [
        "administrator", "administration", "flow",
        "customization", "user management",
        "reports and dashboards"
    ]):
        return "Platform Administration"

    if any(word in text for word in [
        "apex", "developer", "development",
        "lightning web components", "lwc",
        "visualforce", "javascript", "soql"
    ]):
        return "Development"

    if any(word in text for word in [
        "integration", "architecture", "api",
        "architect", "mulesoft", "connectivity"
    ]):
        return "Integration and Architecture"

    if any(word in text for word in [
        "security", "identity", "access control",
        "sharing", "permissions"
    ]):
        return "Security"

    if any(word in text for word in [
        "sales cloud", "service cloud",
        "marketing cloud", "salesforce sales",
        "salesforce service", "marketing automation",
        "commerce cloud"
    ]):
        return "Sales, Service and Marketing"

    return "Other / Unclassified"


def style_chart(fig, height=380):
    """Apply consistent BWBW styling to Plotly charts."""

    fig.update_layout(
        height=height,
        paper_bgcolor=WHITE,
        plot_bgcolor=WHITE,
        font=dict(color=TEXT, family="Arial"),
        margin=dict(l=20, r=30, t=40, b=20),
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


def participant_count_by_id(df):
    """Count records for each participant using profile_id."""

    if df.empty:
        return pd.Series(dtype="int64")

    return df.groupby("profile_id").size()


def format_timestamp(series):
    """Return the latest valid timestamp as a readable string."""

    dates = pd.to_datetime(series, errors="coerce", utc=True).dropna()

    if dates.empty:
        return "Not available"

    return dates.max().strftime("%d %b %Y, %H:%M UTC")


# ==================================================
# 6. LOAD DATA
# ==================================================

profiles = prepare_participant_data(
    load_csv(PARTICIPANTS_FILE)
)

certifications = prepare_achievement_data(
    load_csv(CERTIFICATIONS_FILE)
)

badges = prepare_achievement_data(
    load_csv(BADGES_FILE)
)

# Optional datasets.
superbadges = prepare_achievement_data(
    load_csv(SUPERBADGES_FILE, required=False)
)

agentblazer = prepare_achievement_data(
    load_csv(AGENTBLAZER_FILE, required=False)
)


# ==================================================
# 7. JOIN PARTICIPANT METADATA USING PROFILE ID
# ==================================================

metadata_columns = [
    "profile_id",
    "profile_name",
    "cohort",
    "country",
    "participant_status",
    "overall_status"
]

profile_metadata = (
    profiles[metadata_columns]
    .drop_duplicates(subset=["profile_id"])
)

certifications = certifications.merge(
    profile_metadata,
    on="profile_id",
    how="left",
    suffixes=("", "_participant")
)

badges = badges.merge(
    profile_metadata,
    on="profile_id",
    how="left",
    suffixes=("", "_participant")
)

superbadges = superbadges.merge(
    profile_metadata,
    on="profile_id",
    how="left",
    suffixes=("", "_participant")
)

agentblazer = agentblazer.merge(
    profile_metadata,
    on="profile_id",
    how="left",
    suffixes=("", "_participant")
)

for df in [
    certifications,
    badges,
    superbadges,
    agentblazer
]:
    for column in [
        "profile_name",
        "cohort",
        "country",
        "participant_status",
        "overall_status"
    ]:
        if column not in df.columns:
            df[column] = "Unknown"

        df[column] = df[column].fillna("Unknown")


# ==================================================
# 8. PREPARE CERTIFICATION DATA
# ==================================================

certifications = ensure_columns(
    certifications,
    ["date", "name", "product"]
)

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
    certifications = clean_text_column(
        certifications,
        column
    )


# ==================================================
# 9. PREPARE BADGE DATA
# ==================================================

badges = ensure_columns(
    badges,
    [
        "badge_name",
        "badge_type",
        "description",
        "first_seen_date"
    ],
    default=""
)

for column in [
    "badge_name",
    "badge_type",
    "description"
]:
    badges[column] = (
        badges[column]
        .fillna("")
        .astype(str)
    )

badges["badge_type"] = (
    badges["badge_type"]
    .str.strip()
    .str.upper()
    .replace("", "UNKNOWN")
)

badges["badge_type"] = badges["badge_type"].replace(
    {"NAN": "UNKNOWN", "NONE": "UNKNOWN"}
)

badges["skill_area"] = badges.apply(
    classify_badge_skill,
    axis=1
)

badges["first_seen_date"] = pd.to_datetime(
    badges["first_seen_date"],
    errors="coerce"
)

badges["first_seen_month"] = (
    badges["first_seen_date"]
    .dt.to_period("M")
    .dt.to_timestamp()
)


# ==================================================
# 10. PREPARE OPTIONAL DATASETS
# ==================================================

if not superbadges.empty:
    superbadges = ensure_columns(
        superbadges,
        ["badge_name"]
    )

if not agentblazer.empty:
    agentblazer = ensure_columns(
        agentblazer,
        ["status_name", "level", "edition", "title"]
    )


# ==================================================
# 11. SIDEBAR AND FILTERS
# ==================================================

st.sidebar.markdown(
    """
    <h2 style="color:white; padding-top:0;">
        Bring Women Back to Work
    </h2>
    <p style="color:#BDEEF0;">
        Explore Programme Data
    </p>
    """,
    unsafe_allow_html=True
)

st.sidebar.markdown("---")
st.sidebar.markdown("### Participant Filters")

cohort_options = sorted(profiles["cohort"].dropna().unique().tolist())
country_options = sorted(profiles["country"].dropna().unique().tolist())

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

st.sidebar.markdown("---")
st.sidebar.markdown("### Certification Filters")

certification_name_options = sorted(
    certifications["name"].dropna().unique().tolist()
)

certification_product_options = sorted(
    certifications["product"].dropna().unique().tolist()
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
    "Participant filters affect certification and badge analysis. "
    "Certification filters affect certification metrics and charts only."
)


# ==================================================
# 12. APPLY FILTERS
# ==================================================

filtered_profiles = profiles[
    profiles["cohort"].isin(selected_cohorts)
    & profiles["country"].isin(selected_countries)
].copy()

selected_profile_ids = set(
    filtered_profiles["profile_id"]
)

filtered_certifications = certifications[
    certifications["profile_id"].isin(selected_profile_ids)
    & certifications["name"].isin(selected_certifications)
    & certifications["product"].isin(selected_products)
].copy()

filtered_badges = badges[
    badges["profile_id"].isin(selected_profile_ids)
].copy()

filtered_superbadges = superbadges[
    superbadges["profile_id"].isin(selected_profile_ids)
].copy()

filtered_agentblazer = agentblazer[
    agentblazer["profile_id"].isin(selected_profile_ids)
].copy()


# ==================================================
# 13. CALCULATE KPIS AND COUNTS
# ==================================================

participant_count = len(filtered_profiles)

certification_counts = participant_count_by_id(
    filtered_certifications
)

badge_counts = participant_count_by_id(
    filtered_badges
)

superbadge_counts = participant_count_by_id(
    filtered_superbadges
)

certified_participant_count = len(certification_counts)
learning_participant_count = len(badge_counts)

total_certifications = len(filtered_certifications)
total_badges = len(filtered_badges)
total_superbadges = len(filtered_superbadges)


# ==================================================
# 14. BRANDED DASHBOARD HEADER
# ==================================================

st.markdown(
    """
    <div style="
        background-color:#123B68;
        padding:28px 32px;
        border-radius:14px;
        margin-bottom:22px;
    ">
        <div style="
            color:#FFFFFF;
            font-size:28px;
            font-weight:700;
            letter-spacing:-0.5px;
        ">
            Bring Women Back to Work
        </div>
        <div style="
            color:#BDEEF0;
            font-size:17px;
            margin-top:7px;
            font-weight:600;
        ">
            Learning, Certifications & Skills Development
        </div>
        <div style="
            color:#FFFFFF;
            opacity:0.85;
            font-size:13px;
            margin-top:12px;
        ">
            Tracking learning progress and Salesforce skills
            development across programme participants.
        </div>
    </div>
    """,
    unsafe_allow_html=True
)

st.markdown(
    '<p class="brand-tagline">RETURN  |  RETAIN  |  RISE</p>',
    unsafe_allow_html=True
)


# ==================================================
# 15. DATA REFRESH AND SCRAPE COVERAGE
# ==================================================

st.header("Data Coverage")

last_refresh = format_timestamp(
    profiles["last_attempt_at"]
)

status_counts = (
    filtered_profiles["overall_status"]
    .str.lower()
    .value_counts()
)

successful_scrapes = int(
    status_counts.get("success", 0)
)

partial_scrapes = int(
    status_counts.get("partial", 0)
)

skipped_scrapes = int(
    status_counts.get("skipped", 0)
)

error_scrapes = int(
    status_counts.get("error", 0)
)

scraped_profiles = (
    successful_scrapes + partial_scrapes
)

coverage_percentage = (
    scraped_profiles / participant_count * 100
    if participant_count else 0
)

coverage1, coverage2, coverage3, coverage4 = st.columns(4)

coverage1.metric(
    "Last Scraper Run",
    last_refresh
)

coverage2.metric(
    "Participants Tracked",
    f"{participant_count:,}"
)

coverage3.metric(
    "Scrape Coverage",
    f"{coverage_percentage:.1f}%"
)

coverage4.metric(
    "Participants with Errors",
    f"{error_scrapes:,}"
)

with st.expander("View Scrape Status Breakdown"):

    status_data = pd.DataFrame({
        "Scrape Status": [
            "Success",
            "Partial",
            "Skipped",
            "Error"
        ],
        "Participants": [
            successful_scrapes,
            partial_scrapes,
            skipped_scrapes,
            error_scrapes
        ]
    })

    st.dataframe(
        status_data,
        hide_index=True,
        use_container_width=True
    )

st.caption(
    "Scrape coverage counts participants with success or partial "
    "status. Skipped participants remain included in the participant "
    "population."
)


# ==================================================
# 16. LEARNING OVERVIEW KPIS
# ==================================================

st.markdown("---")
st.header("Learning Overview")

st.markdown(
    '<p class="section-description">'
    'An overview of participation, certifications and learning activity.'
    '</p>',
    unsafe_allow_html=True
)

kpi1, kpi2, kpi3, kpi4, kpi5 = st.columns(5)

kpi1.metric(
    "Programme Participants",
    f"{participant_count:,}"
)

kpi2.metric(
    "Learning Participants",
    f"{learning_participant_count:,}"
)

kpi3.metric(
    "Certifications Achieved",
    f"{total_certifications:,}"
)

kpi4.metric(
    "Certified Women",
    f"{certified_participant_count:,}"
)

kpi5.metric(
    "Learning Achievements",
    f"{total_badges:,}"
)


# ==================================================
# 17. CERTIFICATION PROGRESS
# ==================================================

st.markdown("---")
st.header("Certification Progress")

st.markdown(
    '<p class="section-description">'
    'Monthly and cumulative certification achievements. '
    'Each certification record is counted individually.'
    '</p>',
    unsafe_allow_html=True
)

if filtered_certifications.empty:

    st.info("No certification records match the selected filters.")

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

            fig_monthly.update_traces(marker_color=BLUE)
            fig_monthly.update_xaxes(tickformat="%b %Y")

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
                    line=dict(width=3, color=NAVY),
                    marker=dict(size=7, color=NAVY),
                    fill="tozeroy",
                    fillcolor="rgba(189, 238, 240, 0.45)"
                )
            )

            fig_cumulative.update_layout(
                xaxis_title="Month",
                yaxis_title="Total Certifications"
            )

            fig_cumulative.update_xaxes(tickformat="%b %Y")

            st.plotly_chart(
                style_chart(fig_cumulative),
                use_container_width=True
            )


# ==================================================
# 18. BADGE ACTIVITY OVER TIME
# ==================================================

st.markdown("---")
st.header("Badge Activity Over Time")

st.markdown(
    '<p class="section-description">'
    'Monthly badges first discovered by the scraper, grouped by badge type. '
    'These dates represent first discovery, not actual earning dates.'
    '</p>',
    unsafe_allow_html=True
)

dated_badges = filtered_badges.dropna(
    subset=["first_seen_date"]
).copy()

if dated_badges.empty:

    st.info(
        "No badge first-discovery dates are available yet. "
        "Historical badges with blank dates are intentionally excluded."
    )

else:

    monthly_badges = (
        dated_badges
        .groupby(["first_seen_month", "badge_type"])
        .size()
        .reset_index(name="badges_discovered")
    )

    all_months = pd.date_range(
        start=dated_badges["first_seen_month"].min(),
        end=dated_badges["first_seen_month"].max(),
        freq="MS"
    )

    all_types = sorted(
        dated_badges["badge_type"].fillna("UNKNOWN").unique()
    )

    full_index = pd.MultiIndex.from_product(
        [all_months, all_types],
        names=["first_seen_month", "badge_type"]
    )

    monthly_badges = (
        monthly_badges
        .set_index(["first_seen_month", "badge_type"])
        .reindex(full_index, fill_value=0)
        .reset_index()
    )

    monthly_totals = (
        monthly_badges
        .groupby("first_seen_month")["badges_discovered"]
        .sum()
    )

    cumulative_data = pd.DataFrame({
        "Month": monthly_totals.index,
        "Cumulative Badges First Discovered": (
            monthly_totals.cumsum().values
        )
    })

    col1, col2 = st.columns(2)

    with col1:

        st.subheader("Badges First Discovered per Month")

        fig_badge_monthly = px.bar(
            monthly_badges,
            x="first_seen_month",
            y="badges_discovered",
            color="badge_type",
            barmode="stack",
            color_discrete_map=BADGE_TYPE_COLOURS,
            labels={
                "first_seen_month": "Month",
                "badges_discovered": "Badges discovered",
                "badge_type": "Badge type"
            }
        )

        fig_badge_monthly.update_xaxes(tickformat="%b %Y")

        st.plotly_chart(
            style_chart(fig_badge_monthly, height=420),
            use_container_width=True
        )

    with col2:

        st.subheader("Cumulative Badges First Discovered")

        fig_badge_cumulative = px.line(
            cumulative_data,
            x="Month",
            y="Cumulative Badges First Discovered",
            markers=True
        )

        fig_badge_cumulative.update_traces(
            line=dict(color=NAVY, width=3)
        )

        fig_badge_cumulative.update_xaxes(tickformat="%b %Y")

        st.plotly_chart(
            style_chart(fig_badge_cumulative, height=420),
            use_container_width=True
        )

    st.caption(
        "First-seen dates record when the scraper first discovered a badge. "
        "They should not be interpreted as the date the participant earned it."
    )


# ==================================================
# 19. SALESFORCE SKILLS LANDSCAPE
# ==================================================

st.markdown("---")
st.header("Salesforce Skills Landscape")

st.markdown(
    '<p class="section-description">'
    'An overview of the Salesforce skill areas represented '
    'by participants’ earned badges.'
    '</p>',
    unsafe_allow_html=True
)

if filtered_badges.empty:

    st.info("No badge records match the selected filters.")

else:

    skill_summary = (
        filtered_badges
        .groupby("skill_area")
        .agg(
            badges_earned=("badge_name", "size"),
            participants=("profile_id", "nunique")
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
            color="skill_area",
            color_discrete_map=SKILL_COLOURS,
            labels={
                "participants": "Participants",
                "skill_area": "Skill Area"
            },
            text="participants"
        )

        fig_skills.update_traces(
            textposition="outside",
            showlegend=False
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


# ==================================================
# 20. LEARNING DEPTH BY SKILL AREA
# ==================================================

st.markdown("---")
st.subheader("Learning Depth by Skill Area")

st.markdown(
    '<p class="section-description">'
    'Distribution of recorded modules, projects and superbadges '
    'across the different skill areas.'
    '</p>',
    unsafe_allow_html=True
)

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
        color_discrete_map=BADGE_TYPE_COLOURS,
        labels={
            "badge_count": "Badges",
            "skill_area": "Skill Area",
            "badge_type": "Badge Type"
        }
    )

    st.plotly_chart(
        style_chart(fig_depth, height=450),
        use_container_width=True
    )
else:
    st.info("No learning depth data is available.")


# ==================================================
# 21. LEARNING ACHIEVEMENT TYPES
# ==================================================

st.subheader("Learning Achievement Types")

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
        color="badge_type",
        color_discrete_map=BADGE_TYPE_COLOURS,
        labels={
            "badge_type": "Achievement Type",
            "badges_earned": "Achievements"
        },
        text="badges_earned"
    )

    fig_badge_types.update_traces(
        textposition="outside",
        showlegend=False
    )

    st.plotly_chart(
        style_chart(fig_badge_types),
        use_container_width=True
    )
else:
    st.info("No badge type data is available.")


# ==================================================
# 22. SUPERBADGE OVERVIEW
# ==================================================

st.markdown("---")
st.header("Superbadge Overview")

st.markdown(
    '<p class="section-description">'
    'Recorded Superbadge achievements across programme participants.'
    '</p>',
    unsafe_allow_html=True
)

if filtered_superbadges.empty:

    st.info(
        "No separate Superbadge records are available. "
        "Check the superbadges.csv export."
    )

else:

    sb1, sb2 = st.columns(2)

    sb1.metric(
        "Superbadges Recorded",
        f"{total_superbadges:,}"
    )

    sb2.metric(
        "Participants with Superbadges",
        f"{len(superbadge_counts):,}"
    )

    if "badge_name" in filtered_superbadges.columns:

        superbadge_summary = (
            filtered_superbadges
            .groupby("badge_name")
            .agg(
                achievements=("profile_id", "size"),
                participants=("profile_id", "nunique")
            )
            .reset_index()
            .sort_values("achievements", ascending=False)
        )

        st.dataframe(
            superbadge_summary.rename(
                columns={
                    "badge_name": "Superbadge",
                    "achievements": "Recorded Achievements",
                    "participants": "Participants"
                }
            ),
            hide_index=True,
            use_container_width=True
        )


# ==================================================
# 23. AGENTBLAZER OVERVIEW
# ==================================================

st.markdown("---")
st.header("Agentblazer Progress")

st.markdown(
    '<p class="section-description">'
    'Recorded Agentblazer status levels and editions.'
    '</p>',
    unsafe_allow_html=True
)

if filtered_agentblazer.empty:

    st.info(
        "No separate Agentblazer records are available. "
        "Check the agentblazer.csv export."
    )

else:

    agent_participant_count = (
        filtered_agentblazer["profile_id"].nunique()
    )

    agent1, agent2 = st.columns(2)

    agent1.metric(
        "Agentblazer Records",
        f"{len(filtered_agentblazer):,}"
    )

    agent2.metric(
        "Participants with Agentblazer Status",
        f"{agent_participant_count:,}"
    )

    display_columns = [
        "profile_name",
        "status_name",
        "level",
        "edition",
        "title"
    ]

    available_columns = [
        column
        for column in display_columns
        if column in filtered_agentblazer.columns
    ]

    agent_summary = filtered_agentblazer[
        available_columns
    ].copy()

    agent_summary = agent_summary.rename(
        columns={
            "profile_name": "Participant",
            "status_name": "Status",
            "level": "Level",
            "edition": "Edition",
            "title": "Title"
        }
    )

    st.dataframe(
        agent_summary,
        hide_index=True,
        use_container_width=True
    )


# ==================================================
# 24. BADGE CLASSIFICATION REVIEW
# ==================================================

with st.expander("Review Badge-to-Skill Classification"):

    st.markdown(
        """
        Badge categories are assigned using badge names and descriptions.
        They are indicative learning areas, not formal assessments
        of professional competence.

        Unclear badges are placed in Other / Unclassified.
        """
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


# ==================================================
# 25. PARTICIPANT DETAILS
# ==================================================

st.markdown("---")
st.header("Participant Details")

st.markdown(
    '<p class="section-description">'
    'Individual participant learning and certification records. '
    'Participants without public achievements remain included.'
    '</p>',
    unsafe_allow_html=True
)

participant_details = filtered_profiles[
    [
        "profile_name",
        "cohort",
        "country",
        "participant_status",
        "overall_status",
        "last_successful_scrape"
    ]
].copy()

# Build counts by stable ID.
id_to_certifications = certification_counts.to_dict()
id_to_badges = badge_counts.to_dict()
id_to_superbadges = superbadge_counts.to_dict()

participant_details["profile_id"] = (
    filtered_profiles["profile_id"].values
)

participant_details["certifications_earned"] = (
    participant_details["profile_id"]
    .map(id_to_certifications)
    .fillna(0)
    .astype(int)
)

participant_details["badges_earned"] = (
    participant_details["profile_id"]
    .map(id_to_badges)
    .fillna(0)
    .astype(int)
)

participant_details["superbadges_earned"] = (
    participant_details["profile_id"]
    .map(id_to_superbadges)
    .fillna(0)
    .astype(int)
)

participant_details = participant_details.rename(
    columns={
        "profile_name": "Participant",
        "cohort": "Cohort",
        "country": "Country",
        "participant_status": "Programme Status",
        "overall_status": "Scrape Status",
        "last_successful_scrape": "Last Successful Scrape",
        "certifications_earned": "Certifications",
        "badges_earned": "Learning Achievements",
        "superbadges_earned": "Superbadges"
    }
)

participant_details = participant_details[
    [
        "Participant",
        "Cohort",
        "Country",
        "Programme Status",
        "Scrape Status",
        "Last Successful Scrape",
        "Certifications",
        "Learning Achievements",
        "Superbadges"
    ]
].sort_values("Participant")

st.dataframe(
    participant_details,
    hide_index=True,
    use_container_width=True
)

csv_data = participant_details.to_csv(
    index=False
).encode("utf-8-sig")

st.download_button(
    label="Download Participant Data (CSV)",
    data=csv_data,
    file_name="bwbw_participant_learning_overview.csv",
    mime="text/csv"
)


# ==================================================
# 26. METHODOLOGY AND DATA NOTES
# ==================================================

st.markdown("---")

with st.expander("Methodology and Data Notes"):

    st.markdown("""
    **Programme participants**
    - Participants are taken from the consolidated all_participants.csv file.
    - The file retains participants independently of the current input list.
    - Participant records are matched using stable profile IDs.
    - Participants remain visible even if they have no public achievements.
    - Cohort and Country filters apply to the participant population.

    **Scrape coverage**
    - Scrape status is taken from the consolidated participant dataset.
    - Success and partial statuses count towards scrape coverage.
    - Skipped and error statuses remain visible in the participant population.
    - A skipped participant may not have a public profile URL.

    **Certifications**
    - Each certification record is counted individually.
    - Certification charts use the certification date.
    - Months with zero certifications are included between the first
      and last recorded certification dates.
    - Certification Name and Certification Product filters apply
      to certification metrics and charts.
    - A participant with multiple certifications contributes multiple
      records to the aggregate certification total.

    **Salesforce badges and skills**
    - Badge analysis uses the selected Cohort and Country filters.
    - Certification filters do not change badge analysis.
    - Badges are grouped into broad Salesforce skill areas using
      badge names and descriptions.
    - Unclear classifications remain in Other / Unclassified.
    - Badge counts indicate recorded learning activity, not
      demonstrated professional proficiency.

    **Badge timeline**
    - Badge trends use first_seen_date.
    - This represents when the scraper first discovered a badge.
    - It is not necessarily the actual date the participant earned it.
    - Historical badges with no first_seen_date are excluded from
      the timeline rather than assigned invented dates.

    **Superbadges and Agentblazer**
    - These summaries use their separate exported datasets.
    - Missing optional files are reported as unavailable.

    **Data limitations**
    - Public badge data does not currently provide reliable
      earning dates for every badge.
    - Skill classifications are indicative and should be reviewed.
    - Learning achievements alone do not demonstrate employment
      outcomes or career progression.
    """)


# ==================================================
# 27. FOOTER
# ==================================================

st.markdown("---")

st.markdown(
    """
    <div style="
        text-align:center;
        color:#52677D;
        font-size:12px;
        padding:12px 0 5px 0;
    ">
        Bring Women Back to Work | Learning & Skills Development
        <br>
        RETURN &nbsp; | &nbsp; RETAIN &nbsp; | &nbsp; RISE
    </div>
    """,
    unsafe_allow_html=True
)
