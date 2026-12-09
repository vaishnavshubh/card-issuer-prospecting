"""Hypothesis tests, weight sensitivity, clustering check and figures.

Reads the dbt marts from the local DuckDB warehouse (run `dbt build` first).
Every number quoted in the write-up comes from outputs/tables/*.csv or
outputs/results.json written here.
"""
import json
import duckdb
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from scipy.stats import spearmanr, mannwhitneyu
from sklearn.cluster import KMeans
from sklearn.metrics import adjusted_rand_score
from sklearn.preprocessing import StandardScaler
from config import DUCKDB_PATH, OUTPUTS

TABLES, FIGS = OUTPUTS / "tables", OUTPUTS / "figures"
TABLES.mkdir(parents=True, exist_ok=True)
FIGS.mkdir(parents=True, exist_ok=True)
con = duckdb.connect(str(DUCKDB_PATH), read_only=True)
ps = con.sql("select * from main_marts.mart_prospect_score").df()
weights = con.sql("select component, weight from main_assumptions.score_weights").df() \
    .set_index("component")["weight"]
scen = con.sql("select * from main_marts.mart_scenario_summary").df()
results = {}

INK, MUTED, ACCENT, GRID = "#1f2933", "#7b8794", "#2563eb", "#e4e7eb"
plt.rcParams.update({"font.size": 10, "axes.spines.top": False, "axes.spines.right": False,
                     "axes.edgecolor": MUTED, "axes.labelcolor": INK, "xtick.color": INK,
                     "ytick.color": INK})

# ---------- H1: mid-size issuers are the sweet spot ----------
tier_order = ps.groupby("size_tier")["tier_order"].first().sort_values().index.tolist()
h1 = ps.groupby("size_tier").agg(
    institutions=("institution_id", "count"),
    median_economic_score=("economic_score", "median"),
    median_prospect_score=("prospect_score", "median"),
    median_card_loans_cagr_3y=("card_loans_cagr_3y", "median"),
    median_checking_cagr_3y=("checking_cagr_3y", "median"),
    share_with_card_book=("has_credit_card_book", "mean"),
    est_card_volume_usd=("est_card_volume_usd", "sum"),
    top_250=("prospect_rank", lambda r: int((r <= 250).sum())),
).reindex(tier_order)
h1.to_csv(TABLES / "h1_size_tiers.csv")
mid = ps[ps.size_tier == "$1B-$10B"]
small = ps[ps.size_tier.isin(["Under $250M", "$250M-$1B"])]
large = ps[ps.tier_order >= 4]
results["h1"] = {
    "mid_median_card_cagr": float(mid.card_loans_cagr_3y.median()),
    "small_median_card_cagr": float(small.card_loans_cagr_3y.median()),
    "large_median_card_cagr": float(large.card_loans_cagr_3y.median()),
    "mid_vs_small_econ_p": float(mannwhitneyu(mid.economic_score, small.economic_score).pvalue),
    "mid_vs_large_econ_p": float(mannwhitneyu(mid.economic_score, large.economic_score).pvalue),
    "mid_median_econ": float(mid.economic_score.median()),
    "large_median_econ": float(large.economic_score.median()),
    "small_median_econ": float(small.economic_score.median()),
    "mid_share_of_top_250": float((ps.prospect_rank <= 250)[ps.size_tier == "$1B-$10B"].sum() / 250),
    "mid_institutions": int(len(mid)),
}

# ---------- H3: concentration of reachable volume ----------
reach = ps[ps.tier_order <= 4].sort_values("est_card_volume_usd", ascending=False)
cum = reach.est_card_volume_usd.cumsum() / reach.est_card_volume_usd.sum()
n = len(reach)
results["h3"] = {
    "reachable_institutions": int(n),
    "reachable_volume_usd": float(reach.est_card_volume_usd.sum()),
    "top10pct_share": float(cum.iloc[int(n * 0.10) - 1]),
    "top20pct_share": float(cum.iloc[int(n * 0.20) - 1]),
    "institutions_for_80pct": int((cum < 0.80).sum() + 1),
}
fig, ax = plt.subplots(figsize=(6.4, 4))
x = np.arange(1, n + 1) / n
ax.plot(x * 100, cum.values * 100, color=ACCENT, lw=2)
ax.plot([0, 100], [0, 100], color=MUTED, lw=1, ls="--")
ax.axvline(20, color=GRID, lw=1)
ax.annotate(f"Top 20% of prospects hold {results['h3']['top20pct_share']:.0%} of volume",
            xy=(20, results["h3"]["top20pct_share"] * 100), xytext=(30, 55),
            arrowprops={"arrowstyle": "->", "color": INK}, color=INK)
