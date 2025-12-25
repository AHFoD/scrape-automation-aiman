# NAV Dashboard

A Streamlit dashboard to display Public Mutual fund NAV (Net Asset Value) prices with real-time scraping.

## Features

- 📊 Current NAV prices table
- 📈 NAV changes with color-coded indicators (green for up, red for down)
- 🔄 One-click refresh to fetch latest data
- 📉 Analysis metrics (average NAV, highest NAV, funds up/down)
- ⏰ Last update timestamp

## Local Setup

### Prerequisites

- Python 3.8+
- ChromeDriver (for Selenium)

### Installation

1. Clone the repository:
```bash
git clone <your-repo-url>
cd scrape-automation-aiman
```

2. Install ChromeDriver (macOS):
```bash
brew install --cask chromedriver
```

3. Install dependencies:
```bash
pip install -r requirements.txt
```

4. Run the dashboard:
```bash
streamlit run app.py
```

The dashboard will open at `http://localhost:8501`

## Usage

1. Click **"🔄 Refresh NAV Data"** button to fetch latest prices
2. View current NAV prices in the left column
3. Check NAV changes in the right column (sorted by percentage change)
4. Review analysis metrics below

## Deployment

### Option 1: Streamlit Cloud (Recommended, Free)

1. Push code to GitHub
2. Go to [streamlit.cloud](https://streamlit.cloud)
3. Click "New app"
4. Select your GitHub repo
5. Done! 🎉

**Cost**: Free (generous free tier)

### Option 2: Railway or Other Platforms

See their docs for Python/Streamlit deployment.

## How it Works

1. **Scraper** (`scraper_simple.py`):
   - Uses Selenium to fetch NAV data from Public Mutual
   - Saves data to `today_nav.csv`
   - Compares with baseline and saves changes to `nav_changes.csv`

2. **Dashboard** (`app.py`):
   - Displays current NAV prices from CSV
   - Shows changes from previous baseline
   - Runs scraper on demand via refresh button

3. **Data Files**:
   - `today_nav.csv` – Latest scraped data
   - `current_nav.csv` – Baseline for comparison
   - `nav_changes.csv` – Detected changes

## Scheduling Automated Scrapes

To run scrapes automatically (e.g., daily at 9 AM), use **GitHub Actions**:

1. Create `.github/workflows/scrape.yml`:
```yaml
name: Daily NAV Scrape
on:
  schedule:
    - cron: '0 9 * * *'  # Daily at 9 AM UTC

jobs:
  scrape:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v2
      - uses: actions/setup-python@v2
        with:
          python-version: '3.9'
      - run: pip install -r requirements.txt
      - run: python scraper_simple.py
      - run: |
          git config user.email "action@github.com"
          git config user.name "GitHub Action"
          git add -A
          git commit -m "Update NAV data" || true
          git push
```

2. Commit and push. GitHub will automatically run the scraper on schedule.

## Troubleshooting

**"No such file or directory" error when refreshing**
- Ensure `scraper_simple.py` is in the same directory as `app.py`

**Selenium errors**
- Verify ChromeDriver is installed: `which chromedriver`
- Update ChromeDriver to match your Chrome version

**NAV data not showing**
- Click refresh button to fetch data
- Check that `today_nav.csv` was created

## Requirements

See `requirements.txt` for full list:
- `streamlit` – Dashboard framework
- `pandas` – Data processing
- `selenium` – Web scraping
- `requests` – HTTP requests

## License

MIT
