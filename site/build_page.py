"""
site/build_page.py
------------------
Builds the case-study page (_site/index.html) from the committed results in outputs/.
Every number on the page is read from those files, so the page never drifts from the
analysis. Run after src/05_analysis.py (or straight from the committed outputs):

    python site/build_page.py
"""
import html
import json
import shutil
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "_site"
TBL = ROOT / "outputs" / "tables"
SITE_URL = "https://vaishnavshubh.github.io/card-issuer-prospecting/"
REPO = "https://github.com/vaishnavshubh/card-issuer-prospecting"
DASHBOARD_URL = "https://datastudio.google.com/reporting/3641876d-a56b-4fb7-b1eb-3eab1520eca4"   # Data Studio (formerly Looker Studio) report
OUT.mkdir(exist_ok=True)

profile = json.loads((ROOT / "site" / "profile.json").read_text())
css = (ROOT / "site" / "_base.css").read_text()
R = json.loads((ROOT / "outputs" / "results.json").read_text())
h1 = pd.read_csv(TBL / "h1_size_tiers.csv").set_index("size_tier")
h2 = pd.read_csv(TBL / "h2_scenarios_by_durbin.csv")
top = pd.read_csv(TBL / "top_250_prospects.csv")
oat = pd.read_csv(TBL / "weight_sensitivity_drop_one.csv").set_index("dropped_component")
esc = lambda s: html.escape(str(s), quote=True)


def f(x, d=1):
    return f"{x:,.{d}f}"


def pct(x, d=0):
    return f"{x * 100:.{d}f}%"


def share(durbin, offer, reg):
    r = h2[(h2.durbin_status == durbin) & (h2.deal_offer == offer) & (h2.regulatory_scenario == reg)]
    return float(r.share_that_work.iloc[0])


U, T250, S, H1, H3 = R["universe"], R["top250"], R["sensitivity"], R["h1"], R["h3"]
STAY, CUT, STRUCK = "Cap stays (21c + 5bp)", "Cap cut to 14.4c + 4bp", "Cap struck down"
mid_top = int(h1.loc["$1B-$10B", "top_250"])

# ---------- page parts ----------
stations = [
    ("s1", "Collect", "FDIC, NCUA and Federal Reserve files"),
    ("s2", "Load", "Raw text tables in BigQuery and DuckDB"),
    ("s3", "Model", "dbt staging, intermediate and marts"),
    ("s4", "Score", "Five-part prospect score"),
    ("s5", "Price", "9 deal scenarios per prospect"),
    ("s6", "Stress-test", "1,000 random weightings, clustering"),
    ("s7", "Recommend", "Looker Studio, pitch, monitoring"),
]
stations_html = "".join(
    f'<a class="st mine" href="#{a}"><i>{i}</i><b>{b}</b><span>{s}</span></a>'
    for i, (a, b, s) in enumerate(stations, 1))

nav = [("summary", "30 seconds"), ("problem", "Problem"), ("how", "How it works"),
       ("arch", "Architecture"), ("findings", "Findings"), ("sure", "How sure"),
       ("leader", "For a leader"), ("impact", "Results"), ("learned", "Skills")]
nav_html = "".join(f'<a href="#{a}">{b}</a>' for a, b in nav)

