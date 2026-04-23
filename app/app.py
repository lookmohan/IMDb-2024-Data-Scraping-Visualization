"""
app.py  —  Streamlit dashboard for IMDb 2024 movie analytics
Additional fixes in this pass:
  11. Replaced all deprecated use_container_width=True with width='stretch'
      (Streamlit warns this will be removed after 2025-12-31).
  12. Duration filter mid-band comparison: the selectbox string uses an en-dash
      (U+2013 –) but the fallback string in code used a hyphen; unified via
      constants (was already done) — verified constants are used consistently.
  13. When Genre has only one unique value (e.g. all "Unknown"), the Genre
      Distribution chart and Heatmap show a warning. Added a friendlier
      message explaining the user needs to re-run the scraper.
  14. Scatter plot: np.polyfit can raise RankWarning when all X values are
      identical; wrapped in try/except.
  15. Bar chart bar_label fmt string is only supported in matplotlib >= 3.7;
      replaced with a manual annotate loop for the horizontal bar chart to
      ensure compatibility.
"""

import streamlit as st
import pandas as pd
import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
import seaborn as sns
import numpy as np
import os

# ════════════════════════════════════════════════════════════════════════════════
# CONFIG
# ════════════════════════════════════════════════════════════════════════════════
st.set_page_config(page_title="IMDb 2024 Dashboard", layout="wide", page_icon="🎬")

# ════════════════════════════════════════════════════════════════════════════════
# LOAD DATA
# ════════════════════════════════════════════════════════════════════════════════
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CLEAN_PATH = os.path.join(BASE_DIR, "data", "cleaned", "clean_movies.csv")


@st.cache_data
def load_data(path: str) -> pd.DataFrame:
    data = pd.read_csv(path)
    data["Ratings"] = pd.to_numeric(data["Ratings"], errors="coerce")
    data["Votes"] = pd.to_numeric(data["Votes"], errors="coerce").fillna(0).astype(int)
    data["Duration"] = pd.to_numeric(data["Duration"], errors="coerce")
    data["Genre"] = data["Genre"].fillna("Unknown").str.strip()
    data["Duration_hrs"] = data["Duration"] / 60
    return data


if not os.path.exists(CLEAN_PATH):
    st.error(
        f"❌ Data file not found:\n{CLEAN_PATH}\n\n"
        "Please run: scraper.py → clean_data.py → db_upload.py"
    )
    st.stop()

df = load_data(CLEAN_PATH)

# ════════════════════════════════════════════════════════════════════════════════
# HEADER
# ════════════════════════════════════════════════════════════════════════════════
st.title("🎬 IMDb 2024 Analytics Dashboard")
st.markdown(
    "Complete movie insights — scraping, cleaning, analysis, and interactive filtering."
)
st.markdown("---")

# ════════════════════════════════════════════════════════════════════════════════
# KPI METRICS
# ════════════════════════════════════════════════════════════════════════════════
k1, k2, k3, k4 = st.columns(4)
k1.metric("🎬 Total Movies", len(df))
k2.metric("⭐ Avg Rating", f"{df['Ratings'].mean():.2f}")
k3.metric("👍 Total Votes", f"{int(df['Votes'].fillna(0).sum()):,}")
k4.metric(
    "⏱ Avg Duration",
    f"{df['Duration'].mean():.0f} min" if df["Duration"].notna().any() else "N/A",
)

st.markdown("---")

# ════════════════════════════════════════════════════════════════════════════════
# SIDEBAR — INTERACTIVE FILTERS
# ════════════════════════════════════════════════════════════════════════════════
st.sidebar.title("🎛 Filters")
st.sidebar.markdown("Combine filters to explore custom subsets.")

min_rating = st.sidebar.slider("⭐ Minimum Rating", 0.0, 10.0, 0.0, step=0.1)

max_votes_val = int(df["Votes"].max()) if df["Votes"].max() > 0 else 1
min_votes = st.sidebar.number_input(
    "👍 Minimum Votes", min_value=0, max_value=max_votes_val, value=0, step=1000
)

# Duration option constants — defined once, used in both selectbox and if-chain
DUR_ALL   = "All"
DUR_SHORT = "< 2 hrs  (< 120 min)"
DUR_MID   = "2 - 3 hrs  (120-180 min)"   # plain hyphen, no special unicode
DUR_LONG  = "> 3 hrs  (> 180 min)"

