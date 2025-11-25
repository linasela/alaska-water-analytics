import pandas as pd
import streamlit as st
from PIL import Image

import graph_utils
import utils

def raw_data_page():
    st.title("Raw Data")

    treated_flow = pd.read_csv("data/1_raw sensor data/1_treated_water.csv", index_col=0, parse_dates=True)
    tank = pd.read_csv("data/1_raw sensor data/2_tank_water_level.csv", index_col=0, parse_dates=True)
    system_flow = pd.read_csv("data/1_raw sensor data/3_system_flow.csv", index_col=0, parse_dates=True)
    pressure = pd.read_csv("data/1_raw sensor data/4_system_pressure.csv", index_col=0, parse_dates=True)

    data = pd.concat([
        treated_flow["Filtered Water Flow Rate, GPM"].rename("Treated Flow<br>(GPM)"),
        tank["WST Height, ft"].rename("Tank Level<br>(ft)"),
        system_flow["Master Meter Flow Rate, GPM"].rename("System Flow<br>(GPM)"),
        pressure["Distribution System Pressure, psi"].rename("System Pressure<br>(PSI)"),
                          ], axis=1)

    data["Date"] = data.index
    data["Date"] = pd.to_datetime(data["Date"])
    min_d, max_d = data["Date"].min().date(), data["Date"].max().date()
    date_win = st.slider("Select window", min_value=min_d, max_value=max_d, value=(min_d, max_d))
    st.divider()
    mask = (data["Date"] >= pd.Timestamp(date_win[0])) & (data["Date"] <= pd.Timestamp(date_win[1]))
    filtered_data = data.loc[mask].copy().drop(columns=["Date"])

    st.text(" ")
    st.markdown("""
        <span style='
            font-size: 20px;
            margin-top: 0; 
        '>
        Timestamps are according to Alaska Standard Time.
        </span>
        """, unsafe_allow_html=True)
    st.text(" ")

    fig = graph_utils.plot_time_series(
        data=filtered_data,
        height_single=300,
        vertical_spacing=0.05,
        line_kw=dict(line_width=2.5))

    # customized the y limits of the last plot - artifically ignore outlier
    fig.update_yaxes(range=[0, 100], row=4, col=1)
    fig.update_layout(margin=dict(t=0))
    st.plotly_chart(fig)




    st.text(" ")
    st.text(" ")
    st.divider()

    # Load all images
    img1 = Image.open("resources/1_treated_flow_sensor.jpg")
    img2 = Image.open("resources/2_demand_sensor.jpg") # This is "System Flow Meter"
    img3 = Image.open("resources/3_tank_level_sensor.jpg")
    img4 = Image.open("resources/4_pressure_sensor.jpg")

    # 1. Calculate the Target Ratio from img2 (System Flow Meter)
    w, h = img2.size
    reference_ratio = w / h

    # 2. Crop all other images to match this ratio
    img1_fixed = utils.crop_to_aspect_ratio(img1, target_ratio=reference_ratio)
    img2_fixed = img2 # Reference image stays as is
    img3_fixed = utils.crop_to_aspect_ratio(img3, target_ratio=reference_ratio)
    img4_fixed = utils.crop_to_aspect_ratio(img4, target_ratio=reference_ratio)

    # 3. Display in equal columns
    col1, col2, col3, col4 = st.columns(4)
    with col1:
        st.image(img1_fixed, caption="Treated Water Flow Rate Meter", use_container_width=True)
    with col2:
        st.image(img2_fixed, caption="System Flow Meter", use_container_width=True)
    with col3:
        st.image(img3_fixed, caption="Tank Water Level Sensor", use_container_width=True)
    with col4:
        st.image(img4_fixed, caption="System Pressure Sensor", use_container_width=True)