phases = [
    ("s1", "Collect", "Public data only",
     "Quarterly bank financials from the FDIC BankFind API, NCUA 5300 call reports for credit unions, the Federal Reserve's "
     "Regulation II exemption list and interchange averages, and national card volumes from the Fed Payments Study. "
     "December 2019 to June 2026, all scripted.",
     "Python · requests · FDIC API"),
    ("s2", "Load", "Same raw tables in two warehouses",
     "Every file lands as text in a <code>raw</code> schema: BigQuery through one Cloud Shell script, DuckDB for local "
     "testing. Type casting happens in dbt, so both warehouses see identical inputs.",
     "BigQuery · DuckDB · bq CLI"),
    ("s3", "Model", "Banks and credit unions in one schema",
     f"dbt staging models rename and cast each source; an intermediate model aligns FDIC and NCUA fields (card loans, unused "
     f"lines, charge-offs, checking balances) into one row per institution per quarter. Marts add Durbin status, growth and "
     f"volume estimates for {f(U['active_institutions'], 0)} active institutions. dbt tests guard keys, values and assumptions.",
     "dbt Core · SQL · seeds · tests"),
    ("s4", "Score", "Transparent weights",
     "Scale, growth, reachability, card engagement and credit quality, each a percentile rank, combined with weights stored "
     f"in a seed file anyone can edit. {f(U['scored'], 0)} institutions with at least $100M in assets are ranked.",
     "SQL window functions"),
    ("s5", "Price", "Deal economics for both sides",
     "For each prospect: issuer interchange, network incentive, migration cost and network margin under three Durbin outcomes "
     "(cap stays, cut, struck down) and three offers. A deal works when the issuer's revenue lift clears a 3% hurdle and "
     "the network still earns a margin.",
     "dbt seeds · scenario grid"),
    ("s6", "Stress-test", "Try to break the ranking",
     "1,000 random weight vectors around the chosen weights, a drop-one-component test, and k-means clustering as an "
     "independent check on the rules-based segments.",
     "numpy · scipy · scikit-learn"),
    ("s7", "Recommend", "From ranking to a sales motion",
     "A Looker Studio dashboard on the BigQuery marts, a pitch one-pager for the top segment, program-health KPIs for signed "
     "issuers, and this page, rebuilt by GitHub Actions from the committed results.",
     "Looker Studio · GitHub Actions"),
]
phases_html = "".join(
    f'<div class="phase" id="{a}"><div><div class="k">Stage {i}</div><h3>{b}</h3></div>'
    f'<div><p><b>{k}.</b> {p}</p></div><div><div class="tech"><b>Tools:</b> {t}</div></div></div>'
    for i, (a, b, k, p, t) in enumerate(phases, 1))

lanes = [
    ("Sources", [("FDIC BankFind API", "bank financials, quarterly"), ("NCUA 5300 call reports", "credit unions, quarterly"),
                 ("Fed Regulation II", "exemption list + interchange"), ("Fed Payments Study", "national card volumes")]),
    ("Ingest", [("Python scripts", "reproducible, raw data gitignored"), ("Cloud Shell + bq", "one-command BigQuery load")]),
    ("Transform", [("dbt staging", "cast and rename"), ("dbt intermediate", "banks + CUs unified"),
                   ("dbt marts", "scores, segments, scenarios"), ("dbt seeds + tests", "editable assumptions, 15 tests")]),
    ("Analyze", [("Hypothesis tests", "H1-H3"), ("Weight sensitivity", "1,000 draws"), ("k-means check", "vs size tiers")]),
    ("Publish", [("Looker Studio", "reads BigQuery marts"), ("GitHub Pages", "this case study"), ("Docs", "methodology, spec, pitch")]),
]
lanes_html = "".join(
    f'<div class="lane"><h4>{h}</h4>' + "".join(f'<div class="box mine"><b>{b}</b><span>{s}</span></div>' for b, s in bs) + "</div>"
    for h, bs in lanes)

why = [
    ("dbt on BigQuery", "Version-controlled SQL with tests and lineage, on a warehouse that costs nothing at this size (about 22 MB of raw data). The same models run on DuckDB for local tests."),
    ("Assumptions as seed files", "Network fees and incentives are not public. Putting every assumption in a CSV makes it visible, labeled and changeable without touching SQL."),
    ("Percentile-rank scoring", "Ranks are robust to the extreme values in bank data (a few giants hold most of the volume) and every component reads the same way: 0 worst, 1 best."),
    ("An economic score without reachability", "The size-based reachability weight could make H1 true by construction, so H1 is also tested on a score that leaves it out."),
    ("No key file for BigQuery", "Cloud Shell signs in as the user, so no service-account key ever exists, and nothing personal goes in the public repo."),
]
why_html = "".join(f'<tr><td data-l="Choice"><b>{a}</b></td><td data-l="Reason">{b}</td></tr>' for a, b in why)

