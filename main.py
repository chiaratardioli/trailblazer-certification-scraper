
import logging
from datetime import datetime

import pandas as pd

from config.settings import (
    RAW_DATA_DIR,
    PROCESSED_DATA_DIR,
    create_directories,
)

from src.logger_config import setup_logger
from src.status_exporter import export_scrape_status
from src.validator import validate_exports

from src.scraper import scrape_profile
from src.extractor import extract_certifications
from src.processor import (
    clean_certifications,
    group_by_year,
    print_report,
)
from src.exporter import export_certifications

from src.achievement_scraper import (
    fetch_profile_rank,
    fetch_profile_badges,
    fetch_agentblazer_status,
    fetch_profile_stamps,
)

from src.achievement_extractor import (
    extract_profile_summary,
    extract_badges,
    extract_superbadges,
    extract_agentblazer,
    extract_stamps,
)

from src.achievement_exporter import export_achievements

from src.all_participants_exporter import export_all_participants

logger = setup_logger()

PROFILES_FILE = "input/profiles.csv"


def load_profiles():
    """Load and validate Trailblazer profiles from the input CSV."""

    try:
        profiles_df = pd.read_csv(
            PROFILES_FILE,
            dtype={"profile_id": str},
        )

        required_columns = {
            "profile_id",
            "profile_name",
            "profile_url",
        }

        if not required_columns.issubset(profiles_df.columns):
            raise ValueError(
                "The CSV must contain profile_id, profile_name, "
                "and profile_url columns."
            )

        # Profile ID and name are mandatory.
        # Profile URL is allowed to be blank.
        profiles_df = profiles_df.dropna(
            subset=["profile_id", "profile_name"]
        )

        for column in ["profile_id", "profile_name"]:
            profiles_df[column] = (
                profiles_df[column].astype(str).str.strip()
            )

        profiles_df["profile_url"] = (
            profiles_df["profile_url"]
            .fillna("")
            .astype(str)
            .str.strip()
        )

        profiles_df = profiles_df[
            (profiles_df["profile_id"] != "")
            & (profiles_df["profile_name"] != "")
        ]

        return profiles_df.to_dict("records")

    except FileNotFoundError:
        raise FileNotFoundError(
            "Profiles CSV not found: {}".format(PROFILES_FILE)
        )


