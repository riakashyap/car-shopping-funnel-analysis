import pandas as pd
import re

# Question 1 - Which user groups show the strongest engagement, and which are struggling?

# Step 1 - Load and join the raw data

# Load original data (read-only)
sessions = pd.read_excel("root Analytics Case Study_Raw Data.xlsx", sheet_name="session_data")
events = pd.read_excel("root Analytics Case Study_Raw Data.xlsx", sheet_name="event_data")

# Left join, keep every event row attach session-level attributes
joined = events.merge(sessions, on="session_id", how="left")

# Sanity checks
print("sessions:", sessions.shape)
print("events:  ", events.shape)
print("joined:  ", joined.shape)   # should be (4790, 9) - same rows as events, +4 columns
print(joined.head(10))

# Write to a new excel file, leaving the original untouched 
joined.to_excel("joined_output.xlsx", sheet_name="joined_event_level", index=False)
print("\nSaved to joined_output.xlsx")

# Step 2 - Tag each event with the funnel stage it represents, then collapse to one row per session

# Tag each event row with which funnel stage it belongs to
on_shop = joined['page'] == '/shop-cars'
on_vdp = joined['page'].str.startswith('/vehicles')

joined['is_shop_view']     = on_shop & (joined['event_name'] == 'page_view')
joined['is_shop_engage']   = on_shop & (joined['event_name'].isin(['filter_expand', 'vin_card_click']))
joined['is_vdp_view']      = on_vdp  & (joined['event_name'] == 'page_view')
joined['is_vdp_engage']    = on_vdp  & (joined['event_name'] == 'nav_click')
joined['is_start_purchase'] = joined['event_name'] == 'start_purchase'

# Collapse to one row per session: True if that session ever hit each stage
funnel_cols = ['is_shop_view', 'is_shop_engage', 'is_vdp_view', 'is_vdp_engage', 'is_start_purchase']

session_funnel = joined.groupby(
    ['session_id', 'channel', 'device', 'user_type']
)[funnel_cols].max().reset_index()

print(session_funnel.shape)   # should be (1000, 9) - one row per session
print(session_funnel.head(10))

session_funnel.to_excel("session_funnel.xlsx", sheet_name="session_funnel", index=False)
print("\nSaved to session_funnel.xlsx")

# Overall funnel: % of all sessions reaching each stage
total_sessions = len(session_funnel)

print("\nOVERALL FUNNEL")
for col in funnel_cols:
    n = session_funnel[col].sum()
    print(f"{col:20s} {n:4d} / {total_sessions}  ({n/total_sessions:.1%})")

# Step 3 - Break down the funnel by segment (channel/device/user_type)

# Funnel by segment: channel, device, user_type
def funnel_by_segment(df, segment_col):
    result = df.groupby(segment_col)[funnel_cols + ['session_id']].agg(
        sessions=('session_id', 'count'),
        shop_view=('is_shop_view', 'sum'),
        shop_engage=('is_shop_engage', 'sum'),
        vdp_view=('is_vdp_view', 'sum'),
        vdp_engage=('is_vdp_engage', 'sum'),
        start_purchase=('is_start_purchase', 'sum'),
    )
    # convert counts to % of that segment's sessions
    for col in ['shop_view', 'shop_engage', 'vdp_view', 'vdp_engage', 'start_purchase']:
        result[col + '_pct'] = (result[col] / result['sessions'] * 100).round(1)
    return result

print("\nBY CHANNEL")
by_channel = funnel_by_segment(session_funnel, 'channel')
pd.set_option('display.max_columns', None)
pd.set_option('display.width', 200)
print(by_channel)

print("\nBY DEVICE")
by_device = funnel_by_segment(session_funnel, 'device')
print(by_device)

print("\nBY USER_TYPE")
by_user_type = funnel_by_segment(session_funnel, 'user_type')
print(by_user_type)

# Look specifically at Paid Social sessions that reached vdp_engage (the "engaged but didn't buy" cases)
engaged_no_purchase = session_funnel[
    (session_funnel['channel'] == 'Paid Social') &
    (session_funnel['is_vdp_engage'] == True)
]
print(f"Paid Social sessions with VDP engagement: {len(engaged_no_purchase)}")

sample_ids = engaged_no_purchase['session_id'].sample(5, random_state=42).tolist()
print(joined[joined['session_id'].isin(sample_ids)][['session_id', 'page', 'event_name', 'event_label']])

# Save all three to one Excel file, each on its own sheet