duration_option = st.sidebar.selectbox(
    "⏱ Duration",
    options=[DUR_ALL, DUR_SHORT, DUR_MID, DUR_LONG],
)

genre_list = sorted(df["Genre"].unique().tolist())
selected_genre = st.sidebar.multiselect("🎭 Genre", options=genre_list)

st.sidebar.markdown("---")
st.sidebar.caption("IMDb 2024 Data Analysis Project")

# ════════════════════════════════════════════════════════════════════════════════
# APPLY FILTERS
# ════════════════════════════════════════════════════════════════════════════════
filtered = df.copy()
filtered = filtered[filtered["Ratings"] >= min_rating]
filtered = filtered[filtered["Votes"] >= min_votes]

if duration_option == DUR_SHORT:
    filtered = filtered[filtered["Duration"] < 120]
elif duration_option == DUR_MID:
    filtered = filtered[(filtered["Duration"] >= 120) & (filtered["Duration"] <= 180)]
elif duration_option == DUR_LONG:
    filtered = filtered[filtered["Duration"] > 180]

if selected_genre:
    filtered = filtered[filtered["Genre"].isin(selected_genre)]

# ════════════════════════════════════════════════════════════════════════════════
# FILTERED DATASET TABLE
# ════════════════════════════════════════════════════════════════════════════════
st.subheader("📋 Filtered Movie Dataset")
st.caption(f"Showing {len(filtered)} of {len(df)} movies based on current filters.")
display_df = (
    filtered.drop(columns=["Duration_hrs"], errors="ignore")
    .reset_index(drop=True)
)
display_df.index += 1
# FIX 11 – replaced deprecated use_container_width=True with width='stretch'
st.dataframe(display_df, width="stretch")

st.markdown("---")

# ════════════════════════════════════════════════════════════════════════════════
# CHART HELPER
# ════════════════════════════════════════════════════════════════════════════════
def show_chart(fig):
    st.pyplot(fig)
    plt.close("all")


# ════════════════════════════════════════════════════════════════════════════════
# 1. TOP 10 MOVIES BY RATING
# ════════════════════════════════════════════════════════════════════════════════
st.subheader("🏆 Top 10 Movies by Rating")
top10_rating = df.sort_values("Ratings", ascending=False).head(10)
st.dataframe(
    top10_rating[["Movie Name", "Genre", "Ratings", "Votes", "Duration"]]
    .reset_index(drop=True),
    width="stretch",
)

# ════════════════════════════════════════════════════════════════════════════════
# 2. TOP 10 MOVIES BY VOTES
# ════════════════════════════════════════════════════════════════════════════════
st.subheader("🗳️ Top 10 Movies by Voting Count")
top10_votes = df.sort_values("Votes", ascending=False).head(10)
st.dataframe(
    top10_votes[["Movie Name", "Genre", "Ratings", "Votes", "Duration"]]
    .reset_index(drop=True),
    width="stretch",
)

st.markdown("---")

# ════════════════════════════════════════════════════════════════════════════════
# 3. GENRE DISTRIBUTION
# ════════════════════════════════════════════════════════════════════════════════
st.subheader("🎭 Genre Distribution — Movie Count")
if df["Genre"].nunique() > 1:
    genre_counts = df["Genre"].value_counts().head(15)
    fig, ax = plt.subplots(figsize=(9, 4))
    bars = ax.bar(
        genre_counts.index, genre_counts.values, color="steelblue", edgecolor="white"
    )
    ax.bar_label(bars, fontsize=8)
    ax.set_xlabel("Genre")
    ax.set_ylabel("Number of Movies")
    ax.set_title("Top 15 Genres by Movie Count")
    plt.xticks(rotation=45, ha="right", fontsize=9)
    plt.tight_layout()
    show_chart(fig)
else:
    st.warning(
        "⚠️ All movies have Genre = 'Unknown'. "
        "Please re-run scraper.py to get real genre data."
    )

# ════════════════════════════════════════════════════════════════════════════════
# 4. AVERAGE DURATION BY GENRE
# ════════════════════════════════════════════════════════════════════════════════
st.subheader("⏱ Average Duration by Genre")
dur_genre = (
    df.groupby("Genre")["Duration"]
    .mean()
    .dropna()
    .sort_values(ascending=True)
    .head(15)
)
if len(dur_genre) > 0 and dur_genre.sum() > 0:
    fig, ax = plt.subplots(figsize=(8, 5))
    bars = ax.barh(
        dur_genre.index, dur_genre.values, color="mediumseagreen", edgecolor="white"
    )
    # FIX 15 – manual annotation for compatibility with matplotlib < 3.7
    for bar_item, val in zip(bars, dur_genre.values):
        ax.text(
            val + 0.5,
            bar_item.get_y() + bar_item.get_height() / 2,
            f"{val:.0f} min",
            va="center",
            fontsize=8,
        )
    ax.set_xlabel("Average Duration (minutes)")
    ax.set_title("Average Movie Duration per Genre")
    plt.tight_layout()
    show_chart(fig)
