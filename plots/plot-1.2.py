import pandas as pd
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
import matplotlib as mpl

# --- LaTeX-like paper text (optional; requires a LaTeX install) ---
mpl.rcParams.update({
    "text.usetex": False,     # IMPORTANT: no external latex needed
    "mathtext.fontset": "cm", # Computer Modern-like for mathtext
    "font.family": "serif",
})

# Load data
df = pd.read_csv('mcp_token_summary.csv')

# Rename columns to match the script's expectation (and for shorter names)
df = df.rename(columns={
    'Token Usage - Initialization': 'Initialization',
    'Token Usage - Tool Discovery & Tools/List': 'Tool Discovery'
})

# Prepare data
df['Total Token Usage'] = df['Initialization'] + df['Tool Discovery']

# Sort by Type first, then by Total usage
df_sorted = df.sort_values(
    by=['Communication method type', 'Total Token Usage'],
    ascending=[True, True]
).reset_index(drop=True)

# Connection types (e.g., http vs stdio)
types = list(df_sorted['Communication method type'].unique())

# High-contrast styling for connection types (NOT just text)
# Pick strong, distinct colors for edges + label colors
palette = ['#1f77b4', '#d62728', '#2ca02c', '#9467bd']  # blue, red, green, purple
type_colors = {t: palette[i % len(palette)] for i, t in enumerate(types)}

# Hatch patterns per connection type (key improvement)
# Make STDIO visually different even in grayscale
type_hatches = {}
for t in types:
    t_lower = str(t).lower()
    if "stdio" in t_lower:
        type_hatches[t] = "///"   # hatched
    elif "http" in t_lower:
        type_hatches[t] = None    # solid
    else:
        type_hatches[t] = "xx"    # fallback for other types

# Plotting
fig, ax = plt.subplots(figsize=(14, 12))

plot_data = df_sorted[['MCP Server', 'Initialization', 'Tool Discovery']].set_index('MCP Server')

# Keep phases as fill colors
phase_colors = ['#d9d9d9', '#7f7f7f']  # init (light gray), discovery (dark gray)
phase_display_labels = {
    "Initialization": "Initialization",
    "Tool Discovery": r"$\it{tools\_discovery}$",
}
plot_data.plot(
    kind='barh',
    stacked=True,
    ax=ax,
    color=phase_colors,
    width=0.8
)

# Remove y-label
ax.set_ylabel('')

# Increase tick label sizes
ax.tick_params(axis='x', labelsize=14)
ax.tick_params(axis='y', labelsize=20)

# Map server -> connection type from the sorted frame (avoid mismatches)
server_to_type = dict(zip(df_sorted['MCP Server'], df_sorted['Communication method type']))

# Color and bold the y-axis server labels by connection type (keep this as a secondary cue)
for label in ax.get_yticklabels():
    server_name = label.get_text()
    comm_type = server_to_type.get(server_name)
    if comm_type is not None:
        label.set_color(type_colors[comm_type])
    label.set_fontweight('bold')

# --- KEY MODIFICATION: apply hatch + edgecolor to BAR PATCHES by connection type ---
n_rows = len(df_sorted)

# Pandas creates patches in column-major order:
# first n_rows patches = Initialization bars, next n_rows = Tool Discovery bars
patches = ax.patches
if len(patches) >= 2 * n_rows:
    for i in range(n_rows):
        comm_type = df_sorted.loc[i, 'Communication method type']
        hatch = type_hatches.get(comm_type, "xx")
        edge = type_colors.get(comm_type, "black")

        # Apply to both stacked segments for this server row
        for p in (patches[i], patches[i + n_rows]):
            p.set_hatch(hatch)
            p.set_edgecolor(edge)
            p.set_linewidth(1.2)
            p.set_alpha(0.95)

# Legends
# Phase legend (existing)
handles, labels = ax.get_legend_handles_labels()
labels = [phase_display_labels.get(l, l) for l in labels]
first_legend = ax.legend(
    handles, labels,
    title='Phase',
    loc='lower right',
    fontsize=18,
    title_fontsize=18,
    frameon=True
)

# Connection legend (NEW: show hatch + edgecolor)
legend_handles = []
for t in types:
    legend_handles.append(
        mpatches.Patch(
            facecolor='#ffffff',          # neutral fill so hatch/edge stands out
            edgecolor=type_colors[t],
            hatch=type_hatches[t],
            linewidth=1.2,
            label=t
        )
    )

ax.add_artist(first_legend)
ax.legend(
    handles=legend_handles,
    title='Connection',
    loc='lower center',
    fontsize=18, title_fontsize=18,
    frameon=True
)

# Labels + grid
plt.xlabel('Number of Tokens', fontsize=18)
plt.grid(axis='x', linestyle='--', alpha=0.7)

plt.tight_layout()
plt.savefig('mcp_token_usage_final.pdf', format='pdf')
plt.show()
