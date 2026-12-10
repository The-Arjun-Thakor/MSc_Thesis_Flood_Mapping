"""Chapter 6 figures from the committed result tables (Descriptive; RULES.md rule 14).

Generates five figures for the results chapter, saved as high-res PNGs (300 dpi).
Uses strict styling (width 16 cm, font 9, no internal titles, light grey y-grid).
Also writes a provenance file so every figure can be rebuilt.

Usage:  python Scripts/19_figures.py
Output: Results/figures/fig6_1_iou_per_pair.png
        Results/figures/fig6_2_iou_wind.png
        Results/figures/fig6_3_q2_labels.png
        Results/figures/fig6_4_q3.png
        Results/figures/fig6_5_q4.png
        Results/figures/figures_provenance.csv
"""
import os
import sys
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D

# Setup paths and imports
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import aoi_paths
import provenance

STAMP = provenance.stamp()
R = aoi_paths.RESULTS
OUT_DIR = os.path.join(R, 'figures')
os.makedirs(OUT_DIR, exist_ok=True)

# Style constants
COLORS_PAIRS = {
    'EMS vs GFM': '#257de0',
    'EMS vs baseline': '#f47230',
    'GFM vs baseline': '#00b894'
}
COLORS_LABELS = {
    'layover/shadow': '#6a4ce2',
    'built-up/tree cover': '#00b894',
    'small patches': '#f2a600',
    'unexplained': '#257de0'
}

plt.rcParams.update({
    'font.size': 9,
    'figure.facecolor': 'white',
    'axes.facecolor': 'white',
    'axes.grid': True,
    'axes.grid.axis': 'y',
    'grid.color': 'lightgrey',
    'grid.alpha': 0.5,
    'axes.axisbelow': True
})
FIG_WIDTH = 6.3  # 16 cm

# 1. Load Data
print("Loading data...")
per_aoi = pd.read_csv(os.path.join(R, 'main_summary_per_aoi.csv'))
q2_all = pd.read_csv(os.path.join(R, 'main_summary_Q2_groups.csv'))
q3 = pd.read_csv(os.path.join(R, 'main_Q3_gap_overlap.csv'))
q1_groups = pd.read_csv(os.path.join(R, 'main_summary_Q1_groups.csv'))

# The result tables (script 17) write the pair names with a capital B ('EMS vs Baseline');
# the figures use 'baseline' as in the thesis text. Rename once here, nothing else changes.
q1_groups['pair'] = q1_groups['pair'].str.replace('Baseline', 'baseline')
q2_all['pair'] = q2_all['pair'].str.replace('Baseline', 'baseline')

# 2. Checks
print("Running sanity checks...")
assert len(per_aoi) == 36, f"Expected 36 AOIs, got {len(per_aoi)}"

# Q2 Check (iterate over exact bars we draw)
bar_data = [
    ('EMS vs GFM', 'EMS only'),
    ('EMS vs baseline', 'EMS only'),
    ('GFM vs baseline', 'GFM only')
]
for pair, direction in bar_data:
    subset = q2_all[(q2_all['grouping'] == 'all') & 
                    (q2_all['group'] == 'all AOIs') & 
                    (q2_all['pair'] == pair) & 
                    (q2_all['direction'] == direction)]
    assert not subset.empty, f"Missing data for {pair} {direction}"
    total_pct = subset['total_pct'].sum()
    assert abs(total_pct - 100) < 0.1, f"{pair} {direction} sums to {total_pct}"

# Median Check (cross-check against main_summary_Q1_groups.csv)
q1_all = q1_groups[(q1_groups['measure'] == 'iou') & (q1_groups['grouping'] == 'all')]
med_eg = q1_all[q1_all['pair'] == 'EMS vs GFM']['median'].values[0]
med_eb = q1_all[q1_all['pair'] == 'EMS vs baseline']['median'].values[0]
med_gb = q1_all[q1_all['pair'] == 'GFM vs baseline']['median'].values[0]

q1_wind = q1_groups[(q1_groups['measure'] == 'iou') & (q1_groups['grouping'] == 'wind_label')]
med_eg_calm = q1_wind[(q1_wind['pair'] == 'EMS vs GFM') & (q1_wind['group'] == 'calm')]['median'].values[0]
med_eg_windy = q1_wind[(q1_wind['pair'] == 'EMS vs GFM') & (q1_wind['group'] == 'windy')]['median'].values[0]

assert abs(per_aoi['EMS_GFM_iou'].median() - med_eg) < 0.01
assert abs(per_aoi['EMS_Base_iou'].median() - med_eb) < 0.01
assert abs(per_aoi['GFM_Base_iou'].median() - med_gb) < 0.01
assert abs(per_aoi[per_aoi['wind_label'] == 'calm']['EMS_GFM_iou'].median() - med_eg_calm) < 0.01
assert abs(per_aoi[per_aoi['wind_label'] == 'windy']['EMS_GFM_iou'].median() - med_eg_windy) < 0.01
print("All checks passed.")

