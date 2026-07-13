import pandas as pd
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches

# Load data
df = pd.read_csv('mcp_latency_summary.csv')

# No renaming needed as columns are already 'Initialization' and 'Tool Discovery'

# Prepare data for sorting
df['Total Latency'] = df['Initialization'] + df['Tool Discovery']

# Sort by Type first, then by Total Latency
df_sorted = df.sort_values(by=['Communication method type', 'Total Latency'], ascending=[True, True])

# Define colors for types
types = df_sorted['Communication method type'].unique()
# Pick distinct colors for text labels (Red for STDIO, Blue for HTTP/SSE)
type_colors = {type_: color for type_, color in zip(types, ['#d62728', '#1f77b4', '#9467bd', '#8c564b'][:len(types)])} 

# Plotting
fig, ax = plt.subplots(figsize=(14, 12)) 

# Stacked bar chart
# We select the columns we want to stack
plot_data = df_sorted[['MCP Server', 'Initialization', 'Tool Discovery']].set_index('MCP Server')

plot_data.plot(
    kind='barh',
    stacked=True,
    ax=ax,
    color=['#cccccc', '#7f7f7f'], 
    width=0.8
)

# Remove the y-label "MCP Server"
ax.set_ylabel('')

# Increase tick label sizes
ax.tick_params(axis='x', labelsize=14) 
ax.tick_params(axis='y', labelsize=20) 

# Customize y-axis labels (Coloring based on Communication Type)
for label in ax.get_yticklabels():
    server_name = label.get_text()
    # Find the type for this server
    comm_type = df[df['MCP Server'] == server_name]['Communication method type'].values[0]
    label.set_color(type_colors[comm_type])
    label.set_fontweight('bold')

# Create custom legend handles for the Communication Types
legend_handles = [mpatches.Patch(color=color, label=type_) for type_, color in type_colors.items()]

# Get existing handles/labels from the bar chart
handles, labels = ax.get_legend_handles_labels()

# Add the first legend (Phase)
first_legend = ax.legend(handles, labels, title='Phase', loc='lower right', fontsize=18, title_fontsize=18)

# Add the second legend (Connection Type)
ax.add_artist(first_legend)
ax.legend(handles=legend_handles, title='Connection', loc='lower center', fontsize=18, title_fontsize=18)

# Update X-axis label
plt.xlabel('Latency (seconds)', fontsize=18)

plt.grid(axis='x', linestyle='--', alpha=0.7)
plt.tight_layout()

# Save as PDF
plt.savefig('mcp_latency_summary.pdf', format='pdf')

plt.show()