#!/usr/bin/env python3
"""
Simple NAV scraper - fetches data and saves to CSV only (no Google Sheets)
"""
import time
import pandas as pd
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from datetime import datetime

def scrape_nav():
    """Scrape NAV data from Public Mutual"""
    driver = webdriver.Chrome()
    try:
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
                    formatted_date = date_obj.strftime('%d/%m/%y')
                except (ValueError, AttributeError):
                    formatted_date = datetime.now().strftime('%d/%m/%y')
                
                fund_name = cols[1].text.strip()
                fund_abbr = cols[2].text.strip()
                nav = cols[3].text.strip()
                chg = cols[4].text.strip().replace('▲', '').replace('▼', '').strip()
                chg_percent = cols[5].text.strip()
                
                nav_numeric = nav.replace(',', '').replace('.', '', 1)
                if nav_numeric.replace('-', '', 1).isdigit():
                    data.append({
                        "Date": formatted_date,
                        "Fund Name": fund_name,
                        "Fund Abbreviation": fund_abbr,
                        "NAV": nav,
                        "Chg": chg,
                        "Chg %": chg_percent
                    })

        df_today = pd.DataFrame(data)
        df_today["NAV"] = pd.to_numeric(df_today["NAV"].str.replace(",", ""), errors="coerce")
        df_today = df_today.dropna(subset=["NAV"])
        df_today.to_csv("today_nav.csv", index=False)
        print(f"✓ Scraped {len(df_today)} funds")
        return df_today
        
    finally:
        driver.quit()

def compare_nav(df_today, current_file="current_nav.csv"):
    """Compare today's NAV with baseline"""
    try:
        df_current = pd.read_csv(current_file)
        
        # Check if current file has proper columns, if not, treat it as first run
        if "Fund Abbreviation" not in df_current.columns or "Date" not in df_current.columns:
            print(f"✓ Old baseline format detected, creating new baseline")
            df_today.to_csv(current_file, index=False)
            return None
        
        df_current["NAV"] = pd.to_numeric(df_current["NAV"].astype(str).str.replace(",", ""), errors="coerce")
        
        df_merged = df_current.merge(
            df_today,
            on=["Fund Name", "Fund Abbreviation"],
            how="outer",
            suffixes=('_old', '_new')
        )
        
        df_merged["NAV_Change"] = df_merged["NAV_new"] - df_merged["NAV_old"]
        df_merged["NAV_Change_Pct"] = (df_merged["NAV_Change"] / df_merged["NAV_old"]) * 100
        
        df_changes = df_merged[df_merged["NAV_Change"] != 0].copy()
        if not df_changes.empty:
            df_changes["NAV_Change"] = df_changes["NAV_Change"].round(4)
            df_changes["NAV_Change_Pct"] = df_changes["NAV_Change_Pct"].round(2)
            df_changes.to_csv("nav_changes.csv", index=False)
            print(f"✓ Detected {len(df_changes)} changes")
            return df_changes
        else:
            print(f"✓ No changes detected")
            
    except FileNotFoundError:
        print(f"✓ Creating baseline {current_file}")
        df_today.to_csv(current_file, index=False)
    
    return None

if __name__ == "__main__":
    try:
        df_today = scrape_nav()
        if not df_today.empty:
            compare_nav(df_today)
        print("✓ Done")
    except Exception as e:
        print(f"✗ Error: {e}")
        raise
