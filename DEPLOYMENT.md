# Deployment Guide

Complete guide to deploy the NAV Dashboard (scraper + frontend).

## Architecture

```
┌─────────────────────────┐
│   GitHub Repository     │
│  - Scraper (scraper.py) │
│  - Frontend (Next.js)   │
└──────────────┬──────────┘
               │
    ┌──────────┴──────────┐
    │                     │
    ▼                     ▼
┌─────────────┐    ┌──────────────┐
│   GitHub    │    │   Vercel     │
│   Actions   │    │  (Frontend)  │
│ (Scraper)   │    └──────────────┘
└──────┬──────┘
       │
       ▼
┌─────────────────────┐
│  Supabase Database  │
│  - nav_prices       │
│  - nav_changes      │
│  - scrape_runs      │
└─────────────────────┘
```

## Step 1: Set Up GitHub Repository

### 1.1 Create GitHub repo

```bash
cd /Users/rekaali/Documents/sideProjects/scrape-automation-aiman
git init
git add .
git commit -m "Initial commit: NAV scraper with Supabase integration

Co-Authored-By: Warp <agent@warp.dev>"
git branch -M main
git remote add origin https://github.com/YOUR_USERNAME/scrape-automation-aiman.git
git push -u origin main
```

### 1.2 Add GitHub Secrets

Go to: **GitHub → Settings → Secrets and variables → Actions**

Add these secrets (from your `.env.local`):
- `SUPABASE_URL` = `https://udxpaeqlrjsrpnntjeyz.supabase.co`
- `SUPABASE_SERVICE_ROLE_KEY` = (your service role key)

⚠️ **Never commit `.env.local` to GitHub!**

## Step 2: Deploy Frontend to Vercel

### 2.1 Prepare frontend

```bash
cd /Users/rekaali/Documents/sideProjects/scrape-automation-frontend
git init
git add .
git commit -m "Initial commit: NAV Dashboard frontend

Co-Authored-By: Warp <agent@warp.dev>"
git branch -M main
git remote add origin https://github.com/YOUR_USERNAME/scrape-automation-frontend.git
git push -u origin main
```

### 2.2 Deploy to Vercel

1. Go to [vercel.com](https://vercel.com)
2. Click "New Project"
3. Import your GitHub repo (`scrape-automation-frontend`)
4. Configure:
   - **Build Command**: `npm run build`
   - **Output Directory**: `.next`
5. Add Environment Variables:
   - `NEXT_PUBLIC_SUPABASE_URL` = `https://udxpaeqlrjsrpnntjeyz.supabase.co`
   - `NEXT_PUBLIC_SUPABASE_ANON_KEY` = (your anon key)
6. Click "Deploy"

**Your dashboard is live!** 🎉

Get the URL from Vercel and share it.

## Step 3: Enable GitHub Actions for Scraper

### 3.1 Check workflow is loaded

1. Go to: **GitHub → Actions**
2. You should see "Daily NAV Scrape" workflow

### 3.2 Verify secrets are set

1. Go to: **Settings → Secrets and variables → Actions**
2. Confirm `SUPABASE_URL` and `SUPABASE_SERVICE_ROLE_KEY` are present

### 3.3 Test the workflow

1. Go to: **Actions → Daily NAV Scrape**
2. Click "Run workflow"
3. Watch it execute (should take ~5-10 minutes)

### 3.4 Schedule daily runs

The workflow runs automatically every day at **9:00 AM UTC** (4:00 PM MYT).

To change the schedule, edit `.github/workflows/daily-scrape.yml`:
```yaml
schedule:
  - cron: '0 14 * * *'  # Change to 2:00 PM UTC (10:00 PM MYT)
```

Cron syntax: `minute hour day month day-of-week`

## Step 4: Verify Everything Works

### 4.1 Check scraper logs

1. Push to GitHub (or manually trigger workflow)
2. Go to: **Actions → Daily NAV Scrape → Latest run**
3. Check logs for any errors

### 4.2 Check dashboard

1. Go to your Vercel URL
2. Click "Refresh" button
3. Verify data loads from Supabase

### 4.3 Check database

1. Go to Supabase dashboard
2. Check `nav_prices` table has recent data
3. Check `scrape_runs` table shows successful runs

## Troubleshooting

### Scraper fails with "chrome not found"

The GitHub Actions workflow installs Chrome automatically. If it still fails:
- Check the action logs for the exact error
- Verify Python version compatibility

### Dashboard shows no data

1. Check if `nav_prices` table has data in Supabase
2. Verify Supabase keys are correct in Vercel env vars
3. Check browser console (F12) for API errors

### Workflow never runs

1. Verify workflow file is in `.github/workflows/daily-scrape.yml`
2. Check that secrets are set correctly
3. Manually trigger workflow to test

## Optional: Add Slack Notifications

To get Slack notifications when scrape fails:

1. Create Slack webhook at [api.slack.com/apps](https://api.slack.com/apps)
2. Add to GitHub Secrets: `SLACK_WEBHOOK_URL`
3. Add to workflow:

```yaml
- name: Notify Slack
  if: failure()
  uses: slackapi/slack-github-action@v1
  with:
    webhook-url: ${{ secrets.SLACK_WEBHOOK_URL }}
    payload: |
      {
        "text": "❌ NAV Scrape Failed"
      }
```

## Monitoring

### Check scraper health

```bash
# View last 5 scrape runs in Supabase
SELECT * FROM scrape_runs ORDER BY timestamp DESC LIMIT 5;
```

### Monitor database usage

Check Supabase dashboard:
- **Database → Usage** to see storage and rows
- **Database → Backups** to ensure automatic backups are enabled

## Scaling Notes

Current setup handles:
- ✅ 182+ funds
- ✅ Daily scrapes
- ✅ ~500MB Supabase free tier

If you need to scale:
- Add more scrape frequencies (e.g., hourly)
- Upgrade Supabase plan
- Add data retention/archival policies

## Support

For issues:
1. Check GitHub Actions logs
2. Check Vercel deployment logs
3. Check Supabase error logs
4. Review `.env.local` for missing credentials
