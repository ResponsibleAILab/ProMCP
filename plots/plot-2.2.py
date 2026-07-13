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
df = pd.read_csv("mcp_latency_summary.csv")

# Ensure expected columns exist
required = {"MCP Server", "Initialization", "Tool Discovery", "Communication method type"}
missing = required - set(df.columns)
if missing:
    raise ValueError(f"Missing columns in CSV: {missing}")

# Prepare data for sorting
df["Total Latency"] = df["Initialization"] + df["Tool Discovery"]

# Sort by connection type then total latency
df_sorted = df.sort_values(
    by=["Communication method type", "Total Latency"],
    ascending=[True, True]
).reset_index(drop=True)

# Connection types in sorted order
types = list(df_sorted["Communication method type"].unique())

# High-contrast colors for connection types (edges + ytick text)
palette = ["#1f77b4", "#d62728", "#2ca02c", "#9467bd"]  # blue, red, green, purple
type_colors = {t: palette[i % len(palette)] for i, t in enumerate(types)}

# Hatch patterns per connection type
type_hatches = {}
for t in types:
    t_lower = str(t).lower()
    if "stdio" in t_lower:
        type_hatches[t] = "///"   # hatched
    elif "http" in t_lower:
        type_hatches[t] = None    # solid
    else:
        type_hatches[t] = "xx"    # fallback

# Plotting
fig, ax = plt.subplots(figsize=(14, 12))

# Data for stacked barh
plot_data = df_sorted[["MCP Server", "Initialization", "Tool Discovery"]].set_index("MCP Server")

# Phase styling
phase_colors = ["#d9d9d9", "#7f7f7f"]  # init light, discovery dark
phase_display_labels = {
    "Initialization": "Initialization",
    "Tool Discovery": r"$\it{tools\_discovery}$",
}

plot_data.plot(
    kind="barh",
    stacked=True,
    ax=ax,
    color=phase_colors,
    width=0.8
)

# Remove y-axis label
ax.set_ylabel("")

# Tick label sizes
ax.tick_params(axis="x", labelsize=14)
ax.tick_params(axis="y", labelsize=20)

# Map server -> type from sorted df (correct order)
server_to_type = dict(zip(df_sorted["MCP Server"], df_sorted["Communication method type"]))

# Color y-axis labels by connection type
for label in ax.get_yticklabels():
    server_name = label.get_text()
    comm_type = server_to_type.get(server_name)
    if comm_type is not None:
        label.set_color(type_colors[comm_type])
    label.set_fontweight("bold")

# --- Apply hatch + edgecolor to bars by connection type (KEY FIX) ---
n_rows = len(df_sorted)
patches = ax.patches

# Pandas creates patches column-major: first n_rows are Initialization, next n_rows are Tool Discovery
if len(patches) >= 2 * n_rows:
    for i in range(n_rows):
        comm_type = df_sorted.loc[i, "Communication method type"]
        hatch = type_hatches.get(comm_type, "xx")
        edge = type_colors.get(comm_type, "black")

        for p in (patches[i], patches[i + n_rows]):
            p.set_hatch(hatch)
            p.set_edgecolor(edge)
            p.set_linewidth(1.2)
            p.set_alpha(0.95)

# --- Legends ---
# Phase legend with italic label
handles, labels = ax.get_legend_handles_labels()
labels = [phase_display_labels.get(l, l) for l in labels]
phase_legend = ax.legend(
    handles, labels,
    title="Phase",
    loc="lower right",
    fontsize=18,
    title_fontsize=18,
    frameon=True
)

# Connection legend that shows hatch + edgecolor
conn_handles = []
for t in types:
    conn_handles.append(
        mpatches.Patch(
            facecolor="#ffffff",
            edgecolor=type_colors[t],
            hatch=type_hatches[t],
            linewidth=1.2,
            label=t
        )
    )

ax.add_artist(phase_legend)
ax.legend(
    handles=conn_handles,
    title="Connection",
    loc="lower center",
    fontsize=18,
    title_fontsize=18,
    frameon=True
)

# Labels + grid
ax.set_xlabel(r"Latency (seconds)", fontsize=18)
ax.grid(axis="x", linestyle="--", alpha=0.7)

plt.tight_layout()
plt.savefig("mcp_latency_summary.pdf", format="pdf")
plt.show()