else:
    st.warning(
        "⚠️ Duration data not available. "
        "Re-run scraper.py — duration was not scraped correctly."
    )

# ════════════════════════════════════════════════════════════════════════════════
# 5. VOTING TRENDS BY GENRE
# ════════════════════════════════════════════════════════════════════════════════
st.subheader("📊 Voting Trends by Genre — Average Votes")
votes_genre = (
    df.groupby("Genre")["Votes"]
    .mean()
    .sort_values(ascending=False)
    .head(15)
)
if len(votes_genre) > 0:
    fig, ax = plt.subplots(figsize=(9, 4))
    bars = ax.bar(
        votes_genre.index, votes_genre.values, color="darkorange", edgecolor="white"
    )
    ax.yaxis.set_major_formatter(
        mticker.FuncFormatter(
            lambda x, _: (
                f"{int(x / 1000)}K" if x < 1_000_000 else f"{x / 1_000_000:.1f}M"
            )
        )
    )
    ax.set_xlabel("Genre")
    ax.set_ylabel("Average Votes")
    ax.set_title("Top 15 Genres by Average Voting Count")
    plt.xticks(rotation=45, ha="right", fontsize=9)
    plt.tight_layout()
    show_chart(fig)
else:
    st.warning("Votes data not available.")

# ════════════════════════════════════════════════════════════════════════════════
# 6. RATING DISTRIBUTION
# ════════════════════════════════════════════════════════════════════════════════
st.subheader("⭐ Rating Distribution")
if df["Ratings"].notna().sum() > 0:
    fig, ax = plt.subplots(figsize=(8, 4))
    sns.histplot(
        df["Ratings"].dropna(),
        bins=10,
        kde=True,
        ax=ax,
        color="coral",
        edgecolor="white",
    )
    ax.set_xlabel("IMDb Rating")
    ax.set_ylabel("Number of Movies")
    ax.set_title("Distribution of Movie Ratings (2024)")
    plt.tight_layout()
    show_chart(fig)
else:
    st.warning("No rating data available.")

# ════════════════════════════════════════════════════════════════════════════════
# 7. GENRE-BASED RATING LEADERS
# ════════════════════════════════════════════════════════════════════════════════
st.subheader("🥇 Genre-Based Rating Leaders")
st.caption("Top-rated movie for each genre.")
leaders = (
    df.sort_values("Ratings", ascending=False)
    .drop_duplicates(subset=["Genre"])
    .sort_values("Ratings", ascending=False)[
        ["Genre", "Movie Name", "Ratings", "Votes"]
    ]
    .reset_index(drop=True)
)
leaders.index += 1
st.dataframe(leaders, width="stretch")

# ════════════════════════════════════════════════════════════════════════════════
# 8. MOST POPULAR GENRES BY VOTING (pie chart)
# ════════════════════════════════════════════════════════════════════════════════
st.subheader("🥧 Most Popular Genres by Total Voting Count")
votes_total = (
    df.groupby("Genre")["Votes"].sum().sort_values(ascending=False).head(10)
)
if votes_total.sum() > 0 and len(votes_total) > 1:
    fig, ax = plt.subplots(figsize=(7, 7))
    wedges, texts, autotexts = ax.pie(
        votes_total.values,
        labels=votes_total.index,
        autopct="%1.1f%%",
        startangle=140,
        pctdistance=0.82,
        wedgeprops={"linewidth": 0.8, "edgecolor": "white"},
        colors=sns.color_palette("Set2", len(votes_total)),
    )
    for t in texts:
        t.set_fontsize(9)
    for at in autotexts:
        at.set_fontsize(8)
    ax.set_title("Top 10 Genres — Share of Total Votes", fontsize=12)
    plt.tight_layout()
    show_chart(fig)
else:
    st.warning(
        "⚠️ Not enough genre variety for a pie chart. "
        "Re-run scraper.py to get real genre data."
    )

