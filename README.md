# BWBW Trailblazer Certification & Achievement Scraper

A Python-based data collection and dashboard application developed for **Bring Women Back to Work (BWBW)**.

The project collects publicly available Salesforce Trailhead profile information, tracks participants' certifications and learning achievements, exports structured datasets, and provides a Streamlit dashboard to explore programme learning progress.

---

## 1. Project Features

### Trailblazer profile scraping

The scraper collects publicly available information from Salesforce Trailblazer profiles:

- Certifications
- Trailblazer rank and points
- Earned badge counts
- Completed trails
- Earned badges
- Superbadges
- Agentblazer status and levels
- Event stamps

### Data management

- Incremental exports that preserve previously collected records.
- Duplicate detection and record updates.
- Stable participant identification using `profile_id`.
- Support for new participants added to the input file.
- Preservation of historical records when participants are removed from the input file.
- Preservation of previously collected data when profiles become unavailable or private.
- Scrape status tracking for each participant.
- Automated data validation.

### Dashboard

The Streamlit dashboard provides an overview of:

- Programme participation
- Certification progress
- Monthly certification trends
- Badge discovery over time
- Salesforce skill categories
- Learning achievement types
- Superbadges and Agentblazer achievements
- Individual participant learning progress
- Scraping coverage and data refresh information

---

## 2. Project Structure

```text
trailblazer-certification-scraper/
│
├── config/
│
├── input/
│   ├── profiles.csv
│   └── profiles.example.csv
│
├── data/
│   ├── raw/
│   │
│   └── processed/
│       ├── all_trailblazer_certifications.csv
│       ├── all_trailblazer_certifications.xlsx
│       ├── profile_summary.csv
│       ├── badges.csv
│       ├── superbadges.csv
│       ├── agentblazer.csv
│       ├── stamps.csv
│       ├── all_trailblazer_achievements.xlsx
│       ├── scrape_status.csv
│       └── all_participants.csv
│
├── historical_data/
│
├── dashboard/
│   └── app.py
│
├── logs/
│
├── src/
│   ├── logger_config.py
│   ├── status_exporter.py
│   ├── all_participants_exporter.py
│   ├── scraper.py
│   ├── extractor.py
│   ├── achievement_scraper.py
│   ├── achievement_extractor.py
│   ├── achievement_exporter.py
│   ├── exporter.py
│   ├── processor.py
│   └── validator.py
│
├── tests/
│
├── main.py
├── requirements.txt
├── Makefile
├── .gitignore
└── README.md
```

---

## 3. Requirements

The project uses Python 3.

Main dependencies:

- requests
- pandas
- openpyxl
- pytest
- streamlit
- plotly

Install dependencies with:

```bash
make install
```

Alternatively:

```bash
python3 -m pip install -r requirements.txt
```

---

## 4. Input Data

The scraper uses:

`input/profiles.csv`

Expected columns:

| Column | Description |
|---|---|
| `profile_id` | Stable internal participant identifier |
| `profile_name` | Participant name |
| `profile_url` | Salesforce Trailblazer profile URL |
| `cohort` | Participant cohort |
| `country` | Participant country |
| `email` | Participant email |
| `status` | Participant status |

Example:

```csv
profile_id,profile_name,profile_url,cohort,country,email,status
001XXXXXXXXXXXXXXX,Example Participant,https://trailblazer.me/id/example,Cohort 1,Italy,example@email.com,Current Participant
```

### Participant identification

The `profile_id` is the stable internal identifier used to connect participant information across datasets.

It is independent of the participant's name and Trailblazer profile URL.

This means that if a participant changes their profile URL or name, previously collected records can still be associated with the same participant.

### Missing profile URLs

Participants with a valid `profile_id` and `profile_name`, but no `profile_url`, remain in the participant list.

Their API requests are skipped until a profile URL is provided. When the URL is added, the next scraper run can continue collecting data using the existing participant ID.

---

## 5. Running the Scraper

From the project root directory, run:

```bash
make scrape
```

This executes:

```bash
python3 main.py
```

The scraper:

1. Loads participant information from `input/profiles.csv`.
2. Identifies participants with valid profile URLs.
3. Retrieves publicly available Trailblazer data.
4. Extracts certifications and learning achievements.
5. Updates existing datasets without deleting historical records.
6. Exports participant scrape statuses.
7. Generates the consolidated participant dataset.
8. Runs automated export validation.

The scraper retrieves current profile data on each run and merges it with previously collected records.

---

## 6. Running the Dashboard

The project includes a Streamlit dashboard for exploring participant learning progress.

Start it from the project root directory:

```bash
make dashboard
```

This runs:

```bash
python3 -m streamlit run dashboard/app.py
```

Streamlit will provide a local URL in the terminal, usually:

```text
http://localhost:8501
```

Open this URL in your browser.

### Dashboard data source

The dashboard uses:

`data/processed/all_participants.csv`

This is the consolidated participant dataset and is the dashboard's master participant list.

Using this file ensures that participants remain visible even if they have no profile URL or no collected achievements.

Certifications, badges, superbadges, and Agentblazer records are associated with participants through `profile_id`, rather than profile URLs.

### Dashboard sections

The dashboard includes:

1. **Learning Overview** – programme participation and learning KPIs.
2. **Certification Progress** – certification totals and monthly trends.
3. **Badge Activity Over Time** – monthly badges first discovered by the scraper.
4. **Salesforce Skills Landscape** – distribution of learning across skill categories.
5. **Learning Depth by Skill Area** – participant learning achievements by skill.
6. **Learning Achievement Types** – breakdown of achievement types.
7. **Agentblazer and Superbadge Overview** – additional learning achievements.
8. **Badge Classification Review** – review of badge categories.
9. **Participant Details** – individual learning progress.
10. **Methodology and Data Notes** – explanations of the data and its limitations.

