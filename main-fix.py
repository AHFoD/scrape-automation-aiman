import time
import pandas as pd
import gspread
from oauth2client.service_account import ServiceAccountCredentials
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from datetime import datetime
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from google.auth.transport.requests import Request
from googleapiclient.discovery import build
import os.path
import pickle

# --- Step 1: Scrape the NAV data ---
def scrape_nav():
    driver = webdriver.Chrome()  # Make sure chromedriver is in your PATH
    driver.get("https://www.publicmutual.com.my/Fund-Price-UT")
    # Wait up to 20 seconds for the table to be present
    wait = WebDriverWait(driver, 20)
    wrapper = wait.until(EC.presence_of_element_located((By.ID, "fpUT_tFundPriceUT_wrapper")))
    table = wrapper.find_element(By.TAG_NAME, "table")
    rows = table.find_elements(By.TAG_NAME, "tr")

    data = []
    # Print the HTML of the first row and its columns for debugging
    if len(rows) > 1:
        print('First table row HTML:', rows[1].get_attribute('outerHTML'))
        cols_debug = rows[1].find_elements(By.TAG_NAME, 'td')
        for idx, col in enumerate(cols_debug):
            print(f'Col {idx} text: {col.text!r} | HTML: {col.get_attribute("outerHTML")[:120]}...')

    for row in rows[1:]:  # Skip header
        cols = row.find_elements(By.TAG_NAME, "td")
        if len(cols) > 5:  # We need at least 6 columns
            # Extract date from first column and convert to YYYY-MM-DD format
            try:
                # Get the date directly from the cell's text
                date_str = cols[0].text.strip()
                # Parse the date (assuming DD/MM/YYYY format)
                date_obj = datetime.strptime(date_str, '%d/%m/%Y')
                formatted_date = date_obj.strftime('%d/%m/%y')
            except (ValueError, AttributeError):
                print(f"Warning: Could not parse date from {cols[0].text if cols[0].text else 'empty cell'}")
                formatted_date = datetime.now().strftime('%d/%m/%y')
            
            fund_name = cols[1].text.strip()
            fund_abbr = cols[2].text.strip()
            nav = cols[3].text.strip()
            # Extract change value (remove arrow icon if present)
            chg = cols[4].text.strip().replace('▲', '').replace('▼', '').strip()
            chg_percent = cols[5].text.strip()
            
            # Only add if nav looks like a number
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

    driver.quit()
    print(f"Scraped {len(data)} rows: {data[:3]}")  # Show a sample
    df_today = pd.DataFrame(data)
    print("DataFrame columns:", df_today.columns)
    if "NAV" not in df_today.columns:
        print("No NAV column found! DataFrame is empty or malformed.")
        return df_today  # Or handle as needed

    df_today["NAV"] = pd.to_numeric(df_today["NAV"].str.replace(",", ""), errors="coerce")
    df_today = df_today.dropna(subset=["NAV"])
    df_today.to_csv("today_nav.csv", index=False)
    return df_today

    

# --- Step 2: Compare with previous data ---
def compare_nav(df_today, current_file="current_nav.csv"):
    try:
        df_current = pd.read_csv(current_file)
        print("df_current columns:", df_current.columns)
        print("df_today columns:", df_today.columns)
        
        # Check required columns
        required_cols = ["Date", "Fund Name", "NAV", "Fund Abbreviation"]
        if not all(col in df_current.columns for col in required_cols) or \
           not all(col in df_today.columns for col in required_cols):
            print("One of the DataFrames is missing required columns.")
            return None
            
        # Convert NAV to numeric for comparison - Modified this part
        df_current["NAV"] = pd.to_numeric(df_current["NAV"].astype(str).str.replace(",", ""), errors="coerce")
        
        # Merge current and new data
        df_merged = df_current.merge(
            df_today,
            on=["Fund Name", "Fund Abbreviation"],
            how="outer",
            suffixes=('_old', '_new')
        )
        # Use the new date
        df_merged["Date"] = df_today["Date"].iloc[0] if not df_today.empty else datetime.now().strftime('%Y-%m-%d')
        
        # Calculate changes
        df_merged["NAV_Change"] = df_merged["NAV_new"] - df_merged["NAV_old"]
        df_merged["NAV_Change_Pct"] = (df_merged["NAV_Change"] / df_merged["NAV_old"]) * 100
        
        # Filter only changed records
        df_changes = df_merged[df_merged["NAV_Change"] != 0].copy()
        if not df_changes.empty:
            # Format the changes
            df_changes["NAV_Change"] = df_changes["NAV_Change"].round(4)
            df_changes["NAV_Change_Pct"] = df_changes["NAV_Change_Pct"].round(2)
            df_changes.to_csv("nav_changes.csv", index=False)
            return df_changes
            
    except FileNotFoundError:
        print("No current_nav.csv found. Creating new one.")
        df_today.to_csv(current_file, index=False)
        return None
    
    return None

    df_merged = pd.merge(
        df_current, df_today, on="Fund Name", suffixes=('_previous', '_today')
    )
    # Rename columns for clarity
    df_merged.rename(columns={"NAV_previous": "NAV_previous_run", "NAV_today": "NAV_latest"}, inplace=True)
    df_merged["Changed"] = df_merged["NAV_previous_run"] != df_merged["NAV_latest"]
    df_changes = df_merged[df_merged["Changed"]]
    df_changes.to_csv("nav_changes.csv", index=False)
    return df_changes