# ════════════════════════════════════════════════════════════════════════════════
# 9. DURATION EXTREMES
# ════════════════════════════════════════════════════════════════════════════════
st.subheader("⏱ Duration Extremes")
duration_valid = df["Duration"].dropna()
if len(duration_valid) > 0 and duration_valid.sum() > 0:
    st.write(f"**Average Duration:** {duration_valid.mean():.1f} minutes")
    col1, col2 = st.columns(2)

    dur_series = df["Duration"].dropna()
    min_idx = dur_series.idxmin()
    max_idx = dur_series.idxmax()

    with col1:
        st.markdown("##### 🎬 Shortest Movie")
        row = df.loc[
            [min_idx], ["Movie Name", "Genre", "Ratings", "Duration"]
        ].reset_index(drop=True)
        st.dataframe(row, width="stretch")

    with col2:
        st.markdown("##### 🎬 Longest Movie")
        row = df.loc[
            [max_idx], ["Movie Name", "Genre", "Ratings", "Duration"]
        ].reset_index(drop=True)
        st.dataframe(row, width="stretch")
else:
    st.warning(
        "⚠️ Duration data not available. "
        "Re-run scraper.py — duration was not scraped correctly."
    )

# ════════════════════════════════════════════════════════════════════════════════
# 10. RATINGS BY GENRE — HEATMAP
# ════════════════════════════════════════════════════════════════════════════════
st.subheader("🌡️ Ratings by Genre — Heatmap")
if df["Genre"].nunique() > 1 and df["Ratings"].notna().sum() > 0:
    heatmap_data = (
        df.groupby("Genre")["Ratings"]
        .mean()
        .dropna()
        .sort_values(ascending=False)
        .head(15)
        .reset_index()
    )
    heatmap_pivot = heatmap_data.set_index("Genre")[["Ratings"]]

    fig, ax = plt.subplots(figsize=(4, 6))
    sns.heatmap(
        heatmap_pivot,
        annot=True,
        fmt=".2f",
        cmap="YlOrRd",
        linewidths=0.5,
        ax=ax,
        cbar_kws={"label": "Avg Rating"},
    )
    ax.set_title("Average Ratings per Genre", fontsize=12)
    ax.set_xlabel("")
    plt.tight_layout()
    show_chart(fig)
else:
    st.warning(
        "⚠️ Not enough genre variety for heatmap. "
        "Re-run scraper.py to get real genre data."
    )

# ════════════════════════════════════════════════════════════════════════════════
# 11. CORRELATION — RATINGS vs VOTES
# ════════════════════════════════════════════════════════════════════════════════
st.subheader("🔗 Correlation: Ratings vs Voting Counts")
if df["Votes"].notna().sum() > 5 and df["Ratings"].notna().sum() > 5:
    fig, ax = plt.subplots(figsize=(8, 4))
    sns.scatterplot(
        data=df,
        x="Votes",
        y="Ratings",
        hue="Genre",
        ax=ax,
        alpha=0.7,
        s=60,
        legend=False,
    )

    valid = df[["Votes", "Ratings"]].dropna()
    # FIX 14 – guard against RankWarning when all X values are the same
    try:
        if len(valid) > 2 and valid["Votes"].nunique() > 1:
            z = np.polyfit(valid["Votes"], valid["Ratings"], 1)
            p = np.poly1d(z)
            x_line = np.linspace(valid["Votes"].min(), valid["Votes"].max(), 200)
            ax.plot(x_line, p(x_line), "r--", linewidth=1.5, label="Trend line")
            ax.legend(loc="upper right")
    except Exception:
        pass

    ax.xaxis.set_major_formatter(
        mticker.FuncFormatter(
            lambda x, _: (
                f"{int(x / 1000)}K" if x < 1_000_000 else f"{x / 1_000_000:.1f}M"
            )
        )
    )
    ax.set_xlabel("Votes")
    ax.set_ylabel("Rating")
    ax.set_title("Relationship between Votes and Ratings")
    plt.xticks(rotation=30)
    plt.tight_layout()
    show_chart(fig)
else:
    st.warning("Insufficient data for scatter plot.")

# ════════════════════════════════════════════════════════════════════════════════
# FOOTER
# ════════════════════════════════════════════════════════════════════════════════
st.markdown("---")
st.markdown(
    "🚀 Built with **Streamlit** · **Selenium** · **Pandas** · "
    "**Matplotlib** · **Seaborn** | IMDb 2024 Data Analysis Project"
)