ax.set_xlabel("Share of reachable prospects, largest first (%)")
ax.set_ylabel("Share of estimated card volume (%)")
ax.set_title("H3: card volume is concentrated in a small set of prospects", loc="left", color=INK)
fig.tight_layout(); fig.savefig(FIGS / "volume_concentration.png", dpi=200); plt.close(fig)

# ---------- H2: Durbin status changes what moves the issuer ----------
h2 = scen[scen.tier_order.between(2, 4)].groupby(
    ["regulatory_scenario", "deal_offer", "durbin_status"], as_index=False).agg(
    institutions=("institutions", "sum"), deals_that_work=("deals_that_work", "sum"),
    network_margin_from_working_deals_usd=("network_margin_from_working_deals_usd", "sum"))
h2["share_that_work"] = h2.deals_that_work / h2.institutions
h2.to_csv(TABLES / "h2_scenarios_by_durbin.csv", index=False)
piv = h2.pivot_table(index=["durbin_status", "deal_offer"], columns="regulatory_scenario",
                     values="share_that_work")
results["h2"] = {f"{d}|{o}|{r}": float(v) for (d, o), row in piv.iterrows() for r, v in row.items()}

fig, axes = plt.subplots(1, 2, figsize=(9, 3.8), sharey=True)
order_r = ["Cap cut to 14.4c + 4bp", "Cap stays (21c + 5bp)", "Cap struck down"]
order_o = ["Lean", "Standard", "Aggressive"]
colors = ["#93c5fd", ACCENT, "#1e3a8a"]
for ax, d in zip(axes, ["covered", "exempt"]):
    sub = h2[h2.durbin_status == d]
    for i, o in enumerate(order_o):
        vals = [sub[(sub.deal_offer == o) & (sub.regulatory_scenario == r)].share_that_work.iloc[0] * 100
                for r in order_r]
        ax.bar(np.arange(3) + (i - 1) * 0.26, vals, width=0.25, color=colors[i], label=o)
    ax.set_xticks(range(3), ["Cap cut", "Cap stays", "Cap struck"])
    ax.set_title(f"{d.capitalize()} issuers (\\$250M-\\$50B)", loc="left", color=INK)
axes[0].set_ylabel("Prospects where the deal works for both (%)")
axes[1].legend(title="Deal offer", frameon=False)
fig.tight_layout(); fig.savefig(FIGS / "h2_deal_viability.png", dpi=200); plt.close(fig)

# ---------- Weight sensitivity ----------
comp_cols = {"scale": "score_scale", "growth": "score_growth", "reachability": "score_reachability",
             "engagement": "score_engagement", "credit_quality": "score_quality"}
comps = ps[list(comp_cols.values())].to_numpy()
w0 = weights.reindex(list(comp_cols)).to_numpy()
base = comps @ w0
base_top = set(np.argsort(-base)[:100])
rng = np.random.default_rng(42)
overlaps, rhos = [], []
for _ in range(1000):
    w = rng.dirichlet(w0 * 20)          # random weights centred on the chosen ones
    s = comps @ w
    overlaps.append(len(base_top & set(np.argsort(-s)[:100])) / 100)
    rhos.append(spearmanr(base, s).statistic)
# one-at-a-time: drop each component and renormalise
oat = []
for i, k in enumerate(comp_cols):
    w = w0.copy(); w[i] = 0; w = w / w.sum()
    s = comps @ w
    oat.append({"dropped_component": k,
                "top100_overlap": len(base_top & set(np.argsort(-s)[:100])) / 100,
                "spearman_vs_base": spearmanr(base, s).statistic})
