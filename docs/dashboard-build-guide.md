# Dashboard build guide: Card Issuer Prospecting (Data Studio)

A click-by-click guide to building the dashboard on this project's BigQuery tables. Local study document, not in the public repo. Budget 2 to 3 hours.

**Name change:** Google renamed Looker Studio back to **Data Studio** in April 2026. The product is the same and still free. The URL is now https://datastudio.google.com. You do **not** need a "Looker instance". That is Looker (Google Cloud core), a separate paid product. If you created one, delete it in Cloud Console → Looker → Instances.

**Checked against:** the BigQuery mart schemas and Google's Data Studio docs (Dec 2026). Expected numbers come from the Dec 2019 to Jun 2026 build.

---

## The 4 rules that prevent most mistakes

1. **Use institution-level tables wherever you can.** `mart_prospect_score` has one row per institution, so Average, Count and MEDIAN() work correctly on it. Pages 1 and 2 are built from it.
2. **Never Sum or Average a column that is already a ratio or an average.** Examples: `issuer_revenue_lift_pct`, `incentive_pct_of_interchange`, and every `avg_*` and `share_*` column in `mart_segment_summary`. Averaging pre-computed ratios gives wrong answers. For covered issuers at the Standard offer, the naive average of `issuer_revenue_lift_pct` comes out **negative** (−2.6%) when the correct weighted figure is **+2.5%**. Rebuild ratios as `SUM(x) / SUM(y)` calculated fields, and set the raw ratio columns to aggregation **None** (or hide them).
3. **IDs and sort keys get aggregation None.** That covers `tier_order`, `prospect_rank`, `institution_id` and `scenario_id`.
4. **A control only filters charts that use its own data source.** BigQuery sources don't share field IDs, so a drop-down built on table A does nothing to a chart built on table B. When one control must drive two tables, use a field ID override (Step 1.6). To keep a control *away* from a chart, group the control with only the charts it should affect (Arrange → Group).

---

## Step 0. Check the data (2 minutes)

Run this in BigQuery Studio after `cloudshell/run_bigquery.sh` finishes.

```sql
select
  (select count(*) from card_prospecting_marts.mart_prospect_score)        as prospects,  -- 5,550
  (select count(*) from card_prospecting_marts.mart_deal_scenarios)        as deal_rows,  -- 49,950
  (select count(*) from card_prospecting_marts.mart_scenario_summary)      as scen_rows,  -- 90
  (select count(*) from card_prospecting_marts.mart_segment_quarter_trend) as trend_rows;
```

---

## Step 1. Create the report and connect the data (20 minutes)

1. Go to https://datastudio.google.com and sign in with the Google account that owns your Google Cloud project.
2. **Create → Report** (or **Blank report**). Accept the terms if asked.
3. In **Add data to report**, choose **BigQuery → My Projects → *your project* → card_prospecting_marts → mart_prospect_score → Add → Add to report**.
4. Rename the report (top left): `Card Issuer Prospecting: Partner Targeting Dashboard`.
5. **Resource → Manage added data sources → Add a data source → BigQuery**, then add each of these:
   - `mart_scenario_summary`
   - `mart_deal_scenarios`
   - `mart_segment_quarter_trend`
   - `fct_institution_quarter`

   You don't need `mart_segment_summary`. Its columns are pre-computed averages that can't be re-aggregated correctly, so page 2 uses `mart_prospect_score` instead.
6. **Field ID override, before you build any charts.** This lets one scenario drop-down drive both scenario tables. Go to **Resource → Manage field names and IDs → Add field override**:
   - `mart_scenario_summary.regulatory_scenario` → New ID `reg_scenario`
   - `mart_deal_scenarios.regulatory_scenario` → New ID `reg_scenario`
   - `mart_scenario_summary.deal_offer` → New ID `deal_offer_id`
   - `mart_deal_scenarios.deal_offer` → New ID `deal_offer_id`

   Google warns that overriding an ID a chart already uses breaks that chart, which is why this comes first.
7. For each data source (**Manage added data sources → Edit**):
   - **Data credentials: Owner's credentials** (the default). Viewers then don't need BigQuery access.
   - **Data freshness: 12 hours.** The data only changes when you rerun the pipeline, and caching keeps the query cost near zero.

---

## Step 2. Set field types and aggregations (30 minutes)

Open each data source (**Resource → Manage added data sources → Edit**). In the field list, set **Type** and **Default aggregation**. Anything not listed can stay at its default (text stays Text, booleans stay Boolean).

### `mart_prospect_score` (one row per institution)

| Field(s) | Type | Aggregation |
|---|---|---|
| `institution_id`, `tier_order`, `prospect_rank` | Number / Text as detected | **None** |
| `total_assets_usd`, `card_loans_usd`, `transaction_deposits_usd`, `est_debit_value_usd`, `est_credit_value_usd`, `est_card_volume_usd` | Currency → USD | Sum |
| `card_loans_cagr_3y`, `checking_cagr_3y`, `card_share_of_loans`, `card_chargeoff_rate_annualized` | **Percent** | Average |
| `prospect_score`, `economic_score`, `score_scale`, `score_growth`, `score_reachability`, `score_engagement`, `score_quality` | Number | Average |
| `latitude`, `longitude` | Number | None |

The percent fields are stored as decimals (0.082 = 8.2%), which is what Percent expects. Growth fields are blank for institutions without a card book (for example 979 of the 1,646 under $250M). Average ignores blanks, which is correct.

**Calculated fields** (**Add a field → Add calculated field**):

| Name | Formula | Type |
|---|---|---|
| `Size tier` | `CONCAT(CAST(tier_order AS TEXT), ". ", size_tier)` | Text |
| `State code` | `CONCAT("US-", state)` | Geo → Country subdivision (1st level) |
| `Location` | `CONCAT(CAST(latitude AS TEXT), ",", CAST(longitude AS TEXT))` | Geo → Latitude, Longitude |
| `Is top 250` | `prospect_rank <= 250` | Boolean |
| `Share in $1B-$10B` | `SUM(CASE WHEN tier_order = 3 THEN 1 ELSE 0 END) / COUNT(institution_id)` | Percent |

Why `Size tier`: the raw `size_tier` sorts alphabetically ("$1B-$10B" ends up before "$250M-$1B"). Prefixing the tier number ("1. Under $250M" … "6. Over $250B") gives you the right order everywhere with no sort settings.

### `mart_scenario_summary` (90 rows = 9 scenarios × 6 size tiers × covered/exempt)