provenance_rows = []

def save_fig(fig, name, inputs):
    path = os.path.join(OUT_DIR, name)
    fig.savefig(path, dpi=300, bbox_inches='tight')
    plt.close(fig)
    print(f"Saved {name}")
    provenance_rows.append({
        'figure': name,
        'inputs': ', '.join(inputs),
        'git_commit': STAMP['git_commit'],
        'run_utc': STAMP['run_utc']
    })

# --- Figure 6.1: IoU per AOI ---
fig, ax = plt.subplots(figsize=(FIG_WIDTH, 4))
pairs = ['EMS vs GFM', 'EMS vs baseline', 'GFM vs baseline']
cols = ['EMS_GFM_iou', 'EMS_Base_iou', 'GFM_Base_iou']
rng = np.random.default_rng(0)

for i, (pair, col) in enumerate(zip(pairs, cols)):
    y_vals = per_aoi[col].dropna().values
    x_vals = np.full_like(y_vals, i, dtype=float) + rng.uniform(-0.15, 0.15, len(y_vals))
    
    for idx, (x, y) in enumerate(zip(x_vals, y_vals)):
        is_flash = per_aoi.loc[per_aoi[col].dropna().index[idx], 'mechanism'] == 'Flash'
        face = 'none' if is_flash else COLORS_PAIRS[pair]
        ax.scatter(x, y, facecolors=face, edgecolors=COLORS_PAIRS[pair], marker='o', s=20, alpha=0.7)
        
    med_val = np.median(y_vals)
    ax.hlines(med_val, i-0.25, i+0.25, colors='black', linewidth=2)
    ax.text(i+0.3, med_val, f"{med_val:.2f}", va='center', fontsize=8)

ax.set_xticks(range(3))
ax.set_xticklabels(pairs)
ax.set_ylabel('IoU')
ax.set_ylim(0, 1)

legend_elements = [
    Line2D([0], [0], marker='o', color='w', label='River', markerfacecolor='grey', markeredgecolor='grey', markersize=6),
    Line2D([0], [0], marker='o', color='w', label='Flash', markerfacecolor='none', markeredgecolor='grey', markersize=6)
]
ax.legend(handles=legend_elements, loc='upper right', frameon=False)
save_fig(fig, 'fig6_1_iou_per_pair.png', ['main_summary_per_aoi.csv'])

# --- Figure 6.2: IoU calm vs windy ---
fig, axes = plt.subplots(1, 3, figsize=(FIG_WIDTH, 3.5), sharey=True)
wind_labels = ['calm', 'windy']

for i, (pair, col) in enumerate(zip(pairs, cols)):
    ax = axes[i]
    for j, wl in enumerate(wind_labels):
        y_vals = per_aoi[per_aoi['wind_label'] == wl][col].dropna().values
        x_vals = np.full_like(y_vals, j, dtype=float) + rng.uniform(-0.1, 0.1, len(y_vals))
        ax.scatter(x_vals, y_vals, color=COLORS_PAIRS[pair], alpha=0.6, s=20)
        
        med_val = np.median(y_vals)
        ax.hlines(med_val, j-0.2, j+0.2, colors='black', linewidth=2)
        # For windy (j=1), put text to the left to avoid overlapping next panel
        if j == 0:
            ax.text(j+0.25, med_val, f"{med_val:.2f}", va='center', fontsize=8)
        else:
            ax.text(j-0.25, med_val, f"{med_val:.2f}", va='center', ha='right', fontsize=8)
        
    ax.set_xticks(range(2))
    n_calm = len(per_aoi[(per_aoi['wind_label'] == 'calm') & per_aoi[col].notna()])
    n_windy = len(per_aoi[(per_aoi['wind_label'] == 'windy') & per_aoi[col].notna()])
    ax.set_xticklabels([f'Calm\n(n = {n_calm})', f'Windy\n(n = {n_windy})'])
    ax.set_title(pair, fontsize=9)
    ax.set_xlim(-0.5, 1.6)
    
axes[0].set_ylabel('IoU')
axes[0].set_ylim(0, 1)

fig.text(0.5, -0.05, "Descriptive, no statistical test; the windy group is dominated by EMSR861.", 
         ha='center', fontsize=8, style='italic')
save_fig(fig, 'fig6_2_iou_wind.png', ['main_summary_per_aoi.csv'])

