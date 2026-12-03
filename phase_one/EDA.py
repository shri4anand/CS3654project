#%% EDA analysis for Hotel booking demand
# Dataset: https://www.kaggle.com/datasets/jessemostipak/hotel-booking-demand
# "Hotel booking demand datasets" (2019), Data in Brief
import os
import kagglehub
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
from scipy import stats
from prettytable import PrettyTable

# all figures get saved here for the report
os.makedirs('figures', exist_ok=True)

# same colors for the same thing in every plot
status_colors = {'Kept': '#257de0', 'Canceled': '#f47230'}
hotel_colors = {'City Hotel': '#6a4ce2', 'Resort Hotel': '#00b894'}
status_order = ['Kept', 'Canceled']
hotel_order = ['City Hotel', 'Resort Hotel']

#%% loading data
dataset_path = 'jessemostipak/hotel-booking-demand'

local_path = kagglehub.dataset_download(dataset_path)
df = pd.read_csv(local_path + "/hotel_bookings.csv")

print(df.shape)
print(df.head())

#%% Table 1: overview of every column
table = PrettyTable(['Column', 'Type', 'Missing', 'Missing %', 'Unique'])
table.title = 'Table 1: Dataset Overview'

for col in df.columns:
    missing = df[col].isna().sum()
    table.add_row([col, df[col].dtype, missing, f"{missing / len(df) * 100:.2f}", df[col].nunique()])

print(table)

#%% Bit of clean up
# only what the plots need, the real cleaning happens in the backend
df['children'] = df['children'].fillna(0).astype(int)
df['country'] = df['country'].fillna('Unknown')

# readable label for legends instead of 0 / 1
df['status'] = np.where(df['is_canceled'] == 1, 'Canceled', 'Kept')

# combine the 3 arrival columns into one date
df['arrival_date'] = pd.to_datetime(
    df['arrival_date_year'].astype(str) + '-' + df['arrival_date_month'] + '-' + df['arrival_date_day_of_month'].astype(str),
    format='%Y-%B-%d'
)

df['total_nights'] = df['stays_in_weekend_nights'] + df['stays_in_week_nights']
df['total_guests'] = df['adults'] + df['children'] + df['babies']

# these two record what happened to the booking, so they leak the label
df = df.drop(columns=['reservation_status', 'reservation_status_date'])

# a few broken rows (negative price, one booking at 5400/night, 0 guests) squash the axes
df = df[(df['adr'] >= 0) & (df['adr'] < 1000) & (df['total_guests'] > 0)]
print(f"Rows after removing broken rows: {len(df)}")

numeric_cols = ['lead_time', 'adr', 'total_nights', 'total_guests', 'booking_changes',
                'previous_cancellations', 'days_in_waiting_list',
                'required_car_parking_spaces', 'total_of_special_requests']

# some plots are too dense with 119k points, so they use a sample
sample = df.sample(5000, random_state=5764)

#%% Table 2: summary statistics
table = PrettyTable(['Feature', 'Mean', 'Std', 'Min', 'Median', 'Max'])
table.title = 'Table 2: Summary Statistics'

for col in numeric_cols:
    table.add_row([col, f"{df[col].mean():.2f}", f"{df[col].std():.2f}", f"{df[col].min():.2f}",
                   f"{df[col].median():.2f}", f"{df[col].max():.2f}"])

print(table)

#%% Table 3: cancellations per hotel
table = PrettyTable(['Hotel', 'Bookings', 'Canceled', 'Cancel Rate %', 'Mean ADR', 'Mean Lead Time'])
table.title = 'Table 3: Cancellations by Hotel'

for hotel in hotel_order:
    h = df[df['hotel'] == hotel]
    table.add_row([hotel, len(h), h['is_canceled'].sum(), f"{h['is_canceled'].mean() * 100:.2f}",
                   f"{h['adr'].mean():.2f}", f"{h['lead_time'].mean():.2f}"])

print(table)