def get_google_sheets_service():
    SCOPES = ['https://www.googleapis.com/auth/spreadsheets']
    creds = None
    if os.path.exists('token.pickle'):
        with open('token.pickle', 'rb') as token:
            creds = pickle.load(token)
    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            flow = InstalledAppFlow.from_client_secrets_file('credentials.json', SCOPES)
            creds = flow.run_local_server(port=0)
        with open('token.pickle', 'wb') as token:
            pickle.dump(creds, token)
    return build('sheets', 'v4', credentials=creds)



# --- Step 3: Update Excel file ---
def update_excel_file(df_today, excel_file="current_nav.xlsx"):
    """Update only the Excel file with the latest NAV data"""
    try:
        df_current = pd.read_excel(excel_file)
        # Update all columns using Fund Name as key
        df_current.set_index("Fund Name", inplace=True)
        df_today_copy = df_today.copy()
        df_today_copy.set_index("Fund Name", inplace=True)
        
        # Make sure all columns from new data exist in current data
        for col in df_today_copy.columns:
            if col not in df_current.columns:
                df_current[col] = None
        
        # Update matching columns
        matching_cols = [col for col in df_today_copy.columns if col in df_current.columns]
        df_current.update(df_today_copy[matching_cols])
        
        # Save to Excel
        df_current.reset_index().to_excel(excel_file, index=False)
        print(f"Excel file {excel_file} updated successfully")
    except FileNotFoundError:
        df_today.to_excel(excel_file, index=False)
        print(f"Created new Excel file: {excel_file}")

