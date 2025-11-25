import streamlit as st

import utils
from pages.main_page import main_page
from pages.raw_data import raw_data_page
from pages.pump_curves import pump_curves_page
from pages.water_losses import water_losses_page
from pages.storage import storage_page
from pages.system_flow import system_flow_page

st.set_page_config(page_title="Alaska Dashboard", layout="wide")

pg_main = st.Page(main_page, title="Home")
pg_raw = st.Page(raw_data_page, title="Raw Data")
pg_sys_flow = st.Page(system_flow_page, title="System Flow")
pg_pumps = st.Page(pump_curves_page, title="Pump Curves")
pg_water_losses = st.Page(water_losses_page, title="Backwash")
pg_storage = st.Page(storage_page, title="Tank Storage")

# # DELETE the old st.markdown block and USE THIS instead:
# st.markdown("""
#     <style>
#     /* 1. Reset global font size to standard (affects sidebar/body) */
#     html {
#         font-size: 16px !important; 
#     }
    
#     /* 2. Force Page Titles (h1) to the recommended 36px */
#     h1 {
#         font-size: 36px !important;
#         font-weight: bold !important;
#     }
#     </style>
#     """, unsafe_allow_html=True)

################################################
# Custom CSS for Lato Font and Layout Adjustments
################################################
# st.markdown("""
#     <style>
#     /* 1. Import Lato from Google Fonts */
#     @import url('https://fonts.googleapis.com/css2?family=Lato:wght@400;700&display=swap');

#     /* 2. Apply Lato to the entire app */
#     html, body, [class*="css"] {
#         font-family: 'Lato', sans-serif;
#     }

#     /* 3. Reset global size to standard 16px (instead of the old 24px) */
#     html {
#         font-size: 16px !important; 
#     }
    
#     /* 4. Set Headers to Recommended 36px */
#     h1 {
#         font-size: 36px !important;
#         font-weight: bold !important;
#     }

#     /* 5. Reduce top padding of the main container (Reduces white space at top of page) */
#     .block-container {
#         padding-top: 1rem;
#         padding-bottom: 1rem;
#     }
    
#     /* 6. Remove extra space around Plotly charts */
#     .stPlotlyChart {
#         margin-bottom: -10px;
#     }
#     </style>
#     """, unsafe_allow_html=True)


# FINAL CSS USED
st.markdown("""
    <style>
    /* 1. Import Lato */
    @import url('https://fonts.googleapis.com/css2?family=Lato:wght@400;700&display=swap');

    /* 2. Apply Lato */
    html, body, [class*="css"] {
        font-family: 'Lato', sans-serif;
    }

    /* 3. Global Text Size (Standard 16px) */
    html {
        font-size: 16px !important; 
    }
    
    /* 4. Page Titles (36px) */
    h1 {
        font-size: 36px !important;
        font-weight: bold !important;
        /* Keep tight, but let the container handle the top spacing */
        padding-top: 0px !important;
        margin-top: 0px !important; 
    }
    
    /* 5. Horizontal Divider (The Line) */
    /* Increased from 0.5rem to 2rem to give some breathing room */
    hr {
        margin-top: 2rem !important;
        margin-bottom: 1rem !important;
    }

    /* 6. Main Container Padding */
    /* Increased from 1rem to 3rem so the Main Title isn't cut off at the top */
    .block-container {
        padding-top: 3rem;
        padding-bottom: 1rem;
    }
    
    /* 7. Plotly Chart Spacing */
    .stPlotlyChart {
        margin-bottom: -10px;
    }
            
    /* Force Streamlit Metric Values (The Big Numbers) to 36px */
    [data-testid="stMetricValue"] {
        font-size: 20px !important;
    }
            
    /* Target the caption container AND the text paragraph inside it */
    [data-testid="stImageCaption"], [data-testid="stImageCaption"] p {
        font-size: 14px !important;
        line-height: 1.4 !important; /* Optional: makes multi-line captions cleaner */
    }
                    
    </style>
    """, unsafe_allow_html=True)


# New code (uses the configured pg_storage object)
nav = st.navigation([pg_main, pg_raw, pg_sys_flow, pg_pumps, pg_water_losses, pg_storage])

# Track current page in session_state
if "current_page" not in st.session_state:
    st.session_state.current_page = "Dashboard"

st.title("Alaska WDS Data Dashboard")
col1, col2, col3, col4, col5 = st.columns(5)
st.divider()

clicked = st.query_params.get("clicked")
with col1:
    utils.custom_button("resources/icon_raw_data.png", "Raw Data", button_id="raw")
    if clicked == "raw":
        st.switch_page(pg_raw)
with col2:
    utils.custom_button("resources/icon_system_flow.png", "System Flow", button_id="system_flow")
    if clicked == "system_flow":
        st.switch_page(pg_sys_flow)
with col3:
    utils.custom_button("resources/icon_pumps.png", "Pumps Curves", button_id="pumps")
    if clicked == "pumps":
        st.switch_page(pg_pumps)
with col4:
    utils.custom_button("resources/icon_backwash.png", "Backwash", button_id="backwash")
    if clicked == "backwash":
        st.switch_page(pg_water_losses)
with col5:
    utils.custom_button("resources/icon_tank.png", "Tank", button_id="tank")
    if clicked == "tank":
        st.switch_page(pg_storage)

nav.run()