#%% Fig 1: Line plot of weekly bookings
plt.figure(figsize=(12, 5))

for hotel in hotel_order:
    weekly = df[df['hotel'] == hotel].set_index('arrival_date').resample('W').size()
    plt.plot(weekly.index, weekly.values, label=hotel, color=hotel_colors[hotel], linewidth=2)

plt.title('Weekly Bookings by Arrival Date')
plt.xlabel('Arrival Date')
plt.ylabel('Number of Bookings')
plt.legend(title='Hotel')
plt.grid(alpha=0.3)
plt.tight_layout()
plt.savefig('figures/fig01_line_weekly_bookings.png', dpi=200)
plt.show()

#%% Fig 2: Grouped bar plot of market segment
segment = df.groupby(['market_segment', 'status']).size().unstack(fill_value=0)[status_order]
segment = segment.loc[segment.sum(axis=1).sort_values(ascending=False).index]

ax = segment.plot(kind='bar', figsize=(12, 6), color=[status_colors[s] for s in status_order], width=0.8)

# put the count on top of every bar
for bars in ax.containers:
    ax.bar_label(bars, fmt='%d', fontsize=8)

plt.title('Bookings by Market Segment and Status')
plt.xlabel('Market Segment')
plt.ylabel('Number of Bookings')
plt.xticks(rotation=30)
plt.legend(title='Status')
plt.grid(alpha=0.3)
plt.tight_layout()
plt.savefig('figures/fig02_grouped_bar_market_segment.png', dpi=200)
plt.show()

print((segment['Canceled'] / segment.sum(axis=1) * 100).round(2).sort_values(ascending=False))

#%% Fig 3: Stacked bar plot of the top 10 countries
top_countries = df['country'].value_counts().head(10).index

country = df[df['country'].isin(top_countries)].groupby(['country', 'status']).size().unstack(fill_value=0)[status_order]
country = country.loc[country.sum(axis=1).sort_values().index]

ax = country.plot(kind='barh', stacked=True, figsize=(11, 6), color=[status_colors[s] for s in status_order])

# total at the end of each bar
for i, total in enumerate(country.sum(axis=1)):
    ax.text(total + 300, i, f"{total}", va='center', fontsize=9)

plt.title('Top 10 Countries, Stacked by Status')
plt.xlabel('Number of Bookings')
plt.ylabel('Country')
plt.legend(title='Status')
plt.grid(alpha=0.3)
plt.tight_layout()
plt.savefig('figures/fig03_stacked_bar_countries.png', dpi=200)
plt.show()

print((country['Canceled'] / country.sum(axis=1) * 100).round(2).sort_values(ascending=False))

#%% Fig 4: Count plot of deposit type
plt.figure(figsize=(10, 5))
ax = sns.countplot(data=df, x='deposit_type', hue='status', hue_order=status_order, palette=status_colors,
                   order=df['deposit_type'].value_counts().index)

for bars in ax.containers:
    ax.bar_label(bars, fmt='%d')

plt.title('Bookings by Deposit Type and Status')
plt.xlabel('Deposit Type')
plt.ylabel('Number of Bookings')
plt.legend(title='Status')
plt.grid(alpha=0.3)
plt.tight_layout()
plt.savefig('figures/fig04_count_deposit_type.png', dpi=200)
plt.show()

print((df.groupby('deposit_type')['is_canceled'].mean() * 100).round(2))

#%% Fig 5: Pie chart of cancellations
fig, axes = plt.subplots(1, 3, figsize=(15, 5))

groups = [('All Bookings', df), ('City Hotel', df[df['hotel'] == 'City Hotel']),
          ('Resort Hotel', df[df['hotel'] == 'Resort Hotel'])]

for ax, (name, data) in zip(axes, groups):
    counts = data['status'].value_counts()[status_order]
    ax.pie(counts, labels=status_order, colors=[status_colors[s] for s in status_order],
           autopct='%1.2f%%', startangle=90)
    ax.set_title(name)