def main():
    """Run the certification and achievement scraping workflow."""

    try:
        create_directories()

        logger.info("Starting Trailblazer scraper")

        profiles = load_profiles()

        if not profiles:
            logger.warning("No profiles found in the input CSV.")
            return

        logger.info("Found %d profiles to process", len(profiles))

        all_certifications = []
        all_profile_summaries = []
        all_badges = []
        all_superbadges = []
        all_agentblazer = []
        all_stamps = []

        all_scrape_statuses = []

        successful_profiles = 0
        failed_profiles = 0
        skipped_profiles = 0

        for profile in profiles:

            profile_id = str(profile["profile_id"]).strip()
            profile_name = str(profile["profile_name"]).strip()
            profile_url = str(profile["profile_url"]).strip()

            logger.info("Processing profile: %s", profile_name)

            attempt_time = datetime.now().astimezone().isoformat(
                timespec="seconds"
            )

            profile_status = {
                "profile_id": profile_id,
                "profile_name": profile_name,
                "profile_url": profile_url,
                "last_attempt_at": attempt_time,
                "certifications_status": "error",
                "rank_status": "error",
                "badges_status": "error",
                "agentblazer_status": "error",
                "stamps_status": "error",
            }

            # SKIP PARTICIPANTS WITHOUT A PROFILE URL
            if not profile_url:
                logger.warning(
                    "Skipping %s (%s): Trailblazer profile URL is missing.",
                    profile_name,
                    profile_id,
                )

                profile_status["certifications_status"] = "skipped"
                profile_status["rank_status"] = "skipped"
                profile_status["badges_status"] = "skipped"
                profile_status["agentblazer_status"] = "skipped"
                profile_status["stamps_status"] = "skipped"
                profile_status["overall_status"] = "skipped"

                all_scrape_statuses.append(profile_status)
                skipped_profiles += 1

                continue

            # CERTIFICATIONS
            try:
                response = scrape_profile(
                    profile_url,
                    profile_name,
                    profile_id,
                    RAW_DATA_DIR,
                )

                certifications = extract_certifications(response)

                for cert in certifications:
                    cert["profile_id"] = profile_id
                    cert["profile_name"] = profile_name
                    cert["profile_url"] = profile_url

                certifications = clean_certifications(certifications)
                all_certifications.extend(certifications)

                profile_status["certifications_status"] = (
                    "success" if certifications else "empty"
                )

                successful_profiles += 1

                logger.info(
                    "Retrieved %d certifications for %s",
                    len(certifications),
                    profile_name,
                )

            except Exception:
                failed_profiles += 1
                logger.exception(
                    "Certification retrieval failed for %s",
                    profile_name,
                )

            # RANK AND PROFILE SUMMARY
            rank_data = None

            try:
                rank_data = fetch_profile_rank(
                    profile_url,
                    profile_id,
                    RAW_DATA_DIR,
                )

                summary = extract_profile_summary(
                    rank_data,
                    profile_id,
                    profile_name,
                    profile_url,
                    superbadge_count=0,
                )

                all_profile_summaries.append(summary)
                profile_status["rank_status"] = "success"

            except Exception:
                logger.exception(
                    "Rank retrieval or summary extraction failed for %s",
                    profile_name,
                )

            # BADGES AND SUPERBADGES
            profile_badges = []
            profile_superbadges = []

            try:
                badge_edges = fetch_profile_badges(
                    profile_url,
                    profile_id,
                    RAW_DATA_DIR,
                )

                profile_badges = extract_badges(
                    badge_edges,
                    profile_id,
                    profile_name,
                    profile_url,
                )

                profile_superbadges = extract_superbadges(
                    profile_badges
                )

                all_badges.extend(profile_badges)
                all_superbadges.extend(profile_superbadges)

                profile_status["badges_status"] = (
                    "success" if profile_badges else "empty"
                )

                logger.info(
                    "Retrieved %d badges and %d superbadges for %s",
                    len(profile_badges),
                    len(profile_superbadges),
                    profile_name,
                )

            except Exception:
                logger.exception(
                    "Badge retrieval failed for %s",
                    profile_name,
                )

            # UPDATE SUMMARY WITH SUPERBADGE COUNT
            if all_profile_summaries and (
                all_profile_summaries[-1].get("profile_id") == profile_id
            ):
                all_profile_summaries[-1]["superbadge_count"] = len(
                    profile_superbadges
                )

            # AGENTBLAZER
            try:
                levels = fetch_agentblazer_status(
                    profile_url,
                    profile_id,
                    RAW_DATA_DIR,
                )

                agentblazer_records = extract_agentblazer(
                    levels,
                    profile_id,
                    profile_name,
                    profile_url,
                )

                all_agentblazer.extend(agentblazer_records)

                profile_status["agentblazer_status"] = (
                    "success" if agentblazer_records else "empty"
                )

                logger.info(
                    "Retrieved %d Agentblazer levels for %s",
                    len(agentblazer_records),
                    profile_name,
                )

            except Exception:
                logger.exception(
                    "Agentblazer retrieval failed for %s",
                    profile_name,
                )

            # EARNED STAMPS
            try:
                stamp_edges = fetch_profile_stamps(
                    profile_url,
                    profile_id,
                    RAW_DATA_DIR,
                )

                stamp_records = extract_stamps(
                    stamp_edges,
                    profile_id,
                    profile_name,
                    profile_url,
                )

                all_stamps.extend(stamp_records)

                profile_status["stamps_status"] = (
                    "success" if stamp_records else "empty"
                )

                logger.info(
                    "Retrieved %d stamps for %s",
                    len(stamp_records),
                    profile_name,
                )

            except Exception:
                logger.exception(
                    "Stamp retrieval failed for %s",
                    profile_name,
                )

            # OVERALL PARTICIPANT STATUS
            endpoint_statuses = [
                profile_status["certifications_status"],
                profile_status["rank_status"],
                profile_status["badges_status"],
                profile_status["agentblazer_status"],
                profile_status["stamps_status"],
            ]

            if all(status == "error" for status in endpoint_statuses):
                profile_status["overall_status"] = "error"
            elif any(status == "error" for status in endpoint_statuses):
                profile_status["overall_status"] = "partial"
            else:
                profile_status["overall_status"] = "success"

            all_scrape_statuses.append(profile_status)

            logger.info(
                "Finished %s: %s",
                profile_name,
                profile_status["overall_status"],
            )

        # CERTIFICATION EXPORT
        if all_certifications:
            grouped = group_by_year(all_certifications)
            print_report(grouped)

        else:
            logger.warning("No certifications were retrieved.")

        export_certifications(
            all_certifications,
            output_dir=PROCESSED_DATA_DIR,
            filename="all_trailblazer_certifications",
        )

        # ACHIEVEMENT EXPORT
        export_achievements(
            profile_summaries=all_profile_summaries,
            badges=all_badges,
            superbadges=all_superbadges,
            agentblazer=all_agentblazer,
            stamps=all_stamps,
            output_dir=PROCESSED_DATA_DIR,
        )

        # PARTICIPANT SCRAPE STATUS EXPORT
        export_scrape_status(
            all_scrape_statuses,
            output_dir=PROCESSED_DATA_DIR,
        )

        # CONSOLIDATED PARTICIPANT EXPORT
        export_all_participants(
            output_dir=PROCESSED_DATA_DIR,
        )
        
        # DATA VALIDATION
        validation_passed = validate_exports(PROFILES_FILE)

        if not validation_passed:
            logger.error(
                "Data validation failed. Please review the validation report."
            )
        else:
            logger.info("All data validation checks passed.")

        # FINAL REPORT
        logger.info("------------------------------------")
        logger.info("TRAILBLAZER SCRAPING COMPLETED")
        logger.info("------------------------------------")

        logger.info(
            "Certification profiles successful: %d",
            successful_profiles,
        )

        logger.info(
            "Certification profiles failed: %d",
            failed_profiles,
        )

        logger.info(
            "Profiles skipped (missing URL): %d",
            skipped_profiles,
        )

        logger.info("Total certifications: %d", len(all_certifications))
        logger.info("Total badges: %d", len(all_badges))
        logger.info("Total superbadges: %d", len(all_superbadges))
        logger.info("Total Agentblazer records: %d", len(all_agentblazer))
        logger.info("Total stamps: %d", len(all_stamps))

        logger.info(
            "Scrape status records prepared: %d",
            len(all_scrape_statuses),
        )

    except Exception:
        logger.exception("The scraper failed.")
        raise


if __name__ == "__main__":
    main()