pd.DataFrame(oat).to_csv(TABLES / "weight_sensitivity_drop_one.csv", index=False)
results["sensitivity"] = {
    "draws": 1000, "median_top100_overlap": float(np.median(overlaps)),
    "p10_top100_overlap": float(np.percentile(overlaps, 10)),
    "median_spearman": float(np.median(rhos)),
}

# ---------- Clustering check ----------
feat = pd.DataFrame({
    "log_assets": np.log10(ps.total_assets_usd),
    "log_volume": np.log10(ps.est_card_volume_usd.clip(lower=1)),
    "card_share": ps.card_share_of_loans.fillna(0),
    "checking_growth": ps.checking_cagr_3y.fillna(0).clip(-0.5, 1),
    "card_growth": ps.card_loans_cagr_3y.fillna(0).clip(-0.5, 1),
})
X = StandardScaler().fit_transform(feat)
km = KMeans(n_clusters=6, n_init=20, random_state=42).fit(X)
ps["cluster"] = km.labels_
xt = pd.crosstab(ps.size_tier, ps.cluster).reindex(tier_order)
xt.to_csv(TABLES / "cluster_vs_size_tier.csv")
results["clustering"] = {"k": 6, "adjusted_rand_vs_size_tier": float(adjusted_rand_score(ps.size_tier, ps.cluster))}

# ---------- Score distribution by tier (figure) ----------
fig, ax = plt.subplots(figsize=(7, 3.8))
data = [ps[ps.size_tier == t].prospect_score for t in tier_order]
bp = ax.boxplot(data, orientation="horizontal", patch_artist=True, widths=0.55, showfliers=False)
for patch, t in zip(bp["boxes"], tier_order):
    patch.set_facecolor(ACCENT if t == "$1B-$10B" else GRID); patch.set_edgecolor(MUTED)
for med in bp["medians"]:
    med.set_color(INK)
ax.set_yticks(range(1, len(tier_order) + 1), tier_order)
ax.set_xlabel("Prospect score (0-100)")
ax.set_title("Prospect score by asset size: $1B-$10B leads", loc="left", color=INK)
fig.tight_layout(); fig.savefig(FIGS / "score_by_size_tier.png", dpi=200); plt.close(fig)

# ---------- Headline numbers ----------
dim = con.sql("select * from main_marts.dim_institution").df()
results["universe"] = {
    "active_institutions": int(len(dim)),
    "banks": int((dim.institution_type == "Bank").sum()),
    "credit_unions": int((dim.institution_type == "Credit union").sum()),
    "scored": int(len(ps)),
    "covered": int((dim.durbin_status == "covered").sum()),
    "exempt": int((dim.durbin_status == "exempt").sum()),
}
top = ps.sort_values("prospect_rank").head(250)
results["top250"] = {
    "banks": int((top.institution_type == "Bank").sum()),
    "credit_unions": int((top.institution_type == "Credit union").sum()),
    "exempt": int((top.durbin_status == "exempt").sum()),
    "est_card_volume_usd": float(top.est_card_volume_usd.sum()),
    "median_assets_usd": float(top.total_assets_usd.median()),
}
best = scen[scen.scenario_id.str.endswith("2")].groupby("scenario_id").agg(
    works=("deals_that_work", "sum"), margin=("network_margin_from_working_deals_usd", "sum"))
results["standard_offer"] = {k: {"deals_that_work": int(v.works), "network_margin_usd": float(v.margin)}
                             for k, v in best.iterrows()}
top[["prospect_rank", "institution_name", "institution_type", "city", "state", "size_tier",
     "durbin_status", "total_assets_usd", "est_card_volume_usd", "card_loans_cagr_3y",
     "checking_cagr_3y", "prospect_score"]].to_csv(TABLES / "top_250_prospects.csv", index=False)
(OUTPUTS / "results.json").write_text(json.dumps(results, indent=2))
print(json.dumps(results, indent=2))
print(h1.to_string())
print(h2.to_string())
print(pd.DataFrame(oat).to_string())
print(xt.to_string())