fig.suptitle('Share of Canceled vs Kept Bookings', fontsize=14)
fig.legend(status_order, title='Status', loc='lower center', ncol=2)
plt.tight_layout(rect=(0, 0.08, 1, 0.95))
plt.savefig('figures/fig05_pie_cancellations.png', dpi=200)
plt.show()

#%% Fig 6: Histogram with KDE of lead time
plt.figure(figsize=(11, 5))
sns.histplot(df['lead_time'], bins=60, kde=True, color=status_colors['Kept'], label='Lead Time')
plt.axvline(df['lead_time'].median(), color='black', linestyle='--', label=f"Median = {df['lead_time'].median():.2f} days")

plt.title('Distribution of Lead Time')
plt.xlabel('Lead Time (days)')
plt.ylabel('Number of Bookings')
plt.legend()
plt.grid(alpha=0.3)
plt.tight_layout()
plt.savefig('figures/fig06_hist_kde_lead_time.png', dpi=200)
plt.show()

print(f"mean = {df['lead_time'].mean():.2f}, median = {df['lead_time'].median():.2f}, skew = {df['lead_time'].skew():.2f}")

#%% Fig 7: Density plot of ADR by hotel
plt.figure(figsize=(11, 5))

for hotel in hotel_order:
    sns.kdeplot(df.loc[df['hotel'] == hotel, 'adr'], fill=True, alpha=0.3, color=hotel_colors[hotel],
                label=hotel, clip=(0, None))

plt.title('Density of Average Daily Rate (ADR) by Hotel')
plt.xlabel('ADR (EUR per night)')
plt.ylabel('Density')
plt.legend(title='Hotel')
plt.grid(alpha=0.3)
plt.tight_layout()
plt.savefig('figures/fig07_density_adr_by_hotel.png', dpi=200)
plt.show()

print(df.groupby('hotel')['adr'].describe().round(2))

#%% Fig 8: Pair plot
grid = sns.pairplot(sample, vars=['lead_time', 'adr', 'total_nights', 'total_of_special_requests'],
                    hue='status', hue_order=status_order, palette=status_colors,
                    corner=True, height=2.4, plot_kws={'alpha': 0.35, 's': 12})

for ax in grid.axes.flat:
    if ax is not None:
        ax.grid(alpha=0.3)

grid.legend.set_title('Status')
plt.suptitle('Pair Plot of Key Features (5,000 sample)', y=1.02)
plt.savefig('figures/fig08_pairplot.png', dpi=200, bbox_inches='tight')
plt.show()

#%% Fig 9: Correlation heatmap
corr = df[numeric_cols + ['is_canceled']].corr()

plt.figure(figsize=(11, 9))
sns.heatmap(corr, annot=True, fmt='.2f', cmap='vlag', vmin=-1, vmax=1, center=0, square=True,
            cbar_kws={'label': 'Pearson Correlation'})

plt.title('Correlation Heatmap of Numerical Features')
plt.xlabel('Feature')
plt.ylabel('Feature')
plt.xticks(rotation=45, ha='right')
plt.tight_layout()
plt.savefig('figures/fig09_correlation_heatmap.png', dpi=200)
plt.show()

print(corr['is_canceled'].drop('is_canceled').round(2).sort_values(key=abs, ascending=False))

#%% Fig 10: QQ plots
fig, axes = plt.subplots(1, 2, figsize=(13, 5))

stats.probplot(sample['adr'], dist='norm', plot=axes[0])
axes[0].set_title('QQ Plot of ADR')

stats.probplot(np.log1p(sample['lead_time']), dist='norm', plot=axes[1])
axes[1].set_title('QQ Plot of log(1 + Lead Time)')

for ax in axes:
    ax.get_lines()[0].set(color=status_colors['Kept'], markersize=3, alpha=0.5, label='Sample Quantiles')
    ax.get_lines()[1].set(color=status_colors['Canceled'], label='Normal Line')
    ax.set_xlabel('Theoretical Quantiles')
    ax.set_ylabel('Sample Quantiles')
    ax.legend()
    ax.grid(alpha=0.3)

