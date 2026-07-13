import pandas as pd
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches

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
df_sorted = df.sort_values(by=['Communication method type', 'Total Token Usage'], ascending=[True, True])

# Define colors for types
types = df_sorted['Communication method type'].unique()
# Pick distinct colors for text labels
type_colors = {type_: color for type_, color in zip(types, ['#d62728', '#1f77b4', '#9467bd', '#8c564b'][:len(types)])} 

# Plotting
fig, ax = plt.subplots(figsize=(14, 12))  # Increased figure size slightly to accommodate larger text
#plt.axvline(x=http_end_index - 0.5, color="gray", linestyle="--", alpha=0.5)
# We use the same stacked bar approach
plot_data = df_sorted[['MCP Server', 'Initialization', 'Tool Discovery']].set_index('MCP Server')

plot_data.plot(
    kind='barh',
    stacked=True,
    ax=ax,
    color=['#cccccc', '#7f7f7f'], 
    width=0.8
)

# --- MODIFICATION HERE ---
# Remove the y-label "MCP Server"
ax.set_ylabel('')
# -------------------------

# Increase tick label sizes
ax.tick_params(axis='x', labelsize=14) # X-axis numbers
ax.tick_params(axis='y', labelsize=20) # Y-axis server names

# Customizing the y-axis labels
for label in ax.get_yticklabels():
    server_name = label.get_text()
    # Find the type for this server
    comm_type = df[df['MCP Server'] == server_name]['Communication method type'].values[0]
    # Set color
    label.set_color(type_colors[comm_type])
    label.set_fontweight('bold')

# Create a custom legend for the Communication Method Types
legend_handles = [mpatches.Patch(color=color, label=type_) for type_, color in type_colors.items()]

# Get existing handles/labels
handles, labels = ax.get_legend_handles_labels()

# Add a title to the first legend and increase font size
first_legend = ax.legend(handles, labels, title='Phase', loc='lower right', fontsize=18, title_fontsize=18)

# Add the second legend and increase font size
ax.add_artist(first_legend)
ax.legend(handles=legend_handles, title='Connection', loc='lower center', fontsize=18, title_fontsize=18)

# Increase X-label font size
plt.xlabel('Number of Tokens', fontsize=18)

plt.grid(axis='x', linestyle='--', alpha=0.7)
plt.tight_layout()

plt.savefig('mcp_token_usage_final.pdf', format='pdf')
# plt.savefig('mcp_token_usage_final.png')
plt.show()