with pd.ExcelWriter("segment_funnels.xlsx") as writer:
    by_channel.to_excel(writer, sheet_name="by_channel")
    by_device.to_excel(writer, sheet_name="by_device")
    by_user_type.to_excel(writer, sheet_name="by_user_type")

print("\nSaved to segment_funnels.xlsx")

# Vehicle overlap check: do multiple sessions land on the exact same vehicle?
print("\nVehicle overlap within Paid Social sessions")
ps_vdp_visits = joined[
    (joined['channel'] == 'Paid Social') &
    (joined['page'].str.startswith('/vehicles')) &
    (joined['event_name'] == 'page_view')
][['session_id', 'page', 'event_label']].drop_duplicates()

print(f"Total Paid Social VDP visits: {len(ps_vdp_visits)}")
print("\nHow many DIFFERENT sessions visited each vehicle:")
vehicle_session_counts = ps_vdp_visits.groupby('page')['session_id'].nunique().sort_values(ascending=False)
print(vehicle_session_counts)

print("\nSessions that visited the most-repeated vehicle:")
top_vehicle = vehicle_session_counts.index[0]
repeat_sessions = ps_vdp_visits[ps_vdp_visits['page'] == top_vehicle]
print(repeat_sessions)

# Step 4a - Investigate Direct specifically: does engaging with the VDP actually predict conversion for this channel?

# Direct sessions that engaged with VDP but did NOT purchase
direct_stalled = session_funnel[
    (session_funnel['channel'] == 'Direct') &
    (session_funnel['is_vdp_engage'] == True) &
    (session_funnel['is_start_purchase'] == False)
]
print(f"\nDirect sessions that engaged with VDP but did NOT purchase: {len(direct_stalled)}")

direct_stalled_tabs = joined[
    (joined['session_id'].isin(direct_stalled['session_id'])) &
    (joined['event_name'] == 'nav_click')
]['event_label'].value_counts()
print("\nTabs clicked by Direct sessions that DID NOT convert:")
print(direct_stalled_tabs)

direct_converted = session_funnel[
    (session_funnel['channel'] == 'Direct') &
    (session_funnel['is_vdp_engage'] == True) &
    (session_funnel['is_start_purchase'] == True)
]
direct_converted_tabs = joined[
    (joined['session_id'].isin(direct_converted['session_id'])) &
    (joined['event_name'] == 'nav_click')
]['event_label'].value_counts()
print("\nTabs clicked by Direct sessions that DID convert:")
print(direct_converted_tabs)

# Step 4b - Test whether the funnel is actually sequential, across all channels

print("\n\nACROSS ALL CHANNELS: tab clicked vs conversion outcome")
all_engaged = session_funnel[session_funnel['is_vdp_engage'] == True][['session_id', 'is_start_purchase']]
tab_clicks = joined[joined['event_name'] == 'nav_click'][['session_id', 'event_label']]
tab_outcome = tab_clicks.merge(all_engaged, on='session_id')

tab_conversion_rate = tab_outcome.groupby('event_label')['is_start_purchase'].agg(['count', 'mean'])
tab_conversion_rate['mean'] = (tab_conversion_rate['mean'] * 100).round(1)
tab_conversion_rate = tab_conversion_rate.rename(columns={'count': 'sessions', 'mean': 'purchase_rate_pct'})
print(tab_conversion_rate.sort_values('purchase_rate_pct'))

# Direct check: are vdp_engage and start_purchase actually the same sessions?
print("\nCROSSTAB: is_vdp_engage vs is_start_purchase (ALL 1000 sessions)")
crosstab = pd.crosstab(session_funnel['is_vdp_engage'], session_funnel['is_start_purchase'], margins=True)
print(crosstab)

# Classify every session into one of the 3 paths
def classify(row):
    if row['is_vdp_engage'] and row['is_start_purchase']:
        return 'both'  # rare - engaged AND bought
    elif row['is_vdp_engage']:
        return 'browser'
    elif row['is_start_purchase']:
        return 'decisive_buyer'
    else:
        return 'bouncer'

session_funnel['path'] = session_funnel.apply(classify, axis=1)

# Export the final session-level table (with Path) for Tableau
session_funnel_export = session_funnel.rename(columns={
    'channel': 'Channel',
    'device': 'Device',
    'user_type': 'User Type',
    'is_shop_view': 'Viewed Shop Cars',
    'is_shop_engage': 'Engaged Shop Cars',
    'is_vdp_view': 'Viewed VDP',
    'is_vdp_engage': 'Engaged VDP (nav_click)',
    'is_start_purchase': 'Started Purchase',
    'path': 'Path'
})

