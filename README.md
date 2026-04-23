# 🎬 IMDb 2024 Data Scraping & Visualization

A complete end-to-end data analytics project that scrapes IMDb's 2024 movie list,
cleans and organises the data genre-wise, stores it in a portable SQLite database,
and presents 11 interactive visualisations through a Streamlit dashboard.

---

## 📌 Project Overview

| Item | Detail |
|------|--------|
| **Domain** | Entertainment / Data Analytics |
| **Tools** | Python · Selenium · Pandas · SQLAlchemy · Streamlit · Matplotlib · Seaborn |
| **Database** | SQLite via SQLAlchemy (swap URL for PostgreSQL / MySQL in production) |
| **Data Source** | [IMDb 2024 Feature Films](https://www.imdb.com/search/title/?title_type=feature&release_date=2024-01-01,2024-12-31) |

---

## 📁 Project Structure

```
imdb-2024-project/
│
├── data/
│   ├── raw/
│   │   ├── movies_2024.csv          ← Master raw CSV (all movies)
│   │   └── genre_wise/              ← One CSV per genre (raw)
│   │       ├── Action.csv
│   │       ├── Drama.csv
│   │       └── ...
│   └── cleaned/
│       ├── clean_movies.csv         ← Master cleaned CSV
│       └── genre_wise/              ← One CSV per genre (cleaned)
│           ├── Action_clean.csv
│           └── ...
│
├── scripts/
│   ├── scraper.py                   ← Selenium scraper
│   ├── clean_data.py                ← Data cleaning + genre merge
│   └── db_upload.py                 ← SQLAlchemy DB upload
│
├── app/
│   └── app.py                       ← Streamlit dashboard
│
├── database/
│   └── movies.db                    ← SQLite database (auto-created)
│
├── requirements.txt
└── README.md
```

---

## ⚙️ Setup & Installation

### 1. Clone the repository
```bash
git clone https://github.com/<your-username>/imdb-2024-project.git
cd imdb-2024-project
```

### 2. Create and activate a virtual environment
```bash
python -m venv venv

# Windows
venv\Scripts\activate

# macOS / Linux
source venv/bin/activate
```

### 3. Install dependencies
```bash
pip install -r requirements.txt
```

### 4. ChromeDriver setup
- Download [ChromeDriver](https://chromedriver.chromium.org/downloads) that matches
  your installed Chrome version.
- **Option A (recommended):** Add ChromeDriver to your system `PATH`.
- **Option B:** Place `chromedriver.exe` in the project root folder.

> **Tip:** Run `google-chrome --version` (or check Chrome → Help → About) to find
> your Chrome version before downloading ChromeDriver.

---

## 🚀 Execution — Step by Step

Run each script **in order** from the project root directory:

### Step 1 — Scrape IMDb
```bash
python scripts/scraper.py
```
What it does:
- Opens Chrome, loads IMDb 2024 feature films page.
- Scrolls and clicks "Load more" 5 times (~250–300 movies).
- Extracts: Movie Name, Genre, Rating, Votes, Duration.
- Saves `data/raw/movies_2024.csv` (master).
- Saves one CSV per genre in `data/raw/genre_wise/`.

### Step 2 — Clean the Data
```bash
python scripts/clean_data.py
```
What it does:
- Merges all genre-wise raw CSVs into one DataFrame.
- Parses Duration (`"2h 15m"` → `135` minutes).
- Parses Votes (`"1.2K"` → `1200`, `"3.5M"` → `3500000`).
- Drops rows missing a rating or movie name, removes duplicates.
- Saves `data/cleaned/clean_movies.csv` and `data/cleaned/genre_wise/`.

### Step 3 — Upload to Database
```bash
python scripts/db_upload.py
```
What it does:
- Loads the cleaned CSV into SQLite via SQLAlchemy.
- Creates/replaces `database/movies.db` with table `movies`.
- Prints top-5 movies and genre counts as a quick verification.

### Step 4 — Launch the Dashboard
```bash
streamlit run app/app.py
```
Opens at **http://localhost:8501**

---

## 📊 Dashboard Features

### Visualisations
| # | Title | Chart Type |
|---|-------|------------|
| 1 | Top 10 Movies by Rating | Table |
| 2 | Top 10 Movies by Votes | Table |
| 3 | Genre Distribution | Bar Chart |
| 4 | Average Duration by Genre | Horizontal Bar Chart |
| 5 | Voting Trends by Genre | Bar Chart |
| 6 | Rating Distribution | Histogram + KDE |
| 7 | Genre-Based Rating Leaders | Table |
| 8 | Most Popular Genres by Voting | Pie Chart |
| 9 | Duration Extremes (shortest / longest) | Metric Cards + Table |
| 10 | Ratings by Genre | Heatmap |
| 11 | Ratings vs Votes Correlation | Scatter + Trend Line |

### Interactive Sidebar Filters (combinable)
| Filter | Type | Example |
|--------|------|---------|
| ⭐ Minimum Rating | Slider (0 – 10) | `>= 7.5` |
| 👍 Minimum Votes | Number input | `>= 50 000` |
| ⏱ Duration | Dropdown | `2 – 3 hrs` |
| 🎭 Genre | Multi-select | `Action`, `Drama` |

The filtered result is shown as a live DataFrame above all charts.

---

## 🗂️ Dataset Columns

| Column | Type | Description |
|--------|------|-------------|
| Movie Name | string | Title of the movie |
| Genre | string | Primary genre scraped from IMDb |
| Ratings | float | IMDb rating (0 – 10) |
| Votes | int | Number of user votes |
| Duration | float | Runtime in minutes |

---

## 📋 Business Use Cases Covered

1. **Top-Rated Movies** — highest ratings + significant voting engagement
2. **Genre Analysis** — distribution of movies across genres
3. **Duration Insights** — average runtime per genre
4. **Voting Patterns** — genres with highest average votes
5. **Popular Genres** — genres with most movies
6. **Rating Distribution** — histogram of all movie ratings
7. **Genre vs Ratings** — average rating per genre (heatmap)
8. **Duration Extremes** — shortest and longest movies
9. **Top-Voted Movies** — top 10 by total vote count
10. **Interactive Filtering** — real-time filter by rating, votes, duration, genre

---

## 🔧 Tech Stack

| Layer | Technology |
|-------|-----------|
| Language | Python 3.10+ |
| Scraping | Selenium WebDriver |
| Data Processing | Pandas, NumPy |
| Database | SQLite via SQLAlchemy |
| Visualisation | Matplotlib, Seaborn |
| Dashboard | Streamlit |

---

## 🛠️ Switching to PostgreSQL or MySQL

In `scripts/db_upload.py`, replace the engine line:

```python
# PostgreSQL
engine = create_engine("postgresql://user:password@localhost:5432/imdb2024")

# MySQL
engine = create_engine("mysql+pymysql://user:password@localhost:3306/imdb2024")
```

---

## 📌 Coding Standards

- Follows [PEP 8](https://www.python.org/dev/peps/pep-0008/) style guidelines.
- All file paths use `os.path` for cross-platform portability (Windows / macOS / Linux).
- Modular functions with docstrings for every data-transformation helper.
- `@st.cache_data` used in the dashboard to avoid redundant CSV reloads.

---

## ❓ Troubleshooting

| Issue | Solution |
|-------|----------|
| `SessionNotCreatedException` | ChromeDriver version doesn't match Chrome — re-download matching driver |
| `clean_movies.csv not found` | Run `scraper.py` then `clean_data.py` before launching the app |
| IMDb returns 0 movies | IMDb may have blocked the request — wait a few minutes and retry |
| `[Movie Name] syntax error` in DB | Ensure you are on the latest `db_upload.py` (uses double-quote identifiers) |
| Streamlit widget reloads CSV repeatedly | Ensure `@st.cache_data` is present on `load_data()` in `app.py` |

---

*Built as part of the IMDb 2024 Data Analytics capstone project.*