# --- Figure 6.3: Q2 labels ---
fig, ax = plt.subplots(figsize=(FIG_WIDTH, 3))
q2_main = q2_all[(q2_all['grouping'] == 'all') & (q2_all['group'] == 'all AOIs')]
labels = ['layover/shadow', 'built-up/tree cover', 'small patches', 'unexplained']
y_pos = range(len(bar_data))

for idx, (pair, direction) in enumerate(bar_data):
    subset = q2_main[(q2_main['pair'] == pair) & (q2_main['direction'] == direction)].set_index('label')
    left = 0
    for label in labels:
        pct = subset.loc[label, 'total_pct'] if label in subset.index else 0
        if pct > 0:
            ax.barh(idx, pct, left=left, color=COLORS_LABELS[label], edgecolor='white')
            if pct >= 5:
                ax.text(left + pct/2, idx, f"{pct:.1f}%", va='center', ha='center', fontsize=8, color='white' if label != 'small patches' else 'black')
            left += pct

ax.set_yticks(y_pos)
ax.set_yticklabels([f"{p} – {d}" for p, d in bar_data])
ax.set_xlim(0, 100)
ax.set_xlabel('Share of disagreeing area (%)')
ax.invert_yaxis()

handles = [plt.Rectangle((0,0),1,1, color=COLORS_LABELS[l]) for l in labels]
ax.legend(handles, labels, loc='upper center', bbox_to_anchor=(0.5, 1.2), ncol=4, frameon=False, fontsize=8)
save_fig(fig, 'fig6_3_q2_labels.png', ['main_summary_Q2_groups.csv'])

# --- Figure 6.4: Q3 overlap ---
fig, ax = plt.subplots(figsize=(FIG_WIDTH, 3))
gap_dirs = ['EMS flood, GFM dry', 'GFM flood, EMS dry']
x_pos = range(2)
ns = []

for i, gap in enumerate(gap_dirs):
    subset = q3[q3['gap_direction'] == gap].dropna(subset=['baseline_same_direction_share'])
    y_vals = subset['baseline_same_direction_share'].values * 100
    ns.append(len(y_vals))
    
    x_vals = np.full_like(y_vals, i, dtype=float) + rng.uniform(-0.1, 0.1, len(y_vals))
    ax.scatter(x_vals, y_vals, color=COLORS_PAIRS['EMS vs GFM'], alpha=0.6, s=20)
    
    med_val = np.median(y_vals)
    ax.hlines(med_val, i-0.2, i+0.2, colors='black', linewidth=2)
    ax.text(i+0.25, med_val, f"{med_val:.1f}%", va='center', fontsize=8)

ax.set_xticks(range(2))
ax.set_xticklabels([f"EMS flood, GFM dry\n(n = {ns[0]})", f"GFM flood, EMS dry\n(n = {ns[1]})"])
ax.set_ylabel('Baseline in same direction (%)')
ax.set_ylim(0, 100)
save_fig(fig, 'fig6_4_q3.png', ['main_Q3_gap_overlap.csv'])

# --- Figure 6.5: Wind vs Rough-water flag ---
fig, ax = plt.subplots(figsize=(FIG_WIDTH, 3.5))
x_vals = per_aoi['wind_mean_ms'].values
y_vals = per_aoi['rough_flag_share'].values * 100

ax.scatter(x_vals, y_vals, color='#6a4ce2', alpha=0.7, s=25)
ax.axvline(3.3, color='grey', linestyle='--', linewidth=1)
ax.text(3.4, 50, 'windy', fontsize=8, color='grey')
ax.text(3.2, 50, 'calm', fontsize=8, color='grey', ha='right')

ax.set_xlabel('ERA5 wind speed (m/s)')
ax.set_ylabel('Rough-water flag share (%)')
ax.set_ylim(bottom=-3)

for i, row in per_aoi.iterrows():
    if row['event'] == 'EMSR856' and row['aoi'] == 'AOI07':
        ax.annotate('EMSR856 AOI07', (row['wind_mean_ms'], row['rough_flag_share']*100), 
                    xytext=(-5, 5), textcoords='offset points', fontsize=7, ha='right')
    elif row['event'] == 'EMSR861' and row['aoi'] == 'AOI30':
        ax.annotate('EMSR861 AOI30', (row['wind_mean_ms'], row['rough_flag_share']*100), 
                    xytext=(5, -10), textcoords='offset points', fontsize=7)
save_fig(fig, 'fig6_5_q4.png', ['main_summary_per_aoi.csv'])

# --- Save Provenance ---
df_prov = pd.DataFrame(provenance_rows)
df_prov.to_csv(os.path.join(OUT_DIR, 'figures_provenance.csv'), index=False)
print(f"Saved provenance to {OUT_DIR}/figures_provenance.csv")
print("All figures generated successfully.")