Participant IDs and email addresses are excluded from the dashboard's participant-facing details and download.

---

## 7. Data Exports

All processed datasets are stored in:

`data/processed/`

| File | Description |
|---|---|
| `all_trailblazer_certifications.csv` | Consolidated certification records |
| `all_trailblazer_certifications.xlsx` | Excel version of certification records |
| `profile_summary.csv` | Participant Trailblazer profile information |
| `badges.csv` | Earned badge records |
| `superbadges.csv` | Superbadge records |
| `agentblazer.csv` | Agentblazer records |
| `stamps.csv` | Earned event stamps |
| `all_trailblazer_achievements.xlsx` | Consolidated achievement workbook |
| `scrape_status.csv` | Scraping status for each participant |
| `all_participants.csv` | Consolidated participant list and scrape status |

### Master participant export

`all_participants.csv` combines participant information with scraping status.

It is designed to preserve the full participant population independently of changes to the input file.

It includes information such as:

- Participant ID
- Participant name
- Profile URL
- Participant status
- Last scraping attempt
- Last successful scrape
- Overall scrape status

---

## 8. Incremental Data Collection and Deduplication

The scraper preserves historical data and avoids creating duplicate records when it runs repeatedly.

Records are identified using the following keys:

| Dataset | Deduplication key |
|---|---|
| Certifications | `profile_id` + certification name + completion date |
| Badges | `profile_id` + earned award ID |
| Superbadges | `profile_id` + earned award ID |
| Profile summary | `profile_id` |
| Agentblazer | `profile_id` + status name + level + edition |
| Stamps | `profile_id` + reward ID |

### Certification records

The same certification can appear more than once for a participant if it was completed again after expiring.

The completion date is therefore part of the certification deduplication key.

### Badge discovery dates

The `first_seen_date` field represents the date when the scraper first discovered a badge.

It does **not** represent the actual date the participant earned the badge.

The scraper preserves existing first-seen dates and assigns a date only to newly discovered badges.

Historical badges without a known first-seen date remain blank. No historical dates are invented.

The dashboard therefore labels this information as badge discovery activity, not actual badge earning activity.

---

## 9. Scrape Status Tracking

The scraper maintains:

`scrape_status.csv`

It tracks the status of individual data collection operations for each participant.

Status fields include:

- `certifications_status`
- `rank_status`
- `badges_status`
- `agentblazer_status`
- `stamps_status`
- `overall_status`
- `last_attempt_at`
- `last_successful_scrape`

Possible overall statuses:

| Status | Meaning |
|---|---|
| `success` | All relevant scraping operations completed successfully |
| `partial` | Some operations succeeded while others did not |
| `error` | Scraping operations failed |
| `skipped` | Scraping was skipped, for example because the profile URL is missing |

Previously collected data is retained when a profile is unavailable or a scraping operation fails.

A failed or skipped scrape does not automatically mean that a participant has no achievements.

---

## 10. Data Validation

The project includes automated validation of exported datasets.

Run the validation tests with:

```bash
make test
```

This executes:

```bash
python3 -m pytest
```

The scraper also runs export validation as part of its normal execution.

Validation checks include:

- Participant IDs are present.
- Participant counts match the input list.
- Missing profile URLs are correctly marked as skipped.
- Overall scrape statuses use valid values.
- Required export files exist.
- Required columns are present.
- Duplicate records are not present for datasets with defined deduplication keys.

The tests should be run after making changes to the scraper or exporters.

---

## 11. Makefile Commands

The project includes a `Makefile` to simplify common tasks.

Run commands from the project root directory.

| Command | Description |
|---|---|
| `make help` | Display available commands |
| `make install` | Install project dependencies |
| `make scrape` | Run the Trailblazer scraper |
| `make dashboard` | Start the Streamlit dashboard |
| `make test` | Run automated tests |

If you forget a command, simply run:

```bash
make help
```

---

## 12. Logging

Logs are stored in:

`logs/`

Logging helps track:

- Scraping progress
- Successful API requests
- Failed requests
- Export operations
- Validation results
- Errors and warnings

Logs can be used to investigate problems without losing previously collected data.

---

## 13. Important Technical Notes

### Public profile data

The scraper uses publicly accessible Salesforce Trailhead profile information and unofficial or undocumented Salesforce API endpoints.

These endpoints may change without notice. Changes to Salesforce's API behaviour may require updates to the scraper.

### Data completeness

The data reflects information returned by the public profile endpoints at the time of collection.

A missing record should not automatically be interpreted as proof that a participant has never earned that achievement.

### Historical preservation

The project is designed to preserve previously collected information, including when:

- A participant's profile becomes private.
- A profile is temporarily unavailable.
- A participant is removed from the current input list.
- An API request fails.

### Privacy

Participant identifiers and email addresses are internal data fields.

They should not be included in public dashboard views or shared participant reports.

---

## 14. Typical Workflow

For normal project use:

**Step 1 – Update participants**

Edit:

`input/profiles.csv`

Add new participants or update profile URLs.

**Step 2 – Run the scraper**

```bash
make scrape
```

**Step 3 – Review the exported data**

Check:

`data/processed/`

**Step 4 – Run tests if needed**

```bash
make test
```

**Step 5 – Open the dashboard**

```bash
make dashboard
```

**Step 6 – Review programme progress**

Use the dashboard to explore certification progress, learning achievements, badge discovery activity, and participant-level results.

---

## 15. Project Purpose

This project supports Bring Women Back to Work in monitoring and understanding participants' Salesforce learning journeys.

By combining certification data, learning achievements, participant information, and historical tracking, it provides a structured foundation for programme monitoring, reporting, and evaluation.