#!/usr/bin/env python3
"""
Initialize Supabase database schema for NAV dashboard.
Run this once to create all necessary tables.
"""
import os
from dotenv import load_dotenv
from supabase import create_client, Client

load_dotenv()

SUPABASE_URL = os.getenv("SUPABASE_URL")
SUPABASE_SERVICE_ROLE_KEY = os.getenv("SUPABASE_SERVICE_ROLE_KEY")

if not SUPABASE_URL or not SUPABASE_SERVICE_ROLE_KEY:
    print("❌ Error: SUPABASE_URL or SUPABASE_SERVICE_ROLE_KEY not set in .env.local")
    exit(1)

supabase: Client = create_client(SUPABASE_URL, SUPABASE_SERVICE_ROLE_KEY)

# SQL to create tables
SQL_SCHEMA = """
-- Create nav_prices table
CREATE TABLE IF NOT EXISTS nav_prices (
  id BIGSERIAL PRIMARY KEY,
  fund_name TEXT NOT NULL,
  fund_abbr TEXT NOT NULL,
  nav DECIMAL(10, 4) NOT NULL,
  chg TEXT,
  chg_pct TEXT,
  date DATE NOT NULL,
  created_at TIMESTAMP DEFAULT NOW(),
  UNIQUE(fund_abbr, date)
);

-- Create nav_changes table
CREATE TABLE IF NOT EXISTS nav_changes (
  id BIGSERIAL PRIMARY KEY,
  fund_name TEXT NOT NULL,
  fund_abbr TEXT NOT NULL,
  nav_old DECIMAL(10, 4),
  nav_new DECIMAL(10, 4),
  change DECIMAL(10, 4),
  change_pct DECIMAL(10, 2),
  date DATE NOT NULL,
  created_at TIMESTAMP DEFAULT NOW()
);

-- Create scrape_runs table
CREATE TABLE IF NOT EXISTS scrape_runs (
  id BIGSERIAL PRIMARY KEY,
  timestamp TIMESTAMP DEFAULT NOW(),
  status TEXT NOT NULL,
  row_count INT,
  error_message TEXT
);

-- Create indexes for faster queries
CREATE INDEX IF NOT EXISTS idx_nav_prices_date ON nav_prices(date DESC);
CREATE INDEX IF NOT EXISTS idx_nav_prices_fund_abbr ON nav_prices(fund_abbr);
CREATE INDEX IF NOT EXISTS idx_nav_changes_date ON nav_changes(date DESC);
CREATE INDEX IF NOT EXISTS idx_scrape_runs_timestamp ON scrape_runs(timestamp DESC);

-- Enable Row Level Security
ALTER TABLE nav_prices ENABLE ROW LEVEL SECURITY;
ALTER TABLE nav_changes ENABLE ROW LEVEL SECURITY;
ALTER TABLE scrape_runs ENABLE ROW LEVEL SECURITY;

-- Create policy to allow public read access
CREATE POLICY IF NOT EXISTS "Allow public read access" ON nav_prices
  FOR SELECT USING (true);

CREATE POLICY IF NOT EXISTS "Allow public read access" ON nav_changes
  FOR SELECT USING (true);

CREATE POLICY IF NOT EXISTS "Allow public read access" ON scrape_runs
  FOR SELECT USING (true);
"""

try:
    print("🔗 Connecting to Supabase...")
    
    # Test connection
    result = supabase.table("nav_prices").select("id").limit(1).execute()
    print("✅ Tables already exist!")
    
except Exception as e:
    print(f"⚠️  Tables don't exist yet. Creating schema...")
    try:
        # Use the admin API to execute raw SQL
        response = supabase.postgrest.auth(SUPABASE_SERVICE_ROLE_KEY).execute(SQL_SCHEMA)
        print("✅ Database schema created successfully!")
    except Exception as sql_error:
        print(f"❌ Error creating schema: {sql_error}")
        print("\n💡 Manual workaround:")
        print("1. Go to Supabase dashboard → SQL Editor")
        print("2. Create a new query")
        print("3. Paste the contents of supabase-schema.sql")
        print("4. Click 'Run'")
        exit(1)

print("\n✅ Supabase setup complete!")
print(f"   URL: {SUPABASE_URL}")
print("   Tables: nav_prices, nav_changes, scrape_runs")