session_funnel_export.to_excel("session_funnel_tableau.xlsx", sheet_name="session_funnel", index=False)
print("\nSaved session_funnel_tableau.xlsx for Tableau, shape:", session_funnel_export.shape)

print("\n\nPATH MIX BY DEVICE")
device_mix = pd.crosstab(session_funnel['device'], session_funnel['path'], normalize='index') * 100
print(device_mix.round(1))
print()
print("Raw counts:")
print(pd.crosstab(session_funnel['device'], session_funnel['path']))

print("\n\nPATH MIX BY USER_TYPE")
user_mix = pd.crosstab(session_funnel['user_type'], session_funnel['path'], normalize='index') * 100
print(user_mix.round(1))
print()
print("Raw counts:")
print(pd.crosstab(session_funnel['user_type'], session_funnel['path']))

# Step 5 - Data quality fix - correct a year typo in event_label

# Data quality fix: correct year typos in event_label (2033 to 2023, 2044 to 2024)
def fix_year_typo(label):
    match = re.match(r'^(\d{4})(.*)', str(label))
    if match:
        year = int(match.group(1))
        rest = match.group(2)
        if year > 2026:  # no realistic car listing has a year this high - it's a typo
            year -= 10
            return f"{year}{rest}"
    return label

print("Rows affected before cleaning:", joined['event_label'].apply(lambda x: bool(re.match(r'^(203[3-9]|204\d)', str(x)))).sum())

joined['event_label'] = joined['event_label'].apply(fix_year_typo)

print("Rows still matching typo years after cleaning (should be 0):", joined['event_label'].apply(lambda x: bool(re.match(r'^(203[3-9]|204\d)', str(x)))).sum())

# Re-check vehicle-level conversion with cleaned labels 
vdp_views_clean = joined[joined['is_vdp_view']][['session_id', 'page', 'event_label']].drop_duplicates()
vdp_views_clean = vdp_views_clean.rename(columns={'page': 'vehicle_page', 'event_label': 'vehicle_name'})

purchases_clean = joined[joined['is_start_purchase']][['session_id']].drop_duplicates()
purchases_clean['purchased'] = True

vehicle_outcomes = vdp_views_clean.merge(purchases_clean, on='session_id', how='left')
vehicle_outcomes['purchased'] = vehicle_outcomes['purchased'].fillna(False)

print("\n\n VEHICLE-LEVEL CONVERSION RATE")
vehicle_summary = vehicle_outcomes.groupby(['vehicle_page', 'vehicle_name'])['purchased'].agg(['count', 'sum', 'mean'])
vehicle_summary['mean'] = (vehicle_summary['mean'] * 100).round(1)
vehicle_summary = vehicle_summary.rename(columns={'count': 'sessions', 'sum': 'purchases', 'mean': 'conversion_pct'})
vehicle_summary = vehicle_summary.sort_values('conversion_pct', ascending=False)
print(vehicle_summary)

print(f"\nTotal unique vehicles: {vehicle_outcomes['vehicle_page'].nunique()}  (should be 13)")

# Question 2 - Media driver performance & Display specifically

# Step 6 - Pull Display's core funnel metrics out of the by_channel table already built in Step 3, for a focused look.

# Display recap - pull Display's row out of the by_channel table we already built
print("\nDISPLAY RECAP")
print(by_channel.loc['Display'])

# Step 7 - Apply the same 4-path classification specifically to Display, and compare against Organic Search (a strong,
# high-intent channel) and Paid Social (an anomalous channel with high engagement but zero conversion) as reference points.

# Display's path mix, same 3-path lens we used in Q1
display_sessions = session_funnel[session_funnel['channel'] == 'Display']
print(f"\nTotal Display sessions: {len(display_sessions)}")

display_path_counts = display_sessions['path'].value_counts()
display_path_pct = (display_sessions['path'].value_counts(normalize=True) * 100).round(1)

print("\nDisplay path mix (counts):")
print(display_path_counts)
print("\nDisplay path mix (%):")
print(display_path_pct)

# For comparison, same breakdown for Organic Search (largest, "healthy" channel) and Paid Social (the anomaly)
print("\nFor comparison: Organic Search")
print((session_funnel[session_funnel['channel'] == 'Organic Search']['path'].value_counts(normalize=True) * 100).round(1))

