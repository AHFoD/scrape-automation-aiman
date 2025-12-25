import streamlit as st
import pandas as pd
import subprocess
import os
from datetime import datetime

st.set_page_config(page_title="NAV Dashboard", layout="wide", initial_sidebar_state="expanded")

st.title("📊 Public Mutual NAV Dashboard")

# Sidebar
with st.sidebar:
    st.header("Controls")
    if st.button("🔄 Refresh NAV Data", use_container_width=True):
        with st.spinner("Fetching latest NAV data..."):
            try:
                # Run the scraper in the current working directory
                result = subprocess.run(
                    ["python3", "scraper_simple.py"],
                    capture_output=True,
                    text=True,
                    timeout=120
                )
                if result.returncode == 0:
                    st.success("✅ Data refreshed successfully!")
                    st.rerun()  # Refresh the dashboard to show new data
                else:
                    st.error(f"❌ Scraper error: {result.stderr}")
            except subprocess.TimeoutExpired:
                st.error("❌ Scraper timed out")
            except Exception as e:
                st.error(f"❌ Error: {str(e)}")
    
    st.divider()
    
    # Display last update time
    if os.path.exists("today_nav.csv"):
        mod_time = os.path.getmtime("today_nav.csv")
        last_update = datetime.fromtimestamp(mod_time).strftime("%Y-%m-%d %H:%M:%S")
        st.text(f"Last update:\n{last_update}")

# Main dashboard
col1, col2 = st.columns(2)

# Load and display today's NAV data
with col1:
    st.subheader("📈 Current NAV Prices")
    if os.path.exists("today_nav.csv"):
        try:
            df_today = pd.read_csv("today_nav.csv")
            df_today = df_today.sort_values("Fund Name").reset_index(drop=True)
            
            # Display as table
            st.dataframe(
                df_today,
                use_container_width=True,
                hide_index=True,
                column_config={
                    "NAV": st.column_config.NumberColumn(format="%.4f"),
                }
            )
            
            st.caption(f"Total Funds: {len(df_today)}")
        except Exception as e:
            st.error(f"Error reading today's data: {e}")
    else:
        st.info("No NAV data available yet. Click 'Refresh NAV Data' to fetch.")

# Load and display NAV changes
with col2:
    st.subheader("📊 NAV Changes")
    if os.path.exists("nav_changes.csv"):
        try:
            df_changes = pd.read_csv("nav_changes.csv")
            
            if not df_changes.empty:
                # Sort by change percentage (descending)
                df_changes = df_changes.sort_values("NAV_Change_Pct", ascending=False).reset_index(drop=True)
                
                # Color code positive/negative changes
                def color_change(val):
                    if pd.isna(val):
                        return ""
                    return f"color: {'green' if val >= 0 else 'red'}"
                
                st.dataframe(
                    df_changes[["Fund Abbreviation", "Fund Name", "NAV_Change", "NAV_Change_Pct"]],
                    use_container_width=True,
                    hide_index=True,
                    column_config={
                        "NAV_Change": st.column_config.NumberColumn(format="%.4f"),
                        "NAV_Change_Pct": st.column_config.NumberColumn(format="%.2f%%"),
                    }
                )
                
                st.caption(f"Funds with changes: {len(df_changes)}")
            else:
                st.info("No NAV changes detected")
        except Exception as e:
            st.error(f"Error reading changes: {e}")
    else:
        st.info("No change data available yet.")

# Detailed analysis section
st.divider()
st.subheader("📉 Analysis")

col_analysis1, col_analysis2 = st.columns(2)

with col_analysis1:
    if os.path.exists("today_nav.csv"):
        try:
            df_today = pd.read_csv("today_nav.csv")
            
            # Statistics
            st.metric("Average NAV", f"${df_today['NAV'].mean():.4f}")
            st.metric("Highest NAV", f"${df_today['NAV'].max():.4f}")
        except:
            pass

with col_analysis2:
    if os.path.exists("today_nav.csv") and os.path.exists("nav_changes.csv"):
        try:
            df_changes = pd.read_csv("nav_changes.csv")
            df_today = pd.read_csv("today_nav.csv")
            
            positive_changes = len(df_changes[df_changes["NAV_Change_Pct"] > 0])
            negative_changes = len(df_changes[df_changes["NAV_Change_Pct"] < 0])
            
            st.metric("Funds Up", positive_changes)
            st.metric("Funds Down", negative_changes)
        except:
            pass

# Footer
st.divider()
st.caption("NAV Dashboard • Powered by Streamlit • Data from Public Mutual")