fig.suptitle('Normality Check (5,000 sample)', fontsize=14)
plt.tight_layout()
plt.savefig('figures/fig10_qq_plots.png', dpi=200)
plt.show()

#%% Fig 11: Box plot of lead time by status
plt.figure(figsize=(9, 6))
sns.boxplot(data=df, x='status', y='lead_time', hue='status', order=status_order, hue_order=status_order,
            palette=status_colors, width=0.5, legend=True)

plt.title('Lead Time by Booking Status')
plt.xlabel('Booking Status')
plt.ylabel('Lead Time (days)')
plt.legend(title='Status')
plt.grid(alpha=0.3)
plt.tight_layout()
plt.savefig('figures/fig11_box_lead_time.png', dpi=200)
plt.show()

print(df.groupby('status')['lead_time'].describe().round(2))

#%% Fig 12: Violin plot of ADR by hotel and status
plt.figure(figsize=(11, 6))
sns.violinplot(data=df, x='hotel', y='adr', hue='status', split=True, order=hotel_order,
               hue_order=status_order, palette=status_colors, inner='quart', cut=0)

plt.title('ADR by Hotel and Status')
plt.xlabel('Hotel')
plt.ylabel('ADR (EUR per night)')
plt.legend(title='Status')
plt.grid(alpha=0.3)
plt.tight_layout()
plt.savefig('figures/fig12_violin_adr.png', dpi=200)
plt.show()

#%% Fig 13: Area plot of monthly bookings by customer type
monthly = df.set_index('arrival_date').groupby('customer_type').resample('MS').size().unstack(level=0, fill_value=0)
monthly = monthly[monthly.sum().sort_values(ascending=False).index]

monthly.plot(kind='area', stacked=True, figsize=(12, 5.5), color=['#257de0', '#f47230', '#00b894', '#f2a600'], alpha=0.85)

plt.title('Monthly Bookings by Customer Type')
plt.xlabel('Arrival Month')
plt.ylabel('Number of Bookings')
plt.legend(title='Customer Type', loc='upper left', bbox_to_anchor=(1.01, 1))
plt.grid(alpha=0.3)
plt.tight_layout()
plt.savefig('figures/fig13_area_customer_type.png', dpi=200)
plt.show()

print((df['customer_type'].value_counts(normalize=True) * 100).round(2))

#%% Fig 14a: Joint plot (scatter) of lead time vs ADR
grid = sns.jointplot(data=sample, x='lead_time', y='adr', hue='status', hue_order=status_order,
                     palette=status_colors, kind='scatter', height=7, joint_kws={'alpha': 0.4, 's': 14})

grid.ax_joint.grid(alpha=0.3)
grid.set_axis_labels('Lead Time (days)', 'ADR (EUR per night)')
grid.ax_joint.legend(title='Status')
grid.ax_joint.set_xlim(-10, 650)
plt.suptitle('Lead Time vs ADR (Scatter)', y=1.02)
plt.savefig('figures/fig14a_joint_scatter.png', dpi=200, bbox_inches='tight')
plt.show()

r, p = stats.pearsonr(df['lead_time'], df['adr'])
print(f"Pearson r = {r:.2f}, p = {p:.2f}")

#%% Fig 14b: Joint plot (KDE) of lead time vs ADR
grid = sns.jointplot(data=sample, x='lead_time', y='adr', hue='status', hue_order=status_order,
                     palette=status_colors, kind='kde', height=7, fill=True, alpha=0.5,
                     joint_kws={'clip': ((0, None), (0, None))}, marginal_kws={'clip': (0, None)})

grid.ax_joint.grid(alpha=0.3)
grid.ax_joint.set_xlim(0, 500)
grid.ax_joint.set_ylim(0, 300)
grid.set_axis_labels('Lead Time (days)', 'ADR (EUR per night)')
grid.ax_joint.get_legend().set_title('Status')
plt.suptitle('Lead Time vs ADR (KDE)', y=1.02)
plt.savefig('figures/fig14b_joint_kde.png', dpi=200, bbox_inches='tight')
plt.show()

