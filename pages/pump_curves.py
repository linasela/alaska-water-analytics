import numpy as np
import pandas as pd
import streamlit as st
import plotly.graph_objects as go
from plotly.subplots import make_subplots
from PIL import Image

import graph_utils
import utils

symbol_map = {
            "*": "star",
            "v": "triangle-down",
            "^": "triangle-up",
            "o": "circle",
            "s": "square",
            "d": "diamond",
            "+": "cross",
            "x": "x"
        }


def preprocess():
    df = pd.read_csv("data/2_pump curves/pressure_pump_curves.csv", index_col=0)

    # Filter clusters with at least 10 points
    df = df[df.groupby("cluster")["cluster"].transform("count") >= 10]

    # Change units
    df["flow_gpm"] = df["Master Meter Flow Rate_m3hr"] * 4.40287  # m3/hr to GPM
    df["pressure_psi"] = df["Distribution System Pressure Head, psi"]
    return df


def pump_curves_page():
    st.title("Pump Curves")

    df = preprocess()
    df["Date"] = df["Timestamp"]
    df["Date"] = pd.to_datetime(df["Date"])
    df = df.sort_values(["Date", "cluster"])

    # this allows the user to select aggregation resolution, removed for now
    # resample_hr = st.number_input(r"$\textsf{\Large Aggregation Resolution (Hours):}$",
    #                               min_value=1, max_value=24, value=2, step=1, width=300)
    resample_hr = 1
    df.index = df['Date']

    df = df.resample(f'{resample_hr}h').first()
    df = df.dropna(subset=["cluster"])  # the aggregation may produce NaNs
    st.text(" ")

    min_d, max_d = df["Date"].min().date(), df["Date"].max().date()
    date_win = st.slider("Select window", min_value=min_d, max_value=max_d, value=(min_d, max_d))
    st.divider()
    mask = (df["Date"] >= pd.Timestamp(date_win[0])) & (df["Date"] <= pd.Timestamp(date_win[1]))
    dfv = df.loc[mask].copy()

    # UPDATED: Changed column_widths to [0.5, 0.5] so the right plot isn't squished
    fig = make_subplots(
        rows=1, cols=2, 
        subplot_titles=("Pump Curve (Q-H)", "System Pressure (PSI)"),
        column_widths=[0.5, 0.5] 
    )
    legend_items = {7: 1, 8: 2, 9: 3, 10: 4, 11: 5, 12: 6, 13: 7, 14: 8, 15: 9}
    
    # UPDATED: Iterate through clusters in numerical order using sorted().
    # This ensures the legend is ordered logically (Cluster 1, 2, 3...) 
    # rather than the random order in which they appear in the data.
    for i, cl in enumerate(sorted(df["cluster"].unique())):
        
        sub_all = df[df["cluster"] == cl]     # Full dataset for this cluster
        sub_view = dfv[dfv["cluster"] == cl]  # Data within the selected date window

        # UPDATED: Create a specific snapshot for the Time Series (Right Plot).
        # We filter for only ONE data point per week to reduce noise and allow discrete comparison.
        # Criteria: Thursday (dayofweek=3) at Midnight (00:00).
        # dayofweek mapping: 0=Mon, 1=Tue, 2=Wed, 3=Thu, 4=Fri, 5=Sat, 6=Sun
        ts_sub_view = sub_view[
            (sub_view.index.dayofweek == 3) & 
            (sub_view.index.hour == 0)
        ]

        if sub_all.empty:
            continue

        color = graph_utils.COLORS[i]
        llegend_label = f"cluster-{legend_items[int(cl)]}" 
        rank = legend_items[int(cl)] # The display number (1-9) used for sorting

        # --- LEFT TRACE: Pump Curve (Q-H) ---
        # UPDATED: Set showlegend=True on this trace.
        # REASON: This plot uses 'sub_view' (the full dataset for the window), so it is guaranteed
        # to contain data for all 9 clusters. This ensures the legend is always complete.
        fig.add_trace(
            go.Scatter(
                x=sub_view["flow_gpm"], y=sub_view["pump_head_ft"],
                mode="markers",
                marker=dict(color=color, size=6, line=dict(width=0.2, color="DarkSlateGrey")),
                name=f"Cluster {rank}",
                legendgroup=llegend_label,
                showlegend=True,  
                legendrank=rank   # UPDATED: Explicitly force the legend to follow numerical order
            ),
            row=1, col=1
        )

        # --- RIGHT TRACE: Time Series (System Pressure) ---
        # UPDATED: Set showlegend=False on this trace.
        # REASON: This plot uses 'ts_sub_view' (the weekly snapshot). Some clusters might not
        # have occurred on a Thursday at 00:00, so they would be missing from this plot.
        # Since it shares the same 'legendgroup', toggling the Left Trace in the legend will controls this one too.
        fig.add_trace(
            go.Scatter(
                x=ts_sub_view["Date"], y=ts_sub_view["pressure_psi"],
                mode="markers",
                marker=dict(color=color, size=8, line=dict(width=0.2, color="DarkSlateGrey")),
                name=f"Cluster {rank}",
                legendgroup=llegend_label,
                showlegend=False, 
                legendrank=rank
            ),
            row=1, col=2,
        )

    fig.update_xaxes(title_text="Flow Rate (GPM)", row=1, col=1)
    fig.update_yaxes(title_text="Pump Head (ft)", row=1, col=1)

    fig.update_xaxes(title_text="Date", row=1, col=2)
    fig.update_yaxes(title_text="System Pressure (PSI)", row=1, col=2)

    fig.update_layout(height=600)
    fig.update_layout(
        legend=dict(
            orientation="h",  # Set legend orientation to horizontal
            xanchor="center",  # Anchor the legend's horizontal position to its center
            x=0.5,  # Position the legend horizontally at the center of the figure
            y=-0.2  # Position the legend vertically below the plot area # UPDATED: Changed from -0.4 to -0.15 (brings it much closer)
        )
    )
    # UPDATED: Increased bottom margin (b=1 -> b=60) to hold the legend
    # If b is too small, the legend might get cut off at the bottom.
    fig.update_layout(margin=dict(l=10, r=10, t=50, b=60))

    # Axis Ticks (10px)
    fig.update_xaxes(tickfont=dict(size=utils.AXIS_TICK_SIZE))
    fig.update_yaxes(tickfont=dict(size=utils.AXIS_TICK_SIZE))

    # Axis Titles (12px)
    fig.update_xaxes(title_font=dict(size=utils.AXIS_TITLE_SIZE))
    fig.update_yaxes(title_font=dict(size=utils.AXIS_TITLE_SIZE))

    # Subplot Titles / Annotations (16px)
    fig.update_annotations(font=dict(size=utils.CHART_TITLE_SIZE))
    
    st.plotly_chart(fig, use_container_width=True)


    st.divider()

    curves = pd.DataFrame({'a': [-0.006755334, -0.006755334, -0.006755334, -0.006755334, -0.006755334, -0.006755334,
                                 -0.006755334, -0.006755334, -0.006755334
                                 ],
                           'b': [0.306215982, 0.322547501, 0.33887902, 0.355210539, 0.371542058, 0.387873577,
                                 0.404205096, 0.420536615, 0.436868135
                                 ],
                           'c': [31.18835733, 34.60382899, 38.19672776, 41.96705362, 45.91480658, 50.03998664,
                                 54.34259381, 58.82262807, 63.48008943
                                 ],
                           'cluster': [7, 8, 9, 10, 11, 12, 13, 14, 15]})

    def hard_coded_curves_pred(q, p, l):
        target_pressure_head = p * 2.31  # psi to ft
        curves['estimated_head'] = curves['a'] * (q ** 2) + curves['b'] * q + curves['c']
        calculated_required_head = target_pressure_head - l
        curves['adjusted_head'] = abs(curves['estimated_head'] - calculated_required_head)
        min_index = curves['adjusted_head'].idxmin()
        closest_curve = curves.loc[min_index, 'cluster']

        return closest_curve

