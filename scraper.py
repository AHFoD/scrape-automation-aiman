#!/usr/bin/env python3
"""
NAV Scraper with Supabase integration.
Fetches data from Public Mutual and stores in Supabase.
"""
import os
from datetime import datetime
from dotenv import load_dotenv
import pandas as pd
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from supabase import create_client, Client

# Load environment variables from .env.local
load_dotenv(os.path.join(os.path.dirname(__file__), '.env.local'))

SUPABASE_URL = os.getenv("SUPABASE_URL")
SUPABASE_SERVICE_ROLE_KEY = os.getenv("SUPABASE_SERVICE_ROLE_KEY")

if not SUPABASE_URL or not SUPABASE_SERVICE_ROLE_KEY:
    print("❌ Error: SUPABASE credentials not set in .env.local")
    exit(1)

supabase: Client = create_client(SUPABASE_URL, SUPABASE_SERVICE_ROLE_KEY)

def log_scrape_run(status: str, row_count: int = 0, error_msg: str = None):
    """Log scrape run to database"""
    try:
        supabase.table("scrape_runs").insert({
            "timestamp": datetime.now().isoformat(),
            "status": status,
            "row_count": row_count,
            "error_message": error_msg
        }).execute()
    except Exception as e:
        print(f"⚠️  Could not log scrape run: {e}")

def scrape_nav():
    """Scrape NAV data from Public Mutual"""
    driver = webdriver.Chrome()
    try:
        print("🔄 Fetching NAV data from Public Mutual...")
        driver.get("https://www.publicmutual.com.my/Fund-Price-UT")
        wait = WebDriverWait(driver, 20)
        wrapper = wait.until(EC.presence_of_element_located((By.ID, "fpUT_tFundPriceUT_wrapper")))
        table = wrapper.find_element(By.TAG_NAME, "table")
        rows = table.find_elements(By.TAG_NAME, "tr")

        data = []
        for row in rows[1:]:  # Skip header
            cols = row.find_elements(By.TAG_NAME, "td")
            if len(cols) > 5:
                try:
                    date_str = cols[0].text.strip()
                    date_obj = datetime.strptime(date_str, '%d/%m/%Y')
                    formatted_date = date_obj.strftime('%Y-%m-%d')  # ISO format for DB
                except (ValueError, AttributeError):
                    formatted_date = datetime.now().strftime('%Y-%m-%d')
                
                fund_name = cols[1].text.strip()
                fund_abbr = cols[2].text.strip()
                nav = cols[3].text.strip()
                chg = cols[4].text.strip().replace('▲', '').replace('▼', '').strip()
                chg_pct = cols[5].text.strip()
                
                nav_numeric = nav.replace(',', '').replace('.', '', 1)
                if nav_numeric.replace('-', '', 1).isdigit():
                    data.append({
                        "Date": formatted_date,
                        "Fund Name": fund_name,
                        "Fund Abbreviation": fund_abbr,
                        "NAV": nav,
                        "Chg": chg,
                        "Chg %": chg_pct
                    })

        print(f"✅ Scraped {len(data)} funds")
        df_today = pd.DataFrame(data)
        df_today["NAV"] = pd.to_numeric(df_today["NAV"].str.replace(",", ""), errors="coerce")
        df_today = df_today.dropna(subset=["NAV"])
        
        return df_today
        
    finally:
        driver.quit()

def get_baseline(fund_abbr: str):
    """Get latest NAV baseline for a fund from database"""
    try:
        response = supabase.table("nav_prices").select("nav").eq("fund_abbr", fund_abbr).order("date", desc=True).limit(1).execute()
        if response.data and len(response.data) > 0:
            return float(response.data[0]["nav"])
    except Exception as e:
        print(f"⚠️  Error getting baseline for {fund_abbr}: {e}")
    return None

def insert_nav_data(df_today):
    """Insert scraped NAV data into database.

    Uses an upsert on (fund_abbr, date) so rerunning the scraper for the
    same day is idempotent and does not raise duplicate key errors.
    """
    try:
        rows_to_insert = []
        for _, row in df_today.iterrows():
            rows_to_insert.append({
                "fund_name": row["Fund Name"],
                "fund_abbr": row["Fund Abbreviation"],
                "nav": float(row["NAV"]),
                "chg": row["Chg"],
                "chg_pct": row["Chg %"],
                "date": row["Date"]
            })

        # Use upsert so that (fund_abbr, date) duplicates are ignored instead of
        # causing a unique-constraint violation.
        response = supabase.table("nav_prices").upsert(
            rows_to_insert,
            on_conflict="fund_abbr,date",
            ignore_duplicates=True,
        ).execute()

        inserted_count = len(response.data) if getattr(response, "data", None) else 0
        print(f"✅ Inserted {inserted_count} NAV records (duplicates skipped)")
        return inserted_count

    except Exception as e:
        print(f"❌ Error inserting NAV data: {e}")
        return 0

def detect_and_log_changes(df_today):
    """Compare today's data with baseline and log changes"""
    changes_count = 0
    try:
        for _, row in df_today.iterrows():
            fund_abbr = row["Fund Abbreviation"]
            nav_new = float(row["NAV"])
            baseline_nav = get_baseline(fund_abbr)
            
            if baseline_nav and baseline_nav != nav_new:
                change = nav_new - baseline_nav
                change_pct = (change / baseline_nav) * 100
                
                supabase.table("nav_changes").insert({
                    "fund_name": row["Fund Name"],
                    "fund_abbr": fund_abbr,
                    "nav_old": baseline_nav,
                    "nav_new": nav_new,
                    "change": round(change, 4),
                    "change_pct": round(change_pct, 2),
                    "date": row["Date"]
                }).execute()
                changes_count += 1
        
        if changes_count > 0:
            print(f"✅ Detected and logged {changes_count} changes")
        else:
            print("✅ No NAV changes detected")
            
    except Exception as e:
        print(f"⚠️  Error logging changes: {e}")
    
    return changes_count

def main():
    """Main scraper workflow"""
    try:
        print("=" * 60)
        print("🚀 Starting NAV Scraper")
        print("=" * 60)
        
        df_today = scrape_nav()
        
        if df_today.empty:
            print("❌ No data scraped")
            log_scrape_run("failed", 0, "No data scraped")
            return
        
        # Insert data into database
        rows_inserted = insert_nav_data(df_today)
        
        # Detect changes
        changes = detect_and_log_changes(df_today)
        
        # Log successful run
        log_scrape_run("success", rows_inserted)
        
        print("=" * 60)
        print(f"✅ Scrape completed successfully!")
        print(f"   Funds: {rows_inserted}")
        print(f"   Changes: {changes}")
        print("=" * 60)
        
    except Exception as e:
        print(f"❌ Fatal error: {e}")
        log_scrape_run("failed", 0, str(e))
        raise

if __name__ == "__main__":
    main()
