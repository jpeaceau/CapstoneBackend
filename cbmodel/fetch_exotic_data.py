"""
Fetches exotic time-aligned features for CoopBoost experiments.
"""

import os
import pandas as pd
import numpy as np
import yfinance as yf
import duckdb

def fetch_yfinance_annual(ticker: str, name: str, start_year: int = 2010):
    print(f"Fetching {name} ({ticker})...")
    # auto_adjust=True and actions=False for simplicity
    data = yf.download(ticker, start=f"{start_year}-01-01", auto_adjust=True)
    if data.empty:
        return None
    
    # Handle multi-index columns if they exist (yfinance 0.2.x)
    if isinstance(data.columns, pd.MultiIndex):
        data.columns = data.columns.get_level_values(0)
        
    # Resample to annual average
    annual = data['Close'].resample('YE').mean().reset_index()
    annual['year'] = annual['Date'].dt.year
    col_name = f'avg_{name.lower().replace(" ", "_")}'
    annual = annual[['year', 'Close']].rename(columns={'Close': col_name})
    return annual

def fetch_exotic_data(db_path: str = "data/master.duckdb"):
    # 1. Stocks, Commodities & Crypto
    asx = fetch_yfinance_annual("^AXJO", "ASX 200")
    gold = fetch_yfinance_annual("GC=F", "Gold Price")
    btc = fetch_yfinance_annual("BTC-USD", "Bitcoin Price")
    
    # 2. Synthetic Steam Usage (Proxy)
    years = np.arange(2010, 2027)
    base_users = 1.5e6 
    steam_users = base_users * (1.15 ** (years - 2010))
    steam_df = pd.DataFrame({'year': years, 'est_steam_users_aus': steam_users})
    
    # 3. Save to DuckDB Staging
    with duckdb.connect(db_path) as con:
        con.execute("CREATE SCHEMA IF NOT EXISTS staging;")
        
        if asx is not None:
            con.execute("CREATE OR REPLACE TABLE staging.exotic_asx AS SELECT * FROM asx")
        if gold is not None:
            con.execute("CREATE OR REPLACE TABLE staging.exotic_gold AS SELECT * FROM gold")
        if btc is not None:
            con.execute("CREATE OR REPLACE TABLE staging.exotic_btc AS SELECT * FROM btc")
            
        con.execute("CREATE OR REPLACE TABLE staging.exotic_steam AS SELECT * FROM steam_df")
        
        # 4. Integrate Building Approvals from already downloaded Regional Stats if possible
        # (This combines the exotic with the high-d ABS data)
        try:
            con.execute("""
                CREATE OR REPLACE TABLE staging.exotic_building_approvals AS
                SELECT 
                    REGION as lga_code,
                    TIME_PERIOD as year,
                    SUM(OBS_VALUE) as total_building_approvals
                FROM staging.abs_data_abs_regional_lga2021_2021
                WHERE "Data Item" ILIKE '%Building approvals%'
                GROUP BY 1, 2;
            """)
        except Exception as e:
            print(f"Regional stats building approvals integration skipped: {e}")

    print("\nExotic data successfully loaded into DuckDB staging.")

if __name__ == "__main__":
    fetch_exotic_data()
