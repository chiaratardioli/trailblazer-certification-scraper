
import hashlib
import re
from pathlib import Path

import pandas as pd


PROFILES_FILE = Path("input/profiles.csv")

EXPORT_COLUMNS = [
    "profile_id",
    "profile_name",
    "profile_url",
    "name",
    "date",
    "year",
    "status",
    "product",
    "expiration_date",
    "info_url",
    "certification_key",
]


def is_valid_value(value):
    """Check that a value is not missing or empty."""

    if pd.isna(value):
        return False

    return str(value).strip().lower() not in ("", "none", "nan", "nat")


def normalize_url(value):
    """Normalize a profile URL, including Markdown-formatted URLs."""

    if not is_valid_value(value):
        return ""

    value = str(value).strip()

    match = re.search(r"\]\((https?://[^)]+)\)", value)

    if match:
        value = match.group(1)

    return value.rstrip("/").lower()


def create_certification_key(profile_id, name, completion_date):
    """Create a stable SHA-256 identifier for a certification."""

    if not all(
        is_valid_value(value)
        for value in (profile_id, name, completion_date)
    ):
        return None

    values = [
        str(profile_id).strip(),
        str(name).strip().lower(),
        str(completion_date).strip(),
    ]

    key = "|".join(values)

    return hashlib.sha256(
        key.encode("utf-8")
    ).hexdigest()


def add_profile_ids(dataframe):
    """Assign profile IDs to records using their profile URLs."""

    dataframe = dataframe.copy()

    if "profile_id" not in dataframe.columns:
        dataframe["profile_id"] = pd.NA

    if not PROFILES_FILE.exists():
        print("Warning: profiles.csv not found. Cannot match historical IDs.")
        return dataframe

    profiles = pd.read_csv(
        PROFILES_FILE,
        dtype=str,
        encoding="utf-8-sig",
    )

    required = {"profile_id", "profile_url"}

    if not required.issubset(profiles.columns):
        print("Warning: profiles.csv is missing required columns.")
        return dataframe

    profiles["normalized_url"] = profiles["profile_url"].apply(
        normalize_url
    )

    profiles = profiles[
        (profiles["normalized_url"] != "")
        & profiles["profile_id"].notna()
    ]

    url_to_id = dict(
        zip(
            profiles["normalized_url"],
            profiles["profile_id"].str.strip(),
        )
    )

    if "profile_url" in dataframe.columns:

        normalized_urls = dataframe["profile_url"].apply(normalize_url)

        existing_ids = dataframe["profile_id"].astype("string").str.strip()

        missing_ids = (
            existing_ids.isna()
            | existing_ids.eq("")
        )

        dataframe.loc[missing_ids, "profile_id"] = (
            normalized_urls[missing_ids].map(url_to_id)
        )

    return dataframe


def export_certifications(
    certifications,
    output_dir="data/processed",
    filename="all_trailblazer_certifications",
):
    """Merge certification records and export consolidated CSV and Excel."""

    output_path = Path(output_dir)
    output_path.mkdir(parents=True, exist_ok=True)

    csv_path = output_path / f"{filename}.csv"
    excel_path = output_path / f"{filename}.xlsx"

    # Load existing historical records.
    if csv_path.exists():
        existing_df = pd.read_csv(
            csv_path,
            encoding="utf-8-sig",
            dtype={"profile_id": str},
        )

        print("Existing certification records:", len(existing_df))

        existing_df = add_profile_ids(existing_df)

    else:
        existing_df = pd.DataFrame()

    # Load newly retrieved records.
    new_df = pd.DataFrame(certifications)

    if not new_df.empty:
        new_df = add_profile_ids(new_df)

    # Combine historical and new records.
    combined_df = pd.concat(
        [existing_df, new_df],
        ignore_index=True,
        sort=False,
    )

    if combined_df.empty:
        print("No certification records available.")
        return str(csv_path), str(excel_path)

    # Ensure all export columns exist.
    for column in EXPORT_COLUMNS:
        if column not in combined_df.columns:
            combined_df[column] = pd.NA

    # Normalize completion dates.
    combined_df["date"] = pd.to_datetime(
        combined_df["date"],
        errors="coerce",
    ).dt.strftime("%Y-%m-%d")

    # Generate stable certification identifiers.
    combined_df["certification_key"] = combined_df.apply(
        lambda row: create_certification_key(
            row["profile_id"],
            row["name"],
            row["date"],
        ),
        axis=1,
    )

    # Calculate year if missing.
    calculated_year = pd.to_datetime(
        combined_df["date"],
        errors="coerce",
    ).dt.year

    combined_df["year"] = combined_df["year"].fillna(
        calculated_year
    )

    # Separate records with reliable keys from records without keys.
    keyed_df = combined_df[
        combined_df["certification_key"].notna()
    ].copy()

    unkeyed_df = combined_df[
        combined_df["certification_key"].isna()
    ].copy()

    # Update existing certifications with the latest information.
    # Blank values in newer records must not erase existing information.

    # Convert blank or whitespace-only strings to missing values.
    for column in keyed_df.columns:
        keyed_df[column] = keyed_df[column].map(
            lambda value: (
                pd.NA
                if isinstance(value, str) and not value.strip()
                else value
            )
        )

    keyed_df = (
        keyed_df
        .groupby(
            "certification_key",
            as_index=False,
            sort=False,
        )
        .last()
    )

    # Preserve unkeyed historical records.
    combined_df = pd.concat(
        [keyed_df, unkeyed_df],
        ignore_index=True,
    )

    # Select and order exported columns.
    combined_df = combined_df[EXPORT_COLUMNS]

    # Sort records for easier review.
    combined_df = combined_df.sort_values(
        by=["profile_name", "date", "name"],
        na_position="last",
    ).reset_index(drop=True)

    # Export CSV.
    combined_df.to_csv(
        csv_path,
        index=False,
        encoding="utf-8-sig",
    )

    # Export Excel.
    with pd.ExcelWriter(
        excel_path,
        engine="openpyxl",
    ) as writer:

        combined_df.to_excel(
            writer,
            sheet_name="All Certifications",
            index=False,
        )

        valid_years = combined_df["year"].dropna().unique()

        for year in sorted(valid_years):
            year_df = combined_df[
                combined_df["year"] == year
            ]

            sheet_name = str(int(year))[:31]

            year_df.to_excel(
                writer,
                sheet_name=sheet_name,
                index=False,
            )

    print("\nCertification export completed!")
    print("Total certification records:", len(combined_df))
    print("Unique certification keys:", keyed_df["certification_key"].nunique())
    print("CSV file:", csv_path)
    print("Excel file:", excel_path)

    return str(csv_path), str(excel_path)
