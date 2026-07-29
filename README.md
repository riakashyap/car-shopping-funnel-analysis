# car-shopping-funnel-analysis
Funnel and segmentation analysis of an online car marketplace's browsing and purchase behavior, using Python/pandas to investigate user paths, channel performance, and UX friction points.

# Shop Cars Analysis

Funnel and segmentation analysis of an online car marketplace's browsing and purchase behavior, using Python/pandas to investigate user paths, channel performance, and UX friction points.

## Setup

1. Clone this repo
2. Place your session/event-level Excel data file in the same folder as `analyze.py`
   (not included in this repo - see note below)
3. Install dependencies:
```bash
pip install -r requirements.txt
```
4. Run:
```bash
python analyze.py
```

## Note on data

The source data file is intentionally excluded from this repo, as the underlying dataset was provided as part of a private analytical exercise. Supply your own session-level and event-level data (with a matching schema — see "Data Schema" below) to run the analysis.

## Data Schema

**Session-level data:**
| Column | Description |
|---|---|
| session_id | Unique session identifier |
| channel | Traffic source |
| device | Device type (desktop/mobile) |
| user_type | New vs. returning user |
| sessions | Session count (always 1 per row) |

**Event-level data:**
| Column | Description |
|---|---|
| session_id | Unique session identifier |
| page | Page where event occurred |
| event_name | Type of event (page_view, filter_expand, vin_card_click, nav_click, start_purchase) |
| event_label | Metadata about the event (varies by event_name) |
| event_count | Number of times event was triggered (always 1 per row) |

## What this script does

- Joins session-level and event-level data on `session_id`
- Tags each event with the funnel stage it represents (Shop Cars view/engagement, Vehicle Detail Page view/engagement, purchase)
- Classifies each session into one of four behavioral paths: **Decisive Buyer** (purchases without exploring), **Browser** (explores without purchasing), **Bouncer** (neither) or **Both**
- Breaks down this classification by channel, device, and user type
- Includes a data-cleaning step correcting a labeling inconsistency found in vehicle year values
- Investigates filter usage and multi-vehicle browsing patterns as supplementary checks
- Exports a clean session-level table (`session_funnel_tableau.xlsx`) for further visualization in Tableau

## Key Visualizations

### Two Paths to Conversion, by Channel
![Path mix by channel](charts/Two_Paths_to_Conversion__by_Channel.png)

### Two Paths to Conversion, by Device
![Path mix by device](charts/Two_Paths_to_Conversion__by_Device.png)

### Two Paths to Conversion, by User Type
![Path mix by user type](charts/Two_Paths_to_Conversion__by_User_Type.png)

### Display vs. Organic Search vs. Paid Social
![Display comparison](charts/Display_vs__Organic_Search_vs__Paid_Social_path_mix.png)

### Display's Conversion Gap: New vs. Returning Users
![Display conversion gap](charts/Conversion_rate_by_Channel_vs__User_Type.png)

## Key Findings

- Vehicle Detail Page engagement and purchase are largely separate behaviors, not sequential funnel steps. Most sessions either explore in depth or convert quickly, rarely both.
- Channels form a spectrum from exploratory (high engagement, low conversion) to high-intent (low engagement, high conversion).
- One channel shows an anomalous pattern, high engagement paired with zero conversion which flagged for further investigation rather than treated as confirmed underperformance.
- A channel initially assumed to be broadly underperforming was found to convert new users excellently, with its weakness isolated specifically to how it re-engages returning visitors.