def update_google_sheets(df_today):
    try:
        print("Starting Google Sheets update...")
        
        # Set up Google Sheets authentication
        scope = [
            'https://spreadsheets.google.com/feeds',
            'https://www.googleapis.com/auth/drive',
            'https://www.googleapis.com/auth/spreadsheets'
        ]
        
        print("Loading credentials...")
        creds = ServiceAccountCredentials.from_json_keyfile_name('credentials.json', scope)
        client = gspread.authorize(creds)
        print("Successfully authenticated with Google Sheets API")
        
        try:
            # Try to open existing sheet
            spreadsheet = client.open('AAR live')
            print(f"\nFound existing spreadsheet. URL: {spreadsheet.url}")
        except gspread.SpreadsheetNotFound:
            # Create new spreadsheet if it doesn't exist
            print("\nCreating new spreadsheet 'AAR live'...")
            spreadsheet = client.create('AAR live')
            print(f"Created new spreadsheet. URL: {spreadsheet.url}")
            
            # Share the sheet with service account email
            try:
                spreadsheet.share('testing-scrape-automation@xenon-jetty-431802-n2.iam.gserviceaccount.com', 
                                perm_type='user', 
                                role='writer')
                print("Shared spreadsheet with service account")
            except Exception as share_error:
                print(f"Error sharing spreadsheet: {str(share_error)}")
            
            # Create necessary worksheets
            latest_sheet = spreadsheet.sheet1
            latest_sheet.update_title('Latest')
            history_sheet = spreadsheet.add_worksheet('History', rows=1000, cols=20)
            # Move Latest sheet to index 0 (first position)
            spreadsheet.reorder_worksheets([latest_sheet, history_sheet])
        else:
            # Get or create necessary worksheets
            try:
                latest_sheet = spreadsheet.worksheet('Latest')
                history_sheet = spreadsheet.worksheet('History')
                # Always ensure Latest is first
                spreadsheet.reorder_worksheets([latest_sheet, history_sheet])
            except gspread.WorksheetNotFound:
                # Rename the default sheet to Latest
                latest_sheet = spreadsheet.sheet1
                latest_sheet.update_title('Latest')
                # Add History sheet after Latest
                history_sheet = spreadsheet.add_worksheet('History', rows=1000, cols=20)
                # Move Latest sheet to index 0 (first position)
                spreadsheet.reorder_worksheets([latest_sheet, history_sheet])
        
        # Get existing history data
        try:
            existing_data = history_sheet.get_all_records()
            print(f"\nFound {len(existing_data)} historical records")
        except Exception as e:


            print("No existing history found or error reading history")
            existing_data = []
        
        # Convert existing data to DataFrame
        df_history = pd.DataFrame(existing_data) if existing_data else pd.DataFrame()
        
        # Add Last Updated timestamp
        current_time = datetime.now()
        df_today['Last Updated'] = current_time.strftime('%d/%m/%y %H:%M:%S')
        
        # Make sure we have a Date column (use scraped date)
        if 'Date' not in df_today.columns:
            df_today['Date'] = current_time.strftime('%d/%m/%y')
        
        # Prepare headers
        headers = ['Fund Abbreviation', 'Date', 'Fund Name', 'NAV', 'Chg', 'Chg %', 'Last Updated']
        
        # If history exists, append new data
        if not df_history.empty:
            # Get unique dates from today's data
            today_dates = df_today['Date'].unique()
            # Remove entries from history that match any of today's dates
            df_history = df_history[~df_history['Date'].isin(today_dates)]
            # Append new data and reorder columns
            df_history = pd.concat([df_history, df_today], ignore_index=True)
            # Ensure columns are in the correct order
            df_history = df_history[headers]
        else:
            df_history = df_today[headers].copy()
        
        # Convert to list format for Google Sheets
        history_values = [headers] + df_history.values.tolist()
        
        # Update History sheet with all data
        print("\nUpdating History sheet...")
        history_sheet.clear()
        history_sheet.update('A1', history_values)
        print(f"History sheet now has {len(history_values)-1} records")
        
        # Update Latest sheet with only today's data
        print("\nUpdating Latest sheet...")
        latest_values = [headers] + df_today[headers].values.tolist()
        latest_sheet.clear()
        latest_sheet.update('A1', latest_values)
        print(f"Latest sheet updated with {len(latest_values)-1} current records")
        
        # Format both sheets
        print("\nApplying formatting...")
        for sheet in [history_sheet, latest_sheet]:
            # Format headers
            sheet.format('1:1', {
                'textFormat': {'bold': True},
                'backgroundColor': {'red': 0.8, 'green': 0.8, 'blue': 0.8}
            })
            # Auto-resize columns
            sheet.columns_auto_resize(0, len(headers))
        
        print(f"\nSuccessfully updated Google Sheets at {current_time.strftime('%Y-%m-%d %H:%M:%S')}")
        print(f"- History sheet: Added {len(history_values)-1} new rows")
        print(f"- Latest sheet: Updated {len(latest_values)-1} rows")
        
    except gspread.exceptions.APIError as api_error:
        print(f"\nGoogle Sheets API Error: {str(api_error)}")
        print("Response details:", api_error.response.text if hasattr(api_error, 'response') else 'No response details')
    except Exception as e:
        print(f"\nError updating Google Sheet: {str(e)}")
        print("Error type:", e.__class__.__name__)
        print("Error details:", str(e))

# --- Main workflow ---
if __name__ == "__main__":
    try:
        df_today = scrape_nav()
        changes = compare_nav(df_today)
        
        if changes is not None and not changes.empty:
            print("NAV changes detected and saved to nav_changes.csv")
        else:
            print("No NAV changes detected")
            
        # Update Google Sheets with the latest data
        update_google_sheets(df_today)
        
    except Exception as e:
        print(f"Error in main workflow: {str(e)}")