| Field(s) | Type | Aggregation |
|---|---|---|
| `tier_order` | Number | None |
| `institutions`, `deals_that_work` | Number | Sum |
| `issuer_interchange_usd`, `network_incentive_usd`, `network_margin_usd`, `network_margin_from_working_deals_usd`, `issuer_net_gain_usd`, `issuer_interchange_uplift_usd` | Currency → USD | Sum |
| `incentive_pct_of_interchange`, `issuer_revenue_lift_pct` | Percent | **None** (don't put these in charts; use the calculated fields below) |

Calculated fields:

| Name | Formula | Type |
|---|---|---|
| `Share that work` | `SUM(deals_that_work) / SUM(institutions)` | Percent |
| `Incentive % of interchange` | `SUM(network_incentive_usd) / SUM(issuer_interchange_usd)` | Percent |
| `Issuer revenue lift` | `SUM(issuer_net_gain_usd) / SUM(issuer_interchange_usd)` | Percent |
| `Network margin ($M)` | `SUM(network_margin_from_working_deals_usd) / 1000000` | Number, 0 decimals |

### `mart_deal_scenarios` (one row per institution × scenario)

| Field(s) | Type | Aggregation |
|---|---|---|
| `tier_order`, `prospect_rank`, `institution_id`, `scenario_id` | as detected | None |
| all `*_usd` fields | Currency → USD | Sum |
| `issuer_revenue_lift_pct`, `incentive_pct_of_interchange` | Percent | None |
| `prospect_score` | Number | None |
| `incentive_rate_debit`, `incentive_rate_credit` | Percent, 2 decimals (0.0004 shows as 0.04% = 4 bps) | **Max** (the rate is the same on every row of a deal offer: 2, 4 or 6 bps for Lean, Standard, Aggressive) |
| `debit_fee_per_txn_usd`, `debit_fee_uplift_per_txn_usd` | Currency → USD, 3 decimals | None (per-transaction rates that differ by Durbin status; show them only in the row-level drill table) |

`deal_works_for_both` is Boolean. Leave it as is.

### `mart_segment_quarter_trend` and `fct_institution_quarter`

- `quarter_end` is a BigQuery DATE, so Data Studio detects it as **Date** automatically. Don't change it.
- All `*_usd` fields: Currency → USD, Sum. `institutions`, `card_accounts`, `members`: Number, Sum.
- In `fct_institution_quarter`, set `card_share_of_loans`, `card_line_utilization` and `card_chargeoff_rate_annualized` to Percent with aggregation **None**. They are per-institution ratios.

---

## Step 3. Theme, layout and pages (25 minutes)

You do this once and it applies to the whole report. Stay in **Edit** mode (the blue **Edit** button at the top right, if you're in View mode). The menus below are the ones in Google's current Data Studio docs.

### 3.1 Check the layout mode is Freeform

1. In the toolbar, click **Theme and layout**. A panel opens on the right with two tabs: **THEME** and **LAYOUT**.
2. Click **LAYOUT**. Under **Layout mode**, make sure **Freeform** is selected (the default since March 2025).

   Why: a Responsive report can't have report-level components, and the header in 3.4 needs one.

### 3.2 Set the layout (LAYOUT tab)

| Setting | Set it to | Why |
|---|---|---|
| **Navigation type** | **Left** (or **Tabs**) | Viewers see the 4 page names and can click between them |
| **Header** | On (Always show) | Gives viewers the page list and the share/reset buttons |
| **Display mode** | **Fit to width** | The report scales to the viewer's screen |
| **Canvas size** | **Custom**, width **1200**, height **1000** | Room for a header plus 2–3 rows of charts. Google allows up to 2000 × 10,000 px. |
| **Grid settings** | Grid size **20** px, **Snap to grid** on | Charts line up automatically when you drag them |
| **Report-level component position** | **Top** | The header bar from 3.4 sits in front of page charts |

If one page needs to be longer (page 3 has the most charts), go to that page, open **Page → Current page settings → STYLE**, and set its canvas height to 1400. Every other page keeps **Auto**, which inherits the 1200 × 1000 from above.

### 3.3 Customize the theme (THEME tab)

1. Click the **THEME** tab, then **Customize** at the top of the panel. The **Edit theme** panel opens.
2. **Primary styles**
   - Primary font family: **Inter** if it's in the list, otherwise **Roboto**
   - Primary font color: `#1f2933`
   - Report background color: `#f5f7fa` (light gray, so white chart cards stand out)
   - Component background: color `#ffffff`, opacity 100%
   - Border: color `#e2e8f0`, weight 1, radius **8 px**, shadow **none**
3. **Accent styles** (table headers, control headers, Apply buttons)
   - Accent font family: same as primary
   - Accent font color: `#ffffff`
   - Accent background color: `#1e3a8a` (navy)
4. **Textbox styles**
   - Font color `#1f2933`. Background transparent. **Hide textbox border** on.
5. **Data styles**
   - **Color by: Series order** (the default).
   - **Chart palette**, in order: `#2563eb`, `#1e3a8a`, `#93c5fd`, `#64748b`, `#cbd5e1`. The first 3 match the case-study figures. Gray covers anything beyond.
   - Chart title color `#1f2933`. Grid color `#e2e8f0`.
   - Chart header: **Show on hover**.
6. **Page navigation style**
   - Navigation background `#0f1b2d`, font color `#cbd5e1`, active font color `#ffffff`.
7. Close the panel. The theme saves automatically.

**Optional: consistent colors for covered vs exempt.** `durbin_status` is a breakdown on pages 2 and 3. To make "covered" always blue and "exempt" always navy, set **Data styles → Color by → Dimension values** in the theme panel. Then open the dimension value color map (Google calls it **Manage dimension values**; it opens from that Color by setting or from a chart's STYLE tab) and set `covered` = `#2563eb` and `exempt` = `#1e3a8a`. If you'd rather skip this, Series order works fine.

### 3.4 Build the header bar once, show it on every page

1. Click an empty spot on the canvas of page 1.
2. **Insert → Rectangle.** Drag it across the full width at the top, about 64 px tall. Data Studio has no box for typing an exact size. Use the grid instead: with the 20 px grid from 3.2, the rectangle snaps edge to edge (left edge on the canvas left edge, right edge on the right edge) and 3 grid squares tall (60 px). Exact pixels don't matter, only that it spans the width.
3. With the rectangle selected, go to **Style**: background `#0f1b2d`, border weight 0.
4. **Insert → Text.** Draw a box on top of the rectangle, starting one grid square in from the left, and type `Card Issuer Prospecting`. Style: font size 22, bold, color `#ffffff`.
5. Optional: a second text box near the right end of the bar reading `Data: FDIC, NCUA, Federal Reserve · Dec 2019 – Jun 2026`, size 11, color `#cbd5e1`.
6. Select all of them (Shift + click each one), then **Arrange → Group** (Ctrl/Cmd + G). This group has no controls, so grouping doesn't affect any filtering.
7. With the group selected, go to **Arrange → Make report-level**. The header now appears on every page. To undo it later, use **Arrange → Make page-level**.

Start every page's charts one grid square below the header bar so nothing sits under the header.

### 3.5 Create and name the pages

1. **Page → New page** three times, so you have 4 pages.
2. **Page → Manage pages.** Hover over each page → **⋮ → Rename**:
   - `1 · Prospect pipeline`
   - `2 · Segments`
   - `3 · Pricing scenarios`
   - `4 · Program health`
3. Drag them into that order in the same list if needed.
4. Add a subtitle on each page: a page-level text box just under the header, size 14, color `#475569`. Paste these exactly:
   - **Page 1:** `Which banks and credit unions should a card network's partnerships team call first? 5,550 institutions ranked by scale, growth, reachability, engagement and credit quality.`
   - **Page 2:** `Which segment deserves the first sales push? Mid-size institutions ($1B to $10B in assets) lead once reachability counts: 241 of the top 250 prospects sit there.`
   - **Page 3:** `Which deal terms work for both the issuer and the network, and how does the Durbin court ruling change that? Pick a regulatory outcome and an offer.`
   - **Page 4:** `After signing, how will we know an issuer's card program is healthy? Six KPIs to track, plus a public-data example.`

### 3.6 Quick check before you build charts

- Click **View**. The left navigation should list the 4 pages, and the dark header bar should appear on every page.
- Insert any test chart. It should come out blue (`#2563eb`) with a white rounded card. Then delete it.
- If the header doesn't show on page 2, it's still page-level: select it on page 1 → **Arrange → Make report-level**.

## Step 4. Page 1, Prospect pipeline (60 minutes)

Every chart on this page uses **`mart_prospect_score`**. When you insert a chart, look at the top of the **Setup** tab in the right-hand properties panel and check that **Data source** says `mart_prospect_score`. If it says something else, click the name and switch it.

**Layout of the page (1200 px wide):**

```
┌────────────────────────── header bar (report-level) ──────────────────────────┐
│ subtitle                                                                       │
│ [Size tier ▾] [Durbin ▾] [Type ▾] [State ▾] [Top 250 ▾] [Score ●───●]     │  controls row
│ [Scorecard 1] [Scorecard 2] [Scorecard 3] [Scorecard 4]                         │  KPI row
│ [ Map: top 250 by state, ~40% width ]  [ Prospect table, ~60% width ]          │  main row
│ footnote                                                                       │
└────────────────────────────────────────────────────────────────────────────────┘
```

### 4.1 Add three helper fields to the data source (5 minutes)

Step 2 already added `Size tier`, `State code`, `Location`, `Is top 250` and `Share in $1B-$10B`. This page needs three more. Go to **Resource → Manage added data sources → `mart_prospect_score` → Edit → Add a field → Add calculated field**:

| Name | Formula | Type | Aggregation | Used by |
|---|---|---|---|---|
| `Median assets` | `MEDIAN(total_assets_usd)` | Currency → USD | Auto | Scorecard 3. Data Studio's aggregation menu has no Median option, so a formula field is the way to get one. |
| `Score (filter)` | `prospect_score` | Number | **None** | The slider. Sliders filter on a numeric *dimension*, and `prospect_score` is a metric (Average) from Step 2. |
| `Institutions` | `COUNT_DISTINCT(institution_id)` | Number | Auto | Scorecard 1, plus the map. Easier to read than "Record Count". |

Click **Done → Close**.

### 4.2 Create the "Top 250 only" filter (2 minutes)

1. **Resource → Manage filters → + Add a filter.**
2. Name: `Top 250 only`. Data source: `mart_prospect_score`.
3. **Include** · field `prospect_rank` · condition **Less than or equal to (≤)** · value `250`.
4. **Save → Close.** You'll attach this filter to scorecards 2–4 only. It's a fixed chart filter, separate from the viewer controls.

### 4.3 KPI row: four scorecards (15 minutes)

For each one: **Insert → Scorecard**, click the canvas, then set it up in the **Setup** and **Style** tabs on the right. Make all four the same size (about one-quarter of the width, 100 px tall). Select all four, then **Arrange → Distribute horizontally**.

| # | Setup → Metric | Setup → Filter (Add filter) | Style → Primary metric | Rename the metric to | You should see |
|---|---|---|---|---|---|
| 1 | `Institutions` | none | Compact numbers off, 0 decimals | Institutions scored | **5,550** |
| 2 | `est_card_volume_usd` (Sum) | `Top 250 only` | Compact numbers **on**, 1 decimal | Top-250 card volume | **$280.0B** |
| 3 | `Median assets` | `Top 250 only` | Compact numbers on, 1 decimal | Median assets, top 250 | **$3.0B** |
| 4 | `Share in $1B-$10B` | `Top 250 only` | 1 decimal | Top 250 in the $1B-$10B tier | **96.4%** |

How to rename a metric inside a chart: in the Setup tab, hover over the metric chip, click the **pencil (edit) icon**, and type the new name in the **Name** box. This only changes the label in this chart.

Style for all four: number font size 28. Each card already has a title above it, so hide the small metric label inside the card (**Style → Labels**: turn off the metric name option). If your panel has no such option, rename the metric to the same text as the title. Turn **Compact numbers on** for cards 2 and 3, so they read $280.0B and $3.0B, not $280,018,895,162. Leave Comparison off (there's no date range to compare against).

### 4.4 Map: where the prospects are (10 minutes)

1. **Insert → Geo chart** and draw it in the left ~40% of the main row (about 480 × 420 px).
2. **Setup tab:**
   - Geo dimension: `State code` (the US-XX field typed as Country subdivision (1st level) in Step 2)
   - Metric: `Institutions`
   - Filter: **none**. Don't attach the Top 250 filter here. With a fixed filter, the map would only ever show the 250 best prospects and the controls would barely change it. Viewers use the "Top 250 only" control instead.
   - Zoom area: **United States**. Google's docs note the zoom choices depend on the geo field type. Because `State code` is a 1st-level subdivision, you can choose a country.
3. **Style tab:**
   - Show title on: `Where the prospects are (use the controls to narrow)`
   - Min color `#dbeafe`, Mid color `#60a5fa`, Max color `#1e3a8a`, Dataless value `#f1f5f9`
   - Show legend: on
4. **What to expect:** with no controls set, the map shows all 5,550 institutions by state. Set **Top 250 only = true** and California leads (17), then Texas (16) and New York (13). Territories (PR, GU, VI, FM) don't appear on the US map, which is fine.
5. Optional: under **Setup → Chart interactions**, turn on **Cross-filtering**. Clicking a state then filters the table and scorecards to that state.

### 4.5 Prospect table: the call list (15 minutes)

The table has to fit next to the map (about 680 px), so it keeps only the 8 columns a caller needs. For assets and growth rates, see the optional detail table at the end of this step.

1. **Insert → Table** in the right ~60% of the main row (about 680 × 420 px).
2. **Setup → Dimension**, in this order (drag to reorder):
   1. `prospect_rank`, renamed `Rank`. Tied scores share a rank: there are only 5,476 distinct ranks for 5,550 institutions.
   2. `institution_name`, renamed `Institution`
   3. `state`, renamed `State`
   4. `Size tier`
   5. `durbin_status`, renamed `Durbin`
   6. `institution_id`, renamed `ID`. **Required:** without it, institutions with the same rank and name merge, and the table shows 5,540 rows instead of 5,550. Make it the last and narrowest column (about 60 px).
3. **Setup → Metric:**
   1. `est_card_volume_usd`, renamed `Est. card volume`
   2. `prospect_score`, renamed `Score`
4. **Setup:** Rows per page **15**. Sort `prospect_rank` **Ascending**.
5. **Style tab:**
   - **Chart title:** turn **Show title** on and type `Call list: prospects ranked by score`. Use the same font size as the map title (about 14, bold) and align it left.
   - Header: wrap text on. Row numbers off. Summary row off.
   - **Header colors:** in **Style → Table colors**, set the header background to `#1e3a8a` (navy) and the header text to `#ffffff`, both set explicitly. The theme's accent settings from 3.3 don't always reach the table header, which leaves white text on a pale background. Alternatively, use a light header `#e2e8f0` with dark text `#1f2933`.
   - `Est. card volume`: compact numbers on, 1 decimal. Any growth column: number type **Percent**, 1 decimal.
   - The footer should read **1 - 15 / 5550**. If it says 5540, the ID column is missing.
   - `Score`: column type **Bar** (or Heatmap), color `#2563eb`, 1 decimal. A bar is easier to read in a narrow column than a solid block of color.
   - **Missing data:** show `-` instead of `null`.
6. **Column widths:** in Edit mode, drag the border between column headers. Rough widths: Rank 45, Institution 220, State 55 (wide enough that "State" doesn't wrap), Size tier 100, Durbin 70, Est. card volume 90, Score 100.
7. **What to expect in the first 3 rows:**

| Rank | Institution | State | Size tier | Durbin | ID | Est. card volume | Score |
|---|---|---|---|---|---|---|---|
| 1 | Stride Bank, National Association | OK | 3. $1B-$10B | exempt | B-4091 | $16.4B | 98.7 |
| 2 | Column National Association | UT | 3. $1B-$10B | exempt | B-58224 | $1.2B | 98.2 |
| 3 | The Bancorp Bank, National Association | SD | 3. $1B-$10B | exempt | B-35444 | $5.2B | 93.0 |

   The top 3 are all exempt banks that run card programs for fintechs, which makes a good interview talking point.

**Optional detail table:** to show assets and growth too, put a second, full-width table *below* the map and the call list with: Rank, Institution, Type, Assets, Card loan growth (3y CAGR) = `card_loans_cagr_3y`, Checking growth (3y CAGR) = `checking_cagr_3y`, Score. Card loan growth is blank (`-`) for institutions without a credit card book, and that's expected.

### 4.6 Controls row (15 minutes)

Every chart on this page uses the same source, so each control filters all of them. Put the controls in one row between the subtitle and the scorecards.

**How to add any control**
1. Make sure you're in **Edit** mode. Click **Add a control** in the toolbar (next to "Add a chart"), or use the **Insert** menu. Both list Drop-down list, Slider, Input box and the rest.
2. Choose the control type. Your cursor becomes a crosshair. Click or drag on the canvas where the control should go.
3. The properties panel on the right opens on **Setup**. Check that **Data source** says `mart_prospect_score`, then set the fields below.
4. **Label:** there is no separate label box. The control shows the control field's name. To change it, hover over the field chip in Setup, click the **pencil icon** and type a new name. This only changes the name in this control.
5. **Order** sets the order of the values in the list. Sorting by the *dimension* means sorting by the control field's own values (A→Z or 1→6). Sorting by a *metric* such as Record Count puts the most common value first. If the panel only shows a metric box under Order, click it and pick the control field itself.
6. **Metric** (drop-downs only, optional): set it to `Institutions` in every drop-down. Each value in the list then shows its count, for example "3. $1B-$10B · 1,356". It changes as other controls are applied. If you'd rather have a clean list, remove the metric. Sliders don't have a metric.
7. Leave **Default selection** empty, so viewers see everything until they choose.
8. Shortcut: once the first drop-down is finished, copy and paste it (Ctrl/Cmd + C, then V) and change only the control field, order and label.

**Control 1: Size tier**
- Insert: **Drop-down list**
- Control field: `Size tier`
- Order: `Size tier`, **Ascending**. The values then read "1. Under $250M" … "6. Over $250B".
- Label: the control shows its field name, so rename the field: in **Setup**, hover over the Control field chip, click the **pencil icon** and type `Size tier`. Style: single select **off** (viewers can pick several tiers)

**Control 2: Durbin status**
- Insert: **Drop-down list**
- Control field: `durbin_status`
- Order: `durbin_status`, **Ascending** (covered, exempt)
- Label: the control shows its field name, so rename the field: in **Setup**, hover over the Control field chip, click the **pencil icon** and type `Durbin status`. Style: single select off

**Control 3: Bank or credit union**
- Insert: **Drop-down list**
- Control field: `institution_type`
- Order: `institution_type`, **Ascending** (Bank, Credit union)
- Label: the control shows its field name, so rename the field: in **Setup**, hover over the Control field chip, click the **pencil icon** and type `Bank or credit union`. Style: single select off

**Control 4: State**
- Insert: **Drop-down list**
- Control field: `state`
- Order: `state`, **Ascending** (alphabetical: AK, AL, …). That's easier to scan than sorting by count with 55 values.
- Label: the control shows its field name, so rename the field: in **Setup**, hover over the Control field chip, click the **pencil icon** and type `State`. Style: single select off, **search box on**

**Control 5: Top 250 only**
- Insert: **Drop-down list**
- Control field: `Is top 250`
- Order: `Is top 250`, **Descending**, so `true` appears first
- Label: the control shows its field name, so rename the field: in **Setup**, hover over the Control field chip, click the **pencil icon** and type `Top 250 only`. Style: **single select on**. Viewers pick `true` to see only the top 250. Leaving it empty shows everyone.

**Control 6: Prospect score**
- Insert: **Slider**
- Control field: `Score (filter)` (the aggregation-None copy from 4.1, because sliders filter on a numeric dimension)
- No Order setting is needed.
- Style: slider mode **Range**, Min **0**, Max **100**, step size **5**, show tick marks on, text (current min/max labels) on. Rename the control field to `Prospect score` with the pencil icon in Setup. Scores in the data run from 9.0 to 98.7.

**Line them up:** make all six controls the same height (about 40 px). Select them all → **Arrange → Align → Top**, then **Arrange → Distribute horizontally**.

**Test the controls (2 minutes):**
- Set **Size tier = 3. $1B-$10B**. Scorecard 1 drops to 1,356, and the map and table update.
- Clear the size tier, then set **Top 250 only = true**. Scorecard 1 shows 250. Scorecards 2–4 don't change, because they already carry the Top 250 filter.
- Drag the slider to 60–100. Only high-scoring institutions remain.
- Reset: the **Reset** button in the report header clears every control.

### 4.7 Footnote and final touches (3 minutes)

1. **Insert → Text** at the bottom of the page, size 11, color `#64748b`:
   `Card volumes are estimates: the Federal Reserve Payments Study's 2024 national debit and credit totals, allocated to each institution by its checking balances (debit) and card loans (credit). Source data: FDIC BankFind and NCUA 5300 call reports, Q4 2019 to Q2 2026.`
2. Select the components in one row at a time → **Arrange → Align → Top**, so each row lines up.
3. Click **View** and try the controls once more before you move on.

### 4.8 Make it look finished (20 minutes)

Data Studio's defaults look plain. These touches make the page read like a designed product. All of them use plain text boxes and rectangles.

**1. Section labels (yes, add them).** Small, quiet labels, not big titles. A text box above each row, size **11**, **bold**, color `#64748b`, ALL CAPS, letter spacing if your panel offers it:
- above the controls: `FILTER THE LIST`
- above the scorecards: `AT A GLANCE`
- above the map and table: `WHERE THEY ARE` (left) and `WHO TO CALL FIRST` (right). These can replace the current chart titles. Turn the chart titles off if you use them.

**2. Put the controls on a panel.** **Insert → Rectangle** behind the controls row: fill `#ffffff`, border `#e2e8f0`, radius 8. With it selected, choose **Arrange → Send to back** (or right-click → Send to back). The controls now sit on one white strip instead of floating.

**3. Give the scorecards an accent and a one-line context.**
- Add a thin navy bar at the left edge of each card: a rectangle 4 px wide, fill `#2563eb`, the full card height.
- In each card's Style: number color `#1e3a8a`, size 28, bold.
- Under each number, add a text box (size 11, `#64748b`) with context:
  - Card 1: `of 8,613 active banks and credit unions`
  - Card 2: `est. yearly debit + credit spend`
  - Card 3: `half the top 250 are smaller`
  - Card 4: `241 of the top 250 are mid-size`

**4. Add a takeaway callout** next to the scorecards or under the subtitle. Use a rectangle with fill `#eff6ff`, a 4 px `#2563eb` bar at the left, and a text box inside (size 13, `#1f2933`):
`Key takeaway: the best prospects are mid-size. 241 of the top 250 hold $1B–$10B in assets, big enough to matter and small enough to switch networks. The top 3 are exempt banks that run card programs for fintechs.`

**5. Table polish** (Style tab):
- Table colors: odd rows `#ffffff`, even rows `#f8fafc` (zebra striping), cell border `#eef2f7`.
- Row height a little larger (about 28 px) so it breathes.
- Score as a **Bar** column (`#2563eb`). A full-height heatmap block reads heavy.

**6. Map polish:**
- Shrink the map so it doesn't leave empty white space. Make it the same height as the table.
- Background `#ffffff`, border `#e2e8f0`, radius 8, the same as the cards.

**7. Spacing:** keep a 20 px gap between every block, the same as your grid. Select each row → **Arrange → Align → Top**, then **Distribute horizontally**.

**8. Check in View mode.** Everything should sit on the light gray page as white rounded cards, with navy used only for emphasis: header, numbers, table header and score bars.

## Step 5. Page 2, Segments (60 minutes)

**The page's message:** on economics alone, the biggest banks win. But they hold the volume and almost never switch networks. Mid-size institutions ($1B–$10B) score best once reachability counts, and their card books are growing fastest.

**Layout (1200 px wide):**

```
┌──────────────────────── header bar (report-level) ────────────────────────┐
│ subtitle                                                                    │
│ [Bank or credit union ▾]   ← filters charts A, B, C                         │
│ SCORE BY SIZE                       WHERE THE VOLUME SITS                   │
│ [ Chart A: column, ~580 px ]        [ Chart B: stacked bar, ~580 px ]       │
│ SEGMENT DETAIL                                                              │
│ [ Chart C: table, full width ]                                              │
│ GROWTH OVER TIME                                                            │
│ [Bank or credit union ▾] [ Chart D: time series, full width ]               │
│ takeaway callout · footer (report-level)                                    │
└─────────────────────────────────────────────────────────────────────────────┘
```

Section labels (the CAPS text above each chart) use the same style as page 1: size 11, bold, `#64748b`, transparent background. Charts sit on white rounded cards: background `#ffffff`, border `#e2e8f0`, radius 8. Turn on **Show title** in each chart's Style tab and use the titles below (size 14, bold, `#1f2933`, left-aligned).

### 5.1 Page control for charts A–C (3 minutes)

1. **Add a control → Drop-down list**, placed under the subtitle.
2. Setup: Data source **`mart_prospect_score`**. Control field `institution_type`. Metric `Institutions`. Order `institution_type` Ascending.
3. Label: the control shows its field name, so rename the field: in **Setup**, hover over the Control field chip, click the **pencil icon** and type `Bank or credit union`. Style: single select off.

Charts A, B and C use the same source, so this one control filters all three. Chart D gets its own control in 5.5.

### 5.2 Chart A: score by size tier (10 minutes)

1. **Add a chart → Column chart** (the plain one, not stacked), about 580 × 320 px, top left.
2. **Setup:**
   - Data source `mart_prospect_score`
   - Dimension `Size tier`
   - Metrics, in this order: `prospect_score`, renamed `Prospect score (with reachability)`, aggregation Average; then `economic_score`, renamed `Economic score only`, aggregation Average
   - Sort: `Size tier` **Ascending**
3. **Style:**
   - Title: **`Mid-size wins once reachability counts`**
   - Series 1 color `#2563eb`, series 2 color `#93c5fd`
   - Show data labels on, 0 decimals
   - Optional: Style → **Left Y-axis** → Axis min 0, Axis max 100 (skip it if the fields aren't there)
   - Legend: top
4. **Expect:**

| Size tier | Prospect score | Economic score |
|---|---|---|
| 1. Under $250M | 31 | 34 |
| 2. $250M-$1B | 48 | 46 |
| 3. $1B-$10B | **69** | 61 |
| 4. $10B-$50B | 65 | 67 |
| 5. $50B-$250B | 63 | 72 |
| 6. Over $250B | 59 | **73** |

   The light bars rise all the way to the biggest banks. The dark bars peak at $1B–$10B. That gap is the whole argument of the project.

### 5.3 Chart B: where the volume sits (10 minutes)

1. **Add a chart → Stacked bar chart** (horizontal bars), about 580 × 320 px, top right.
2. **Setup:**
   - Data source `mart_prospect_score`
   - Dimension `Size tier`
   - Breakdown dimension `durbin_status`
   - Metric `est_card_volume_usd` (Sum), renamed `Est. card volume`
   - Sort `Size tier` Ascending
3. **Style:**
   - Title: **`Most card volume sits with 18 giant banks, and they rarely switch networks`**
   - Colors: covered `#1e3a8a`, exempt `#93c5fd`. If you set up the dimension color map in 3.3, this happens automatically.
   - Compact numbers on, data labels off. Legend: top.
4. **Expect:** the "6. Over $250B" bar (all covered) is about $6.9T, far longer than everything else. "3. $1B-$10B" is about $735B, mostly exempt. That contrast is the point: the volume is concentrated in a few banks that are hard to win.

### 5.4 Chart C: segment detail table (10 minutes)

1. **Add a chart → Table**, full width, about 1160 × 260 px.
2. **Setup:**
   - Data source `mart_prospect_score`
   - Dimensions: `Size tier`, then `institution_type` renamed `Type`
   - Metrics, in this order:
     1. `Institutions`
     2. `prospect_score`, Average, renamed `Avg prospect score`
     3. `card_loans_cagr_3y`, Average, renamed `Card loan growth (3y CAGR)`
     4. `checking_cagr_3y`, Average, renamed `Checking growth (3y CAGR)`
     5. `est_card_volume_usd`, Sum, renamed `Est. card volume`
     6. A new chart calculated field: click **Add metric → Add calculated field**, name `In top 250`, formula `SUM(CASE WHEN prospect_rank <= 250 THEN 1 ELSE 0 END)`
   - Sort: `Size tier` Ascending, secondary `Type` Ascending. Rows per page 20.
3. **Style:**
   - Title: **`Segment detail: the $1B–$10B tier holds 241 of the top 250`**
   - Header background `#1e3a8a`, header text `#ffffff`. Zebra rows `#ffffff` / `#f8fafc`.
   - Both growth columns: Percent, 1 decimal. Est. card volume: compact numbers. Avg prospect score: 1 decimal, column type **Bar** `#2563eb`. In top 250: **Heatmap** `#2563eb`.
   - Missing data: `-`
4. **Expect, for example:** 3. $1B-$10B / Credit union: 454 institutions, score 74.0, card loan growth 7.8%, **156** in the top 250. 3. $1B-$10B / Bank: 902 institutions, **85** in the top 250. Credit unions in that tier punch above their weight.

### 5.5 Chart D: card loans over time (15 minutes)

`mart_segment_quarter_trend` has no `tier_order`, so first give it a sortable tier name, and keep the giant banks out of this chart. At $877B they would flatten every other line.

**a) Add a calculated field to the trend source.** Go to Resource → Manage added data sources → `mart_segment_quarter_trend` → Edit → Add a field:
- Name: `Size tier`
- Formula:
  ```
  CASE size_tier
    WHEN "Under $250M"  THEN "1. Under $250M"
    WHEN "$250M-$1B"    THEN "2. $250M-$1B"
    WHEN "$1B-$10B"     THEN "3. $1B-$10B"
    WHEN "$10B-$50B"    THEN "4. $10B-$50B"
    WHEN "$50B-$250B"   THEN "5. $50B-$250B"
    ELSE "6. Over $250B"
  END
  ```
- Type: Text. Save.

**b) Create the filter.** Resource → Manage filters → Add a filter:
- Name `Reachable tiers (trend)`, data source `mart_segment_quarter_trend`
- **Include** · `Size tier` · **In** · `2. $250M-$1B`, `3. $1B-$10B`, `4. $10B-$50B`

**c) Build the chart.**
1. **Add a chart → Time series chart**, full width, about 960 × 320 px. Leave 200 px on the left for the control.
2. **Setup:**
   - Data source `mart_segment_quarter_trend`
   - Dimension `quarter_end`. Click the calendar icon on the field chip and set granularity to **Year Quarter**.
   - Breakdown dimension `Size tier`
   - Metric `card_loans_usd` (Sum), renamed `Card loans outstanding`
   - Filter: **Add filter → Create filter**: name `Reachable tiers (trend)`, data source `mart_segment_quarter_trend`, **Include** · `Size tier` · **RegExp Match** · `^[234]\.` → Save. Filters only show up for charts on their own data source.
   - Date range: Auto. The data runs from Q4 2019 to Q2 2026, 27 quarters.
   - Sort: a time series always runs left to right by date, so it has no main sort setting. Only **Breakdown dimension sort** appears: set it to `Size tier`, **Ascending**, so the legend reads 2., 3., 4.
3. **Style:**
   - Title: **`Card loans in the reachable tiers: mid-size grew fastest (+26% since 2019)`**
   - Line colors: 2. `#93c5fd`, 3. `#2563eb` with line weight 3 (the hero line), 4. `#1e3a8a`
   - Show points off. Compact numbers on the Y-axis. Legend: top.
4. **Expect, Q4 2019 → Q2 2026:**

| Tier | Q4 2019 | Q2 2026 | Change |
|---|---|---|---|
| 2. $250M-$1B | $6.3B | $7.0B | +11% |
| 3. $1B-$10B | $40.9B | $51.5B | **+26%** |
| 4. $10B-$50B | $63.8B | $72.3B | +13% |

**d) The chart's own control.**
1. **Add a control → Drop-down list**, to the left of the chart.
2. Setup: Data source **`mart_segment_quarter_trend`** (not `mart_prospect_score`, or it won't filter this chart). Control field `institution_type`. Metric: none. Order `institution_type` Ascending.
3. Label: the control shows its field name, so rename the field: in **Setup**, hover over the Control field chip, click the **pencil icon** and type `Bank or credit union`. Style: single select off.
4. Select the control and the chart → **Arrange → Group** so they move together.
5. **Test:** pick "Credit union". The 3. line becomes $23.0B → $29.4B (+28%), meaning mid-size credit unions grew even faster. Charts A–C don't change, which is expected because they use a different source.

### 5.6 Takeaway callout (3 minutes)

A rectangle with fill `#eff6ff` and a 4 px `#2563eb` bar on the left, with a text box inside (size 13, `#1f2933`):

`Takeaway: the 18 banks over $250B hold most of the volume but score lower on reachability. The $1B–$10B tier scores highest, holds 241 of the top 250 prospects, and grew card loans 26% since 2019. Start the sales push there, led by mid-size credit unions.`

## Step 6. Page 3, Pricing scenario explorer (75 minutes)

**The page's message:** covered issuers (over $10B, under the Durbin cap) respond to network incentives, and the court case changes how many say yes. Exempt issuers barely move unless the network lifts their interchange more (the Aggressive offer adds 2¢ per debit transaction). Viewers pick a regulatory outcome and an offer, and see how many deals work for both sides.

**Before you start:** the drill table uses a different table, so it gets its own drop-downs in 6.7.

**Make the page taller:** Page → Current page settings → Style → Canvas size → Custom, **1200 × 1500**.

**Layout:**

```
┌──────────────────────── header bar (report-level) ────────────────────────┐
│ subtitle                                                                    │
│ ┌ light blue panel ─────────────────────────────────────────────────────┐   │
│ │ [Regulatory outcome ▾] [Deal offer ▾]      takeaway callout           │   │  group 1
│ │ [KPI 1] [KPI 2] [KPI 3] [KPI 4] [KPI 5] [KPI 6]                        │   │  group 1
│ └───────────────────────────────────────────────────────────────────────┘   │
│ WHO SAYS YES                          ALL 9 SCENARIOS AT ONCE               │
│ [ Chart: covered vs exempt, ~460 ]    [ Pivot heatmap, ~700 ] (NOT grouped) │
│ DEAL-BY-DEAL DETAIL                                                         │
│ [ Drill table, full width ]                                    group 1      │
│ disclaimer · footer                                                         │
└─────────────────────────────────────────────────────────────────────────────┘
```

Styling matches pages 1 and 2: section labels 11 px bold `#64748b` caps; white cards with border `#e2e8f0` and radius 8; chart titles on (Style → Show title), 14 px bold `#1f2933`.

### 6.1 Page filters: reachable prospects only (5 minutes)

The page covers tiers 2–4 ($250M to $50B, 3,849 institutions). Filters belong to one data source, so you need two.

1. **Page → Current page settings** → the **Setup** tab on the right → **Filters → Add filter → Create filter**.
2. Filter 1:
   - Name `Reachable (summary)`, data source `mart_scenario_summary`
   - **Include** · `tier_order` · **Greater than or equal to (≥)** · `2`
   - Click **AND**, then **Include** · `tier_order` · **Less than or equal to (≤)** · `4`
   - **Save**
3. Repeat for Filter 2: name `Reachable (deals)`, data source `mart_deal_scenarios`, same two conditions.
4. Check that both filters are listed under the page's Filters. They apply to every chart on this page that uses those sources, including the pivot.
5. Add a small note under the subtitle (11 px, `#64748b`): `Reachable prospects only: $250M to $50B in assets (3,849 institutions).`

### 6.2 Scenario controls (10 minutes)

**Control 1: Regulatory outcome**
1. **Add a control → Drop-down list**, inside the top-left of the panel.
2. Setup:
   - Data source `mart_scenario_summary`
   - Control field `regulatory_scenario`. Rename it with the pencil icon to `Regulatory outcome`.
   - Metric: none (each outcome covers the same institutions, so a count adds nothing)
   - Order `regulatory_scenario`, Ascending (Cap cut, Cap stays, Cap struck down)
   - **Default selection:** `Cap stays (21c + 5bp)`. Type it exactly, including the spaces and brackets.
3. Style: **Single select on**. Turn off "Include 'Select all' option" if you see it.

**Control 2: Deal offer**
1. **Add a control → Drop-down list**, next to control 1.
2. Setup: data source `mart_scenario_summary`, control field `deal_offer` renamed `Deal offer`, **Metric: none**, default selection `Standard`.
   - **Order:** sorting by `deal_offer` Ascending gives alphabetical order (Aggressive, Lean, Standard), which works but reads oddly. For Lean → Standard → Aggressive, add a calculated field to `mart_scenario_summary` named `Offer order` with the formula `CASE deal_offer WHEN "Lean" THEN 1 WHEN "Standard" THEN 2 ELSE 3 END`. Then set Order to `Offer order`, aggregation **Max**, **Ascending**.
3. Style: single select on.

What the values mean (put this in a small 11 px note under the controls):
`Lean / Standard / Aggressive = network incentive of 2 / 4 / 6 bps of card volume. For exempt issuers, the network also adds 0 / 1 / 2¢ per debit transaction to interchange.`

### 6.3 KPI row: six scorecards (15 minutes)

All six: **Add a chart → Scorecard**, data source `mart_scenario_summary`, number size 24, number color `#1e3a8a`, metric name hidden, with a title text box above each one. Use the same accent bar as page 1 if you added it.

| # | Title above the card | Metric | Style | Expect (defaults) |
|---|---|---|---|---|
| 1 | Reachable prospects | `institutions` (Sum) | 0 decimals | **3,849** |
| 2 | Deals that work for both sides | `deals_that_work` (Sum) | 0 decimals | **534** |
| 3 | Share that work | `Share that work` | Percent, 1 decimal | **13.9%** |
| 4 | Network margin, working deals ($M/yr) | `Network margin ($M)` | 0 decimals | **298** |
| 5 | Incentive as % of interchange | `Incentive % of interchange` | Percent, 1 decimal | **3.0%** |
| 6 | Issuer revenue lift | `Issuer revenue lift` | Percent, 1 decimal | **2.0%** |

`Share that work`, `Incentive % of interchange`, `Issuer revenue lift` and `Network margin ($M)` are the calculated fields from Step 2. If they're missing, add them to `mart_scenario_summary` first.

**Test:** switch Regulatory outcome to `Cap cut to 14.4c + 4bp`. Deals that work rises, and share that work goes up. Switch the offer to `Lean`. Almost nothing works.

### 6.4 Chart: who says yes (10 minutes)

1. **Add a chart → Column chart**, about 460 × 320 px, left side of the middle row.
2. Setup:
   - Data source `mart_scenario_summary`
   - Dimension `durbin_status`, renamed `Durbin status`
   - Metric `Share that work`
   - Sort `durbin_status` Ascending
3. Style:
   - Title: **`Covered issuers buy incentives; exempt issuers only move for interchange`**
   - Bar color `#2563eb`. Data labels on, Percent, 1 decimal. Optional: in Style, scroll to the **Left Y-axis** section and set Axis min 0, Axis max 1 (100%). If your panel has no such fields, skip it, since the data labels carry the numbers.
4. **Expect at defaults:** covered **50.8%**, exempt **12.0%**.

| Switch to… | Covered | Exempt |
|---|---|---|
| Cap cut to 14.4c + 4bp (Standard) | 55.6% | 12.0% |
| Cap struck down (Standard) | 40.1% | 12.0% |
| Aggressive (cap stays) | 66.8% | **46.2%** |
| Lean (cap stays) | 9.6% | 0.0% |

The exempt bar ignores the court case and only jumps with the Aggressive offer. That's the key insight on this page.

### 6.5 Pivot heatmap: all 9 scenarios at once (10 minutes)

This chart must ignore the two drop-downs so it always shows the full grid.

1. **Add a chart → Pivot table with heatmap**, about 700 × 320 px, right side of the middle row.
2. Setup:
   - Data source `mart_scenario_summary`
   - Row dimensions: `durbin_status` (renamed `Durbin`), then `deal_offer` (renamed `Offer`)
   - Column dimension: `regulatory_scenario` (renamed `Regulatory outcome`)
   - Metric: `Share that work`
   - Totals off (Style → turn off row and column grand totals)
3. Style:
   - Title: **`All 9 scenarios: share of reachable deals that work`**
   - Heatmap color `#2563eb`. Percent, 1 decimal. Header background `#1e3a8a`, header text white.
4. **Expect.** Columns sort alphabetically: Cap cut | Cap stays | Cap struck down.

| Durbin · Offer | Cap cut | Cap stays | Cap struck down |
|---|---|---|---|
| covered · Aggressive | 69.5% | 66.8% | 63.1% |
| covered · Lean | 23.0% | 9.6% | 0.0% |
| covered · Standard | 55.6% | 50.8% | 40.1% |
| exempt · Aggressive | 46.2% | 46.2% | 46.2% |
| exempt · Lean | 0.0% | 0.0% | 0.0% |
| exempt · Standard | 12.0% | 12.0% | 12.0% |

   If the pivot shows only one column, the drop-downs are still reaching it. Do 6.7 step 1 (grouping).

### 6.6 Drill table: deal by deal (15 minutes)

1. **Add a chart → Table**, full width (about 1160 × 380 px).
2. Setup:
   - Data source `mart_deal_scenarios`
   - Dimensions:
     1. `prospect_rank`, renamed `Rank`
     2. `institution_name`, renamed `Institution`
     3. `state`, renamed `State`
     4. `durbin_status`, renamed `Durbin`
     5. `deal_works_for_both`, renamed `Works for both?`
     6. `institution_id`, renamed `ID` (needed so tied ranks don't merge)
   - Metrics:
     1. `issuer_interchange_usd`, renamed `Issuer interchange`
     2. `network_incentive_usd`, renamed `Network incentive`
     3. `issuer_net_gain_usd`, renamed `Issuer net gain`
     4. `network_margin_usd`, renamed `Network margin`
     5. `issuer_revenue_lift_pct`, renamed `Issuer lift`. Set its aggregation to **Max** in this chart: each row is one deal, so Max shows that deal's own value.
   - Rows per page 15. Sort `prospect_rank` Ascending.
3. Style:
   - Title: **`Deal by deal: a deal works only when the issuer's lift clears a 3% switching hurdle`**
   - Header background `#1e3a8a`, text white. Zebra rows.
   - Money columns: compact numbers, 1 decimal. `Issuer lift`: Percent, 1 decimal.
   - **Conditional formatting** (Style → Conditional formatting → Add): Color type Single color · Format rule `Works for both?` **Is equal to** `true` · font color `#15803d`, bold · Apply to: **Entire row** if offered, otherwise just that column.
4. **Expect at defaults:** 3,849 rows. The first rows:

| Rank | Institution | Durbin | Works? | Issuer net gain | Network margin | Issuer lift |
|---|---|---|---|---|---|---|
| 1 | Stride Bank, National Association | exempt | false | $7.0M | $9.6M | 2.3% |
| 2 | Column National Association | exempt | false | $0.4M | $0.7M | 2.1% |
| 3 | The Bancorp Bank, National Association | exempt | **true** | $2.8M | $2.7M | 3.8% |

   Interview point: Stride gains $7M a year but still says no, because a 2.3% lift isn't worth the risk and effort of switching networks.

### 6.7 Wire the controls to the right charts (10 minutes)

The drill table uses a different table (`mart_deal_scenarios`). The most reliable setup gives it its own pair of drop-downs and uses two groups. (The Step 1.6 ID override can make one pair drive both tables, but it often doesn't take effect.)

1. **Second pair of drop-downs:** copy both scenario drop-downs and paste the copies just above the drill table. On each copy, change **Data source** to `mart_deal_scenarios`, then re-pick the control field (`regulatory_scenario` / `deal_offer`). Rename them with the pencil icon, set the same default selections, and keep single select on.
2. **Group 1:** the original two drop-downs + the six scorecards + the "who says yes" chart → **Arrange → Group**.
3. **Group 2:** the two new drop-downs + the drill table → **Arrange → Group**.
4. **Leave the pivot out of both groups.** Google's docs: a grouped control only affects the charts in its group, so the pivot keeps all 9 scenarios. A component can belong to only one group, so if something is already grouped, use **Arrange → Ungroup** first.
5. **Test:** the top drop-downs move the scorecards and the bar chart, and the pivot stays the same. The table's drop-downs move the drill table (Aggressive shows many more `true` rows).

### 6.8 Takeaway and disclaimer (5 minutes)

**Takeaway callout** (in the panel, right of the controls; fill `#eff6ff`, 4 px `#2563eb` left bar, 13 px text):
`Takeaway: at the Standard offer, about half of covered issuers say yes, and a Durbin cut helps (56%). Exempt issuers stay at 12% whatever the court decides, unless the network also raises their interchange (46% with Aggressive). Price the two groups differently.`

**Disclaimer** (bottom of the page, 11 px, `#64748b`, bold):
`Network fees, incentives, migration costs and the 3% switching hurdle are labeled assumptions (dbt seed files in the repo). Card volumes are estimates. This compares options. It is not a contract forecast.`

## Step 7. Page 4, Program health (25 minutes)

This page is mainly a KPI design, because the real metrics need a network's own transaction data.

1. **KPI table.** A Data Studio text box can't show a table. Pasted Markdown turns into plain text. Build it from a Google Sheet instead:
   - Create a new Google Sheet named `Program health KPIs`. Click cell A1 and paste the contents of [`program-health-kpis.tsv`](program-health-kpis.tsv) (in this folder). Tab-separated text splits into columns automatically.
   - In Data Studio: **Add data → Google Sheets → Program health KPIs → Sheet1 → Add**.
   - **Add a chart → Table**: dimensions `KPI`, `Formula`, `Warning sign`; no metric (remove Record Count if it's added); sort `Order` Ascending; row numbers off; header `#1e3a8a`, white text; wrap text on.
   - Title: `How we'll know a signed issuer's program is healthy`.

   The KPIs, for reference:

| KPI | Formula | Warning sign |
|---|---|---|
| Active card rate | cards with ≥1 purchase in 90 days / cards issued | below 60% after month 6 |
| Spend per active card | monthly purchase value / active cards | flat or falling vs before migration |
| Volume retention | monthly volume after migration / baseline | below 95% at month 3 |
| Approval rate | approved / attempted authorizations | below the issuer's previous network |
| Fraud loss rate | fraud losses / purchase value × 10,000 (bps) | above network average |
| Incentive payback | cumulative network margin / incentives paid | below 1.0 at the deal's midpoint |

2. **Example chart: one credit union over time.** Build it straight on `fct_institution_quarter`. A blend isn't needed, and blends often come up empty because of date-range settings.
   - **Add a chart → Time series chart**, about 760 × 320 px.
   - Data source `fct_institution_quarter`.
   - Dimension `quarter_end`, granularity **Year Quarter** (calendar icon on the chip).
   - Metric 1: `card_loans_usd` (Sum), renamed `Card loans`.
   - Metric 2: **Add metric → Add calculated field**, name `Card loans per account`, formula `SUM(card_loans_usd) / SUM(card_accounts)`, type Currency.
   - **Filter → Add filter → Create filter**: name `Frankenmuth CU`, data source `fct_institution_quarter`, **Include** · `institution_id` · **Equal to (=)** · `C-61755` → Save.
   - **Default date range: Custom**, from **Dec 1, 2019** to **Jun 30, 2026**. If it's left on Auto, the report's date range (often the last 28 days) can hide all the data, because the data ends in June 2026.
   - Style: series 2 on the **Right** axis (Style → Series #2 → Axis: Right). Line colors `#2563eb` and `#1e3a8a`. Compact numbers.
   - Title: `Example: Frankenmuth Credit Union (MI, prospect #9), card program over time`
   - **Expect:** card loans $52.5M (Q4 2019) → $86.3M (Q2 2026). Loans per account stay about flat, $3,452 → $3,556. In other words, growth came from more card accounts (15,211 → 24,283), not bigger balances. That's exactly the "active card" signal the KPI table tracks.
3. `card_accounts` comes from the NCUA call report, so this example only works for credit unions. To show a different one, change the ID in the filter (credit union IDs start with `C-`).

## Step 8. Check and share (15 minutes)

1. Click **View** and go through every page and control. Compare against the expected numbers above.
2. **Share → Manage access → General access → Anyone with the link → Viewer.**
3. Copy the link and put it in `DASHBOARD_URL` in `site/build_page.py` so the case-study page links to it.
4. Optional: **File → Download → PDF** for a static copy.

**Cost:** each view runs small BigQuery queries (the biggest table is about 50,000 rows, a few MB). With 12-hour caching you stay far inside the free 1 TiB per month.

---

## Troubleshooting

| Problem | Cause and fix |
|---|---|
| A drop-down doesn't change a chart on another table | Different BigQuery sources have different field IDs. Use the Step 1.6 override, or add a separate control for that source. |
| A drop-down changes a chart it shouldn't | Group the control with only the charts it should affect (Arrange → Group). |
| Size tiers out of order | Use the `Size tier` calculated field, not `size_tier`. |
| A ratio looks wrong or negative | You're averaging a pre-computed ratio. Use the `SUM/SUM` calculated field. |
| Percent shows 0.03 | Set the field's type to Percent. |
| Map is blank | Use `State code` (US-CA form) typed as Country subdivision (1st level). |
| Override broke a chart | Re-select the field in that chart (Google's documented side effect). |
| Viewers see "no access" | Data credentials must be Owner's credentials. |

## Interview talking points

- "Page 1 is the call list: 5,550 institutions ranked by a transparent score, filterable by segment and state."
- "Page 3 is a pricing explorer. Pick a Durbin outcome and an offer, and you see how many deals work for both sides. Covered issuers respond to incentives and to regulation. Exempt issuers only move for higher interchange."
- "I compute every ratio as sum over sum. Averaging per-segment ratios here flips covered issuers' revenue lift from +2.5% to −2.6%."
- "Assumptions live in dbt seed files, so a pricing change is one `dbt build` away from the dashboard."