top_rows = "".join(
    f'<tr><td class="n" data-l="Rank">{int(r.prospect_rank)}</td><td data-l="Institution">{esc(r.institution_name)}</td>'
    f'<td data-l="Type">{r.institution_type}</td><td data-l="State">{r.state}</td>'
    f'<td class="n" data-l="Assets">${r.total_assets_usd / 1e9:.1f}B</td><td class="n" data-l="Score">{r.prospect_score:.1f}</td></tr>'
    for r in top.head(10).itertuples())

tier_rows = "".join(
    f'<tr><td data-l="Size tier">{t}</td><td class="n" data-l="Institutions">{int(r.institutions):,}</td>'
    f'<td class="n" data-l="Card-loan growth">{pct(r.median_card_loans_cagr_3y, 1)}</td>'
    f'<td class="n" data-l="Economic score">{r.median_economic_score:.0f}</td>'
    f'<td class="n" data-l="Prospect score">{r.median_prospect_score:.0f}</td><td class="n" data-l="In top 250">{int(r.top_250)}</td></tr>'
    for t, r in h1.iterrows())

rob = [("1,000 random weightings around the chosen weights",
        f"Median {pct(S['median_top100_overlap'])} of the top 100 stay in the top 100 (10th percentile {pct(S['p10_top100_overlap'])}); "
        f"rank correlation {S['median_spearman']:.2f}"),
       ("Drop the engagement component", f"Top-100 overlap falls to {pct(oat.loc['engagement', 'top100_overlap'])}: the most influential choice"),
       ("Drop the reachability component", f"Top-100 overlap {pct(oat.loc['reachability', 'top100_overlap'])}; mid-size institutions still lead"),
       ("k-means clustering (k = 6) vs rules-based tiers",
        f"Adjusted Rand index {R['clustering']['adjusted_rand_vs_size_tier']:.2f}: clusters mostly follow size, with separate fast-growth and card-heavy groups"),
       ("Scenario A fees vs Fed's published 2024 averages", "A dbt test fails the build if the seed drifts from the Fed file")]
rob_html = "".join(f'<tr><td data-l="Check">{a}</td><td data-l="Result">{b}</td></tr>' for a, b in rob)

feat = [
    ("Start with 900 names, not 8,600", '"Where do we focus?"', f"About {R['h3']['institutions_for_80pct']:,} institutions hold 80% of the reachable card volume. Build the first sales list from the top of the score, mostly $1B-$10B banks and credit unions."),
    ("Pitch exempt issuers on interchange", '"What will win them?"', f"Exempt issuers already earn about 51¢ per debit transaction. A 2bp incentive moves none of them in the model; an offer with +2¢ interchange works for {pct(share('exempt', 'Aggressive', STAY))}."),
    ("Pitch covered issuers on incentives", '"And the big ones?"', f"Covered issuers earn about 23¢. A standard 4bp offer works for {pct(share('covered', 'Standard', STAY))} of them today and {pct(share('covered', 'Standard', CUT))} if the Fed cuts the cap."),
    ("Prepare for the Durbin ruling", '"What could change?"', f"If courts strike the cap, covered issuers earn more and the same offer works for only {pct(share('covered', 'Standard', STRUCK))}. Keep scenario terms ready for all three outcomes."),
    ("Sell sponsor banks through fintechs", '"Who decides?"', "Several top-ranked banks sponsor fintech card programs. Their network choice is made with the fintech partner, so the pitch goes to both."),
    ("Track program health after signing", '"How will we know?"', "Active-card rate, spend per active card, volume retention vs the pre-migration baseline, approval and fraud rates, and incentive payback."),
]
feat_html = "".join(f'<div class="card"><h4>{h}</h4><div class="q">{q}</div><p>{p}</p></div>' for h, q, p in feat)