# -------------------------------------------------------------------------
    # REPLACE THE BLOCK YOU PASTED WITH THIS:
    # -------------------------------------------------------------------------


    # Create a 2-column layout: Left for Inputs, Right for Images
    col_inputs, col_images = st.columns([1, 1.5], gap="large")

    # --- LEFT COLUMN: Vertical Inputs -----
    with col_inputs:
        st.markdown("### **Pump Control Panel**")
        st.write("Enter the system flow rate, tank level, and target system pressure to get an operating pump curve.")
        st.text(" ") 

        # 1. Flow (System Flow Rate)
        q = st.number_input("Flow (GPM)", min_value=0.0, max_value=65.0, value=50.0, key="q_input", step=0.1)
        
        # 2. Level (MOVED UP)
        l = st.number_input("Tank Level (ft)", min_value=0.0, max_value=22.0, value=20.0, key="l_input", step=0.1)
        
        # 3. Pressure (MOVED DOWN)
        p = st.number_input("Desired System Pressure (PSI)", min_value=0.0, max_value=100.0, value=32.0, key="p_input", step=0.1)
        
        st.text(" ") 
        
        try:
            # Note: The function still needs arguments in the specific order defined in the function: (q, p, l)
            cluster = hard_coded_curves_pred(q, p, l)
            display_label = legend_items[int(cluster)]
            
            with st.container(border=True):
                st.metric("Required Speed Cluster", display_label)
                
        except Exception as e:
            st.error(f"Error: {e}")

    # --- RIGHT COLUMN: Side-by-Side Images ---
    with col_images:
    # ... inside the 'with col_images:' block ...

        img1 = Image.open("resources/5_pumps.jpg")
        img2 = Image.open("resources/6_pump_speed_change.jpg")

        # FIX: Crop both to the exact same aspect ratio (4:3 = 1.33)
        # This prevents one from being taller than the other
        img1_fixed = utils.crop_to_aspect_ratio(img1, target_ratio=0.93)
        img2_fixed = utils.crop_to_aspect_ratio(img2, target_ratio=0.93)

        i1, i2 = st.columns(2)
        with i1:
            st.image(img1_fixed, caption="System Pumps", use_container_width=True)
        with i2:
            st.image(img2_fixed, caption="Speed Control Panel", use_container_width=True)