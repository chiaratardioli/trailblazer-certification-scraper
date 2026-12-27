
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

PROFILES_FILE = PROJECT_ROOT / "input" / "profiles.csv"

CERTIFICATIONS_FILE = (
    DATA_DIR / "processed" / "all_trailblazer_certifications.csv"
)

BADGES_FILE = DATA_DIR / "processed" / "badges.csv"


# ==================================================
# 5. HELPER FUNCTIONS
# ==================================================

def clean_profile_url(value):
    """Extract a plain URL from a URL or Markdown link."""

    if pd.isna(value):
        return ""

    value = str(value).strip()

    markdown_match = re.search(
        r"\((https?://[^)]+)\)",
        value
    )

    if markdown_match:
        return markdown_match.group(1).rstrip("/")

    return value.rstrip("/")


def load_csv(path):
    """Load a CSV file and report a missing file."""

    if not path.exists():
        st.error(f"Required data file not found: {path}")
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

    if "profile_name" not in df.columns:
        df["profile_name"] = "Unknown"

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

    # Records without a usable profile URL cannot be matched
    # reliably to the participant metadata.
    df = df[
        df["profile_url_clean"] != ""
    ].copy()

    return df


def classify_badge_skill(row):
    """Classify Salesforce badges into broad skill areas."""

    badge_name = str(
        row.get("badge_name", "")
    ).lower()

    description = str(
        row.get("description", "")
    ).lower()

    text = badge_name + " " + description

    if any(word in text for word in [
        "agentforce",
        "artificial intelligence",
        "generative ai",
        "einstein",
        "prompt",
        "ai "
    ]):
        return "AI and Agentforce"

    if any(word in text for word in [
        "tableau",
        "analytics",
        "data cloud",
        "data management",
        "data modeling",
        "crm analytics",
        "visualization"
    ]):
        return "Data and Analytics"

    if any(word in text for word in [
        "administrator",
        "administration",
        "flow",
        "customization",
        "user management",
        "reports and dashboards"
    ]):
        return "Platform Administration"

    if any(word in text for word in [
        "apex",
        "developer",
        "development",
        "lightning web components",
        "lwc",
        "visualforce",
        "javascript",
        "soql"
    ]):
        return "Development"

    if any(word in text for word in [
        "integration",
        "architecture",
        "api",
        "architect",
        "mulesoft",
        "connectivity"
    ]):
        return "Integration and Architecture"

    if any(word in text for word in [
        "security",
        "identity",
        "access control",
        "sharing",
        "permissions"
    ]):
        return "Security"

    if any(word in text for word in [
        "sales cloud",
        "service cloud",
        "marketing cloud",
        "salesforce sales",
        "salesforce service",
        "marketing automation",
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
        font=dict(
            color=TEXT,
            family="Arial"
        ),
        margin=dict(
            l=20,
            r=30,
            t=40,
            b=20
        ),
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


# ==================================================
# 6. LOAD DATA
# ==================================================

profiles = prepare_profile_data(
    load_csv(PROFILES_FILE)
)

certifications = prepare_achievement_data(
    load_csv(CERTIFICATIONS_FILE)
)

badges = prepare_achievement_data(
    load_csv(BADGES_FILE)
)


# ==================================================
# 7. JOIN PARTICIPANT METADATA
# ==================================================

metadata_columns = [
    "profile_url_clean",
    "cohort",
    "country",
    "status"
]

profile_metadata = (
    profiles[metadata_columns]
    .drop_duplicates(subset=["profile_url_clean"])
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


# ==================================================
# 8. PREPARE CERTIFICATION DATA
# ==================================================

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
        .replace("", "Unknown")
    )


# ==================================================
# 9. PREPARE BADGE DATA
# ==================================================

for column in ["badge_name", "badge_type", "description"]:
    if column not in badges.columns:
        badges[column] = ""

    badges[column] = (
        badges[column]
        .fillna("")
        .astype(str)
    )

badges["badge_type"] = (
    badges["badge_type"]
    .str.upper()
    .replace("", "UNKNOWN")
)

badges["skill_area"] = badges.apply(
    classify_badge_skill,
    axis=1
)


# ==================================================
# 10. SIDEBAR AND FILTERS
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

cohort_options = sorted(
    profiles["cohort"].dropna().unique().tolist()
)

country_options = sorted(
    profiles["country"].dropna().unique().tolist()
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
# 11. APPLY FILTERS
# ==================================================

filtered_profiles = profiles[
    profiles["cohort"].isin(selected_cohorts)
    & profiles["country"].isin(selected_countries)
].copy()

selected_profile_urls = set(
    filtered_profiles["profile_url_clean"]
)

filtered_certifications = certifications[
    certifications["profile_url_clean"].isin(selected_profile_urls)
    & certifications["name"].isin(selected_certifications)
    & certifications["product"].isin(selected_products)
].copy()

filtered_badges = badges[
    badges["profile_url_clean"].isin(selected_profile_urls)
].copy()


# ==================================================
# 12. CALCULATE KPIS
# ==================================================

participant_count = len(filtered_profiles)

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

learning_participant_count = len(badge_counts)

total_certifications = len(filtered_certifications)

total_badges = len(filtered_badges)


# ==================================================
# 13. BRANDED DASHBOARD HEADER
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
# 14. LEARNING OVERVIEW KPIS
# ==================================================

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
# 15. CERTIFICATION PROGRESS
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

    st.info(
        "No certification records match the selected filters."
    )

else:

    dated_certifications = (
        filtered_certifications
        .dropna(subset=["date"])
        .copy()
    )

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

            fig_monthly.update_traces(
                marker_color=BLUE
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
                    line=dict(
                        width=3,
                        color=NAVY
                    ),
                    marker=dict(
                        size=7,
                        color=NAVY
                    ),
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


# ==================================================
# 16. SALESFORCE SKILLS LANDSCAPE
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

    st.info(
        "No badge records match the selected Cohort and Country filters."
    )

else:

    skill_summary = (
        filtered_badges
        .groupby("skill_area")
        .agg(
            badges_earned=("badge_name", "size"),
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
# 17. LEARNING DEPTH BY SKILL AREA
# ==================================================

st.subheader("Learning Depth by Skill Area")

st.markdown(
    '<p class="section-description">'
    'Distribution of earned modules, projects and superbadges '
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
            "badge_count": "Badges Earned",
            "skill_area": "Skill Area",
            "badge_type": "Badge Type"
        }
    )

    st.plotly_chart(
        style_chart(fig_depth, height=450),
        use_container_width=True
    )


# ==================================================
# 18. BADGE TYPE DISTRIBUTION
# ==================================================

st.subheader("Learning Achievement Types")

badge_type_summary = (
    filtered_badges
    .groupby("badge_type")
    .size()
    .reset_index(name="badges_earned")
    .sort_values(
        "badges_earned",
        ascending=False
    )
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


# ==================================================
# 19. BADGE CLASSIFICATION REVIEW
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
            [
                "badge_name",
                "badge_type",
                "skill_area"
            ]
        ]
        .drop_duplicates()
        .sort_values(
            ["skill_area", "badge_name"]
        )
    )

    st.dataframe(
        classification_review,
        hide_index=True,
        use_container_width=True
    )


# ==================================================
# 20. PARTICIPANT DETAILS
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
        "status",
        "profile_url"
    ]
].copy()

participant_details["profile_url_clean"] = (
    participant_details["profile_url"]
    .apply(clean_profile_url)
)

participant_details["certifications_earned"] = (
    participant_details["profile_url_clean"]
    .map(certification_counts)
    .fillna(0)
    .astype(int)
)

participant_details["badges_earned"] = (
    participant_details["profile_url_clean"]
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
        "badges_earned": "Learning Achievements"
    }
)

participant_details = participant_details[
    [
        "Participant",
        "Cohort",
        "Country",
        "Status",
        "Certifications",
        "Learning Achievements"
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
    file_name="bwbw_participant_learning_overview.csv",
    mime="text/csv"
)


# ==================================================
# 21. METHODOLOGY AND DATA NOTES
# ==================================================

st.markdown("---")

with st.expander("Methodology and Data Notes"):

    st.markdown("""
    **Programme participants**
    - Participants are taken from the programme input profile list.
    - Participants remain visible even if they have no public achievements.
    - Cohort and Country filters apply to the participant population.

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

    **Data limitations**
    - Public badge data does not currently provide reliable
      earning dates for every badge.
    - Badge trends over time are therefore not displayed.
    - Skill classifications are indicative and should be reviewed.
    - Learning achievements alone do not demonstrate employment
      outcomes or career progression.
    """)


# ==================================================
# 22. FOOTER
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