skills = ["dbt", "BigQuery", "SQL", "Data modeling", "Data testing", "DuckDB", "Python", "pandas", "scikit-learn",
          "Prospect scoring", "Segmentation", "Sensitivity analysis", "Pricing and deal economics", "Scenario modeling",
          "Payments and interchange", "Regulation II (Durbin)", "Bank and credit union call reports", "Looker Studio",
          "Google Cloud Shell", "GitHub Actions", "B2B strategy", "Data storytelling"]
skills_html = "".join(f"<span>{s}</span>" for s in skills)

dash_link = (f'<a href="{DASHBOARD_URL}">Live dashboard (Data Studio)</a>' if DASHBOARD_URL
             else "Looker Studio dashboard (in progress)")
who = (f'<b>{esc(profile["name"])}</b><a href="{profile["linkedin"]}">LinkedIn</a><a href="{profile["github"]}">GitHub</a>'
       f'<a href="{profile["portfolio"]}">Portfolio</a><a href="mailto:{profile["email"]}">{esc(profile["email"])}</a>')
desc = (f"Case study: which of {U['active_institutions']:,} US banks and credit unions should a payments network sign as card issuers, "
        "and on what terms? A dbt + BigQuery pipeline on public FDIC, NCUA and Federal Reserve data.")

page = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Card Issuer Prospecting and Deal Pricing · {esc(profile["name"])}</title>
<meta name="description" content="{esc(desc)}">
<link rel="canonical" href="{SITE_URL}">
<meta property="og:type" content="article">
<meta property="og:site_name" content="{esc(profile["name"])}">
<meta property="og:title" content="Which banks and credit unions should a payments network sign?">
<meta property="og:description" content="{esc(desc)}">
<meta property="og:url" content="{SITE_URL}">
<meta property="og:image" content="https://vaishnavshubh.github.io/images/thumbnails/card-issuer-prospecting.png">
<meta property="og:image:width" content="2400">
<meta property="og:image:height" content="1254">
<meta property="og:image:alt" content="Card issuer prospecting case study by Shubh Vaishnav">
<meta name="twitter:card" content="summary_large_image">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link href="https://fonts.googleapis.com/css2?family=Archivo:wght@500;700;800&family=Inter:wght@400;500;600&display=swap" rel="stylesheet">
<style>
{css}
.fig{{border:1px solid var(--rule);border-radius:8px;background:#fff;padding:8px;margin:12px 0}}
.fig img{{width:100%;height:auto;display:block}}
.hi{{color:var(--rush);font-weight:700}}
</style>
</head>
<body>

<header class="hero band" id="top">
 <div class="wrap">
  <div class="tb">
   <div>
    <div class="who">{who}</div>
    <h1>Card Issuer Prospecting: <span>who to sign, and on what terms</span></h1>
    <p>A payments network wants more US banks and credit unions to issue cards on its rails. I ranked every active institution with public regulatory data, then priced the deal from both sides under three outcomes of the Durbin debit-cap court fight. Independent study, December 2026.</p>
    {('<p><a href="' + DASHBOARD_URL + '">Open the live dashboard (Data Studio) &rarr;</a></p>') if DASHBOARD_URL else ''}
   </div>
   <div class="facts">
    <h4>Key numbers</h4>
    <div class="fg">
     <div><b>{U['active_institutions']:,}</b><span>banks and credit unions in one model</span></div>
     <div><b>{mid_top} of 250</b><span>top prospects have $1B-$10B in assets</span></div>
     <div><b>{pct(H3['top20pct_share'])}</b><span>of reachable card volume in the top 20% of prospects</span></div>
     <div><b>9</b><span>deal scenarios priced for every prospect</span></div>
    </div>
   </div>
  </div>
  <div class="route" aria-label="Project stages">
   <div class="gh">How the project works, stage by stage (select a stage to jump to it)</div>
   <div class="stations" style="grid-template-columns:repeat(7,minmax(0,1fr))">{stations_html}</div>
  </div>
 </div>
</header>

<nav class="nav" aria-label="Sections"><div class="scroll">{nav_html}</div></nav>

<section class="sheet band" id="summary"><div class="wrap">
 <div class="shead"><span class="sno">01</span><div><h2>The project in 30 seconds</h2></div></div>
 <div class="cols3">
  <div class="card"><h4>The question</h4><p>A card network or platform has a sales team and a budget for incentives. Which of the {U['active_institutions']:,} US banks and credit unions should it call first, and what deal makes sense for the issuer and for the network?</p></div>
  <div class="card"><h4>What I built</h4><p>A dbt project on BigQuery that unifies FDIC and NCUA data into one institution table, adds Durbin status from the Federal Reserve, scores {U['scored']:,} prospects with transparent weights and prices 9 deal scenarios for each.</p></div>
  <div class="card"><h4>The answer</h4><p>Start with $1B-$10B institutions: they hold {mid_top} of the top 250 prospects. Focus on about {H3['institutions_for_80pct']:,} names that cover 80% of the reachable volume, and pitch differently by Durbin status: interchange for exempt issuers, incentives for covered ones.</p></div>
 </div>
 <h3>My role: independent study, end to end</h3>
 <div class="cols">
  <ul>
   <li>Framed the business question and wrote three hypotheses before touching the data</li>
   <li>Checked every source first and mapped FDIC and NCUA fields into one schema</li>
   <li>Built the ingest scripts, the dbt models, seeds and tests, and a one-command BigQuery build</li>
  </ul>
  <ul>
   <li>Designed the prospect score and the two-sided deal model, with every assumption labeled</li>
   <li>Stress-tested the ranking with 1,000 random weightings and a clustering check</li>
   <li>Wrote the pitch one-pager, dashboard spec and this page</li>
  </ul>
 </div>
</div></section>

<section class="sheet band" id="problem"><div class="wrap">
 <div class="shead"><span class="sno">02</span><div><h2>Thousands of possible partners, two very different economics</h2></div></div>
 <div class="strip">
  <div><b>{U['banks']:,}</b><span>FDIC-insured banks filing in June 2026</span></div>
  <div><b>{U['credit_unions']:,}</b><span>federally insured credit unions</span></div>
  <div><b>{U['covered']:,}</b><span>covered by the Durbin debit cap; {U['exempt']:,} exempt</span></div>
 </div>
 <div class="cols">
  <div>
   <p>Banks and credit unions report to different regulators in different formats, so no public table shows them side by side. Card transaction volume per institution is not public at all, and network contract terms are confidential.</p>
   <p>Regulation II (the Durbin amendment) splits the market. Issuers over $10B, including affiliates, are capped at about 23¢ per debit transaction on average; exempt issuers earn about 51¢ (Fed, 2024). A court vacated the cap in 2025 but stayed its ruling pending appeal, and the Fed's proposal to cut it to 14.4¢ is still open.</p>
  </div>
  <div>
   <p class="why"><b>Hypotheses, stated up front:</b> (1) mid-size issuers ($1B-$10B) with growing card books are the sweet spot; (2) exempt and covered issuers respond to different offers; (3) a small share of prospects holds most of the reachable volume.</p>
   <p class="why"><b>What is estimated:</b> card volume per institution is national Fed Payments Study volume shared out by each institution's checking balances (debit) and card loans (credit). All network fees and incentives are labeled assumptions in seed files.</p>
  </div>
 </div>
</div></section>

<section class="sheet band" id="how"><div class="wrap">
 <div class="shead"><span class="sno">03</span><div><h2>How it works: seven stages from regulatory filings to a sales plan</h2></div></div>
 {phases_html}
</div></section>

<section class="sheet band" id="arch"><div class="wrap">
 <div class="shead"><span class="sno">04</span><div><h2>Architecture: a modern data stack at zero cost</h2></div></div>
 <div class="stackg">{lanes_html}</div>
 <h3>Why these choices</h3>
 <div class="scroll"><table class="stack"><thead><tr><th>Choice</th><th>Reason</th></tr></thead><tbody>{why_html}</tbody></table></div>
</div></section>

<section class="sheet band" id="findings"><div class="wrap">
 <div class="shead"><span class="sno">05</span><div><h2>Findings: focus on the middle, and price by Durbin status</h2></div></div>
 <div class="cols">
  <div>
   <h3 style="margin-top:0">What the analysis showed</h3>
   <ul>
    <li><b>H1, partly.</b> $1B-$10B institutions hold {mid_top} of the top 250 prospects and grew card loans {pct(H1['mid_median_card_cagr'], 1)} a year (median) against {pct(H1['small_median_card_cagr'], 1)} for smaller ones. On pure economics, larger issuers still score higher (median {H1['large_median_econ']:.0f} vs {H1['mid_median_econ']:.0f}); the middle wins because the giants are hard to move.</li>
    <li><b>H2, yes.</b> With a standard 4bp offer, deals work for <span class="hi">{pct(share('covered', 'Standard', STAY))}</span> of covered issuers but only {pct(share('exempt', 'Standard', STAY))} of exempt ones. The Durbin outcome moves covered issuers ({pct(share('covered', 'Standard', CUT))} if the cap is cut, {pct(share('covered', 'Standard', STRUCK))} if it is struck) and leaves exempt issuers unchanged.</li>
    <li><b>H3, yes.</b> Among institutions under $50B, the top 10% hold {pct(H3['top10pct_share'])} and the top 20% hold {pct(H3['top20pct_share'])} of estimated card volume.</li>
    <li><b>A surprise at the top.</b> Several of the highest-ranked banks are sponsor banks for fintech card programs, with checking balances far larger than their size suggests.</li>
   </ul>
  </div>
  <div>
   <div class="fig"><img src="figures/h2_deal_viability.png" alt="Share of prospects where the deal works for both sides, by Durbin status, regulatory scenario and deal offer. Covered issuers respond to incentives and to the regulatory scenario; exempt issuers only respond to the aggressive offer with higher interchange."></div>
   <p class="note">Institutions with $250M-$50B in assets. Fees and incentives are labeled assumptions.</p>
  </div>
 </div>
 <div class="cols">
  <div>
   <div class="fig"><img src="figures/volume_concentration.png" alt="Cumulative share of estimated card volume against the share of reachable prospects, largest first. The curve rises steeply: the top 20 percent of prospects hold most of the volume."></div>
  </div>
  <div>
   <h3 style="margin-top:0">Top 10 prospects</h3>
   <div class="scroll"><table class="stack"><thead><tr><th class="n">#</th><th>Institution</th><th>Type</th><th>State</th><th class="n">Assets</th><th class="n">Score</th></tr></thead><tbody>{top_rows}</tbody></table></div>
  </div>
 </div>
 <h3>By size tier</h3>
 <div class="scroll"><table class="stack"><thead><tr><th>Size tier</th><th class="n">Institutions</th><th class="n">Median card-loan growth</th><th class="n">Economic score</th><th class="n">Prospect score</th><th class="n">In top 250</th></tr></thead><tbody>{tier_rows}</tbody></table></div>
</div></section>

<section class="sheet band" id="sure"><div class="wrap">
 <div class="shead"><span class="sno">06</span><div><h2>How sure are we? I tried to break the ranking</h2></div></div>
 <div class="scroll"><table class="stack"><thead><tr><th>Check</th><th>Result</th></tr></thead><tbody>{rob_html}</tbody></table></div>
 <p class="why" style="margin-top:16px"><b>Bottom line:</b> the ranking is stable at the segment level and fairly stable at the name level. The individual top 100 depends most on how much weight card engagement gets, so a sales team should treat ranks within the top few hundred as a shortlist, not an order of calls.</p>
</div></section>

<section class="sheet band" id="leader"><div class="wrap">
 <div class="shead"><span class="sno">07</span><div><h2>What a leader gets: a target list, a pitch and a way to track it</h2></div></div>
 <div class="feat">{feat_html}</div>
 <p class="note" style="margin-top:14px">See the <a href="{REPO}/blob/main/docs/pitch-one-pager.md">pitch one-pager</a>, the <a href="{REPO}/blob/main/docs/dashboard-spec.md">dashboard spec</a> and the {dash_link}.</p>
</div></section>

<section class="sheet band" id="impact"><div class="wrap">
 <div class="shead"><span class="sno">08</span><div><h2>Results: a ranked list and deal terms, with assumptions in the open</h2></div></div>
 <div class="big">
  <div><b>{U['scored']:,}</b><span>institutions scored and ranked</span></div>
  <div><b>{H3['institutions_for_80pct']:,}</b><span>prospects cover 80% of reachable card volume</span></div>
  <div><b>{pct(S['median_top100_overlap'])}</b><span>of the top 100 survive random re-weighting (median)</span></div>
  <div><b>$0</b><span>cloud cost: BigQuery free tier, no key files</span></div>
 </div>
 <h3>Limitations</h3>
 <ul>
  <li>Card volumes are estimated from balance sheets; checking balances at commercial and sponsor banks include business and program money.</li>
  <li>Network fees, incentives and migration costs are assumptions, not contract terms. The model compares options; it does not forecast a deal.</li>
  <li>Durbin status reflects December 2025 assets and can change each year. <a href="{REPO}/blob/main/docs/methodology.md">Full methodology</a>.</li>
 </ul>
</div></section>

<section class="sheet band" id="learned"><div class="wrap">
 <div class="shead"><span class="sno">09</span><div><h2>What I learned, and the skills this project shows</h2></div></div>
 <div class="cols">
  <ul>
   <li><b>Put assumptions where people can see them.</b> Seed files turned "the model says" into "change this number and see". That is the conversation a pricing team actually has.</li>
   <li><b>Test the hypothesis without the thumb on the scale.</b> The reachability weight favored mid-size issuers by design, so I re-ran H1 without it. The honest answer is "partly".</li>
  </ul>
  <ul>
   <li><b>One question, two customers.</b> A deal must work for the issuer and the network. Modeling both sides showed why the same offer wins one segment and fails another.</li>
   <li><b>Modern stack, zero cost.</b> dbt on BigQuery's free tier, built from Cloud Shell, with no credentials ever stored.</li>
  </ul>
 </div>
 <h3>Skills demonstrated</h3>
 <div class="skills">{skills_html}</div>
 <p class="note">Code, data sources and every output: <a href="{REPO}">{REPO.replace("https://", "")}</a>. Built {pd.Timestamp.now(tz="UTC").strftime("%B %Y")}.</p>
</div></section>

<footer class="foot band" id="contact"><div class="wrap">
 <h2>{esc(profile["name"])}</h2>
 <div class="contact"><a href="{profile["linkedin"]}">LinkedIn</a><a href="{profile["github"]}">GitHub</a><a href="{profile["portfolio"]}">Portfolio</a><a href="mailto:{profile["email"]}">{esc(profile["email"])}</a></div>
</div></footer>

</body>
</html>
"""
(OUT / "index.html").write_text(page)
(OUT / "figures").mkdir(exist_ok=True)
for fig in (ROOT / "outputs" / "figures").glob("*.png"):
    shutil.copy(fig, OUT / "figures" / fig.name)
(OUT / ".nojekyll").write_text("")
print("built", OUT / "index.html", len(page), "bytes")