print("\nFor comparison: Paid Social")
print((session_funnel[session_funnel['channel'] == 'Paid Social']['path'].value_counts(normalize=True) * 100).round(1))

# Step 8 - Check Display's audience composition (device, user_type) against the site-wide average, to test whether its lower
# conversion rate is explained by WHO it reaches rather than a problem with the channel itself.

# What does Display traffic actually look like - device and user_type composition
print("\nDISPLAY: DEVICE COMPOSITION")
print(display_sessions['device'].value_counts(normalize=True).round(3) * 100)

print("\nDISPLAY: USER_TYPE COMPOSITION")
print(display_sessions['user_type'].value_counts(normalize=True).round(3) * 100)

# Compare to overall site-wide composition, so we know if Display over- or under-indexes on mobile/returning
print("\nSITE-WIDE (ALL CHANNELS) DEVICE COMPOSITION, for comparison")
print(session_funnel['device'].value_counts(normalize=True).round(3) * 100)

print("\nSITE-WIDE (ALL CHANNELS) USER_TYPE COMPOSITION, for comparison")
print(session_funnel['user_type'].value_counts(normalize=True).round(3) * 100)

# Step 8b - Control for user_type directly - does Display's conversion gap persist even when comparing new-to-new and returning-to-returning across channels?
# (Testing whether audience composition fully explains Display's lower conversion, or whether there's a channel-specific effect on top of it)

session_purchase = joined.groupby(['session_id','channel','user_type'])['is_start_purchase'].max().reset_index()

print("\nCONVERSION RATE BY CHANNEL, CONTROLLING FOR USER_TYPE")
result = session_purchase.groupby(['channel','user_type'])['is_start_purchase'].agg(['count','mean'])
result['mean'] = (result['mean']*100).round(1)
print(result)

# Step 9 - Full path-mix breakdown across all 6 channels, to see the complete picture

print("\nPATH MIX BY CHANNEL (all 6)")
channel_path_mix = pd.crosstab(session_funnel['channel'], session_funnel['path'], normalize='index') * 100
print(channel_path_mix.round(1))

# Question 3 - UX investigation (supplementary data checks)

# INVESTIGATION 1: Filter usage - does using filters (vs. clicking
# a car directly without filtering) relate to downstream conversion? 
print("\n\nINVESTIGATION 1: FILTER USAGE")

used_filter = joined[joined['event_name'] == 'filter_expand'][['session_id']].drop_duplicates()
used_filter['used_filter'] = True

session_funnel_f = session_funnel.merge(used_filter, on='session_id', how='left')
session_funnel_f['used_filter'] = session_funnel_f['used_filter'].fillna(False)

# Only look at sessions that engaged with shop cars at all
engaged_shop = session_funnel_f[session_funnel_f['is_shop_engage'] == True]

print(f"\nShop-engaged sessions: {len(engaged_shop)}")
print("\nOutcome (path) by whether they used a filter first:")
filter_outcome = pd.crosstab(engaged_shop['used_filter'], engaged_shop['path'], normalize='index') * 100
print(filter_outcome.round(1))
print("\nRaw counts:")
print(pd.crosstab(engaged_shop['used_filter'], engaged_shop['path']))

# How many distinct filters does a session use, on average?
filter_counts = joined[joined['event_name'] == 'filter_expand'].groupby('session_id')['event_label'].nunique()
print(f"\nAmong sessions that used at least one filter (n={len(filter_counts)}):")
print(filter_counts.describe())

# Which specific filters are used most often?
print("\nMost commonly opened filters (overall):")
print(joined[joined['event_name'] == 'filter_expand']['event_label'].value_counts())

# INVESTIGATION 2: How many distinct vehicles does a session view? 
print("\n\nINVESTIGATION 2: NUMBER OF VEHICLES VIEWED PER SESSION")

vdp_pages_per_session = joined[joined['is_vdp_view']].groupby('session_id')['page'].nunique().rename('n_vehicles_viewed')
session_funnel_v = session_funnel.merge(vdp_pages_per_session, on='session_id', how='left')
session_funnel_v['n_vehicles_viewed'] = session_funnel_v['n_vehicles_viewed'].fillna(0).astype(int)

print("\nDistribution of # vehicles viewed, among sessions that viewed at least 1:")
viewed_at_least_one = session_funnel_v[session_funnel_v['n_vehicles_viewed'] > 0]
print(viewed_at_least_one)
