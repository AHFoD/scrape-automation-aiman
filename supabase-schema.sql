-- Create nav_prices table
CREATE TABLE nav_prices (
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
CREATE TABLE nav_changes (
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
CREATE TABLE scrape_runs (
  id BIGSERIAL PRIMARY KEY,
  timestamp TIMESTAMP DEFAULT NOW(),
  status TEXT NOT NULL,
  row_count INT,
  error_message TEXT
);

-- Create indexes for faster queries
CREATE INDEX idx_nav_prices_date ON nav_prices(date DESC);
CREATE INDEX idx_nav_prices_fund_abbr ON nav_prices(fund_abbr);
CREATE INDEX idx_nav_changes_date ON nav_changes(date DESC);
CREATE INDEX idx_scrape_runs_timestamp ON scrape_runs(timestamp DESC);

-- Enable Row Level Security
ALTER TABLE nav_prices ENABLE ROW LEVEL SECURITY;
ALTER TABLE nav_changes ENABLE ROW LEVEL SECURITY;
ALTER TABLE scrape_runs ENABLE ROW LEVEL SECURITY;

-- Create policy to allow anonymous read access
CREATE POLICY "Allow public read access" ON nav_prices
  FOR SELECT USING (true);

CREATE POLICY "Allow public read access" ON nav_changes
  FOR SELECT USING (true);

CREATE POLICY "Allow public read access" ON scrape_runs
  FOR SELECT USING (true);