#%% Fig 15: 3D scatter of lead time, ADR and nights
fig = plt.figure(figsize=(10, 8))
ax = fig.add_subplot(projection='3d')

for s in status_order:
    d = sample[(sample['status'] == s) & (sample['total_nights'] <= 21)]
    ax.scatter(d['lead_time'], d['adr'], d['total_nights'], s=8, alpha=0.45, color=status_colors[s], label=s)

ax.set_title('Lead Time, ADR and Length of Stay')
ax.set_xlabel('Lead Time (days)')
ax.set_ylabel('ADR (EUR per night)')
ax.set_zlabel('Total Nights')
ax.legend(title='Status')
ax.view_init(elev=22, azim=-55)
plt.tight_layout()
plt.savefig('figures/fig15_3d_scatter.png', dpi=200)
plt.show()

#%% Fig 16: Contour plot of lead time vs ADR
# estimate the 2D density on a grid, then draw its contours
kde = stats.gaussian_kde([sample['lead_time'], sample['adr']])
x, y = np.meshgrid(np.linspace(0, 400, 150), np.linspace(0, 250, 150))
z = kde([x.ravel(), y.ravel()]).reshape(x.shape)

plt.figure(figsize=(10, 7))
plt.contourf(x, y, z * 1e5, levels=15, cmap='Blues')
plt.colorbar(label='Density (x 1e-5)', format='%.2f')
plt.contour(x, y, z * 1e5, levels=8, colors='black', linewidths=0.6)

plt.title('Contour Plot of Lead Time vs ADR')
plt.xlabel('Lead Time (days)')
plt.ylabel('ADR (EUR per night)')
plt.grid(alpha=0.3)
plt.tight_layout()
plt.savefig('figures/fig16_contour.png', dpi=200)
plt.show()

#%% Fig 17: Subplots, who cancels?
df['lead_bucket'] = pd.cut(df['lead_time'], [-1, 7, 30, 90, 180, 365, 800],
                           labels=['0-7', '8-30', '31-90', '91-180', '181-365', '365+'])
df['guest_type'] = np.where(df['is_repeated_guest'] == 1, 'Repeat Guest', 'New Guest')
overall = df['is_canceled'].mean() * 100

fig, axes = plt.subplots(2, 2, figsize=(15, 10))
panels = [('deposit_type', 'By Deposit Type', 'Deposit Type'),
          ('lead_bucket', 'By Lead Time', 'Lead Time (days)'),
          ('market_segment', 'By Market Segment', 'Market Segment'),
          ('guest_type', 'New vs Repeat Guests', 'Guest Type')]

for ax, (col, title, xlabel) in zip(axes.flat, panels):
    groups = df.groupby(col, observed=True)['is_canceled']
    rate = groups.mean()[groups.size() >= 100] * 100   # skip tiny groups like 'Undefined' (2 rows)
    if col != 'lead_bucket':
        rate = rate.sort_values(ascending=False)

    bars = ax.bar(rate.index.astype(str), rate.values, color=status_colors['Canceled'], label='Cancel Rate')
    ax.bar_label(bars, fmt='%.2f%%', fontsize=9)
    ax.axhline(overall, color='black', linestyle='--', label=f'Overall = {overall:.2f}%')

    ax.set_title(title)
    ax.set_xlabel(xlabel)
    ax.set_ylabel('Cancellation Rate (%)')
    ax.tick_params(axis='x', rotation=25)
    ax.legend()
    ax.grid(alpha=0.3)

fig.suptitle('Who Cancels? Cancellation Rate Across Booking Attributes', fontsize=15)
plt.tight_layout()
plt.savefig('figures/fig17_subplots_who_cancels.png', dpi=200)
plt.show()
