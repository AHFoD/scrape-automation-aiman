# NAV Dashboard - Full Stack

A complete web application for monitoring Public Mutual fund NAV prices with real-time data, built with Python scraper, Supabase, and Next.js frontend.

## 🏗️ Architecture

```
┌─────────────────────────────┐
│    Python Scraper           │
│  - Selenium-based           │
│  - Runs daily via GitHub    │
│  - Saves to Supabase        │
└──────────────┬──────────────┘
               │
               ▼
        ┌──────────────┐
        │   Supabase   │
        │  PostgreSQL  │
        │   Database   │
        └──────────────┘
               │
               ▼
┌─────────────────────────────┐
│    Next.js Frontend         │
│  - Real-time updates        │
│  - Search & sorting         │
│  - Analytics metrics        │
│  - Deployed on Vercel       │
└─────────────────────────────┘
```

## ✨ Features

- **Daily Scraping**: Automated daily NAV data collection via GitHub Actions
- **Real-time Dashboard**: Live data updates with Supabase subscriptions
- **Fund Search**: Find funds by name or abbreviation
- **Change Tracking**: Visual indicators for NAV changes (green/red)
- **Analytics**: Average, highest, and lowest NAV metrics
- **Responsive Design**: Works on desktop, tablet, and mobile
- **Zero Cost**: Free tier across all services

## 🚀 Quick Start

### Prerequisites
- Node.js 18+ (for frontend)
- Python 3.11+ (for scraper)
- GitHub account (for automation)
- Supabase account (free)

### Setup

1. **Clone the repo**
```bash
git clone <your-repo>
cd scrape-automation-aiman
```

2. **Set up Supabase**
   - Create account at [supabase.com](https://supabase.com)
   - Create project and run SQL schema (see `supabase-schema.sql`)
   - Get your credentials

3. **Configure scraper**
```bash
cp .env.example .env.local
# Fill in your Supabase credentials
```

4. **Deploy frontend**
   - See [DEPLOYMENT.md](./DEPLOYMENT.md) for Vercel setup

5. **Enable daily scrapes**
   - Push to GitHub
   - Add Supabase secrets to GitHub Actions
   - Done! (runs automatically at 9 AM UTC)

## 📁 Project Structure

### Backend (Python Scraper)
```
scrape-automation-aiman/
├── scraper.py           # Main scraper (Supabase integration)
├── requirements.txt     # Python dependencies
├── .env.local          # Credentials (DO NOT COMMIT)
├── .github/
│   └── workflows/
│       └── daily-scrape.yml  # GitHub Actions schedule
└── supabase-schema.sql  # Database schema
```

### Frontend (Next.js)
```
scrape-automation-frontend/
├── src/
│   ├── app/
│   │   ├── layout.tsx    # Root layout
│   │   ├── page.tsx      # Main dashboard
│   │   └── globals.css   # Styles
│   ├── components/
│   │   ├── NavTable.tsx       # NAV prices table
│   │   ├── NavChanges.tsx     # Changes view
│   │   └── Analytics.tsx      # Metrics
│   └── lib/
│       └── supabase.ts        # DB client
├── package.json
└── .env.local           # Credentials (DO NOT COMMIT)
```

## 🔄 Data Flow

1. **Daily at 9 AM UTC**: GitHub Actions triggers scraper
2. **Scraper**: Fetches NAV data from Public Mutual via Selenium
3. **Database**: Data inserted into Supabase `nav_prices` table
4. **Changes**: Differences detected and logged to `nav_changes` table
5. **Dashboard**: Real-time subscription updates the UI automatically
6. **User**: Views latest data and changes in browser

## 📊 Database Schema

### `nav_prices`
- id, fund_name, fund_abbr, nav, chg, chg_pct, date, created_at

### `nav_changes`
- id, fund_name, fund_abbr, nav_old, nav_new, change, change_pct, date, created_at

### `scrape_runs`
- id, timestamp, status, row_count, error_message

## 🌐 Deployment

### Scraper (GitHub Actions)
- Runs automatically: Daily at 9:00 AM UTC
- Secrets: `SUPABASE_URL`, `SUPABASE_SERVICE_ROLE_KEY`
- Logs: GitHub Actions tab in repository

### Frontend (Vercel)
- Deployed automatically on push to `main`
- Env vars: `NEXT_PUBLIC_SUPABASE_URL`, `NEXT_PUBLIC_SUPABASE_ANON_KEY`
- URL: `https://nav-dashboard-xxxxx.vercel.app`

### Database (Supabase)
- Managed PostgreSQL with 500MB free tier
- Automatic backups
- Real-time subscriptions included

## 💾 Cost Analysis

| Service | Free Tier | Cost |
|---------|-----------|------|
| Supabase | 500MB DB | $0 |
| GitHub Actions | 2000 mins/month | $0 |
| Vercel | 100GB bandwidth | $0 |
| **Total** | | **$0/month** |

## 🔧 Configuration

### Change scrape schedule

Edit `.github/workflows/daily-scrape.yml`:
```yaml
schedule:
  - cron: '0 9 * * *'  # 9 AM UTC
```

Cron format: `minute hour day month day-of-week`

### Add Slack notifications

1. Create Slack app and webhook
2. Add `SLACK_WEBHOOK_URL` to GitHub Secrets
3. Uncomment Slack step in workflow

## 📈 Monitoring

Check scraper health:
```sql
SELECT * FROM scrape_runs ORDER BY timestamp DESC LIMIT 10;
```

View NAV changes:
```sql
SELECT * FROM nav_changes WHERE date = CURRENT_DATE ORDER BY ABS(change_pct) DESC;
```

## 🐛 Troubleshooting

### Dashboard shows no data
1. Check Supabase has data: `SELECT COUNT(*) FROM nav_prices;`
2. Verify Vercel env vars are set correctly
3. Check browser console (F12) for errors

### Scraper fails
1. Check GitHub Actions logs
2. Verify Supabase credentials
3. Ensure chromedriver is available

### Can't deploy to Vercel
1. Check Node.js version (18+)
2. Verify `package.json` exists
3. Check build logs in Vercel dashboard

## 📚 Documentation

- [DEPLOYMENT.md](./DEPLOYMENT.md) - Step-by-step deployment guide
- [supabase-schema.sql](./supabase-schema.sql) - Database schema
- [scraper.py](./scraper.py) - Scraper implementation
- Frontend [README.md](./scrape-automation-frontend/README.md)

## 🤝 Contributing

1. Create a feature branch
2. Make changes
3. Test locally
4. Push and create PR

## 📄 License

MIT

---

**Need help?** Check DEPLOYMENT.md or create an issue on GitHub.
