import pandas as pd
import streamlit as st
import plotly.graph_objects as go
import graph_utils
import utils

ORANGE = "#bf5700"
GREY = "#c8cacc"


def water_losses_page():
    st.title("Backwash Frequency, Volume, Duration")

    df = pd.read_csv("data/backwash_plot_data_comprehensive.csv")

    df["Date"] = df["timestamp"]
    df["Date"] = pd.to_datetime(df["Date"])
    min_d, max_d = df["Date"].min().date(), df["Date"].max().date()
    date_win = st.slider("Select window", min_value=min_d, max_value=max_d, value=(min_d, max_d))
    st.divider()
    mask = (df["Date"] >= pd.Timestamp(date_win[0])) & (df["Date"] <= pd.Timestamp(date_win[1]))
    df = df.loc[mask].copy()

    # Ensure timestamps are real datetimes
    df["timestamp"] = pd.to_datetime(df["timestamp"])
    df["paired_timestamp"] = pd.to_datetime(df["paired_timestamp"])

    # df["volume_ft3"] = df["volume_m3"] * 35.3147  # m3 to ft3
    df["volume_gal"] = df["volume_m3"] * 264.172  # m3 to Gallons

    events = df[df["data_type"] == "backwash_event"].copy()
    process = df[df["data_type"] == "process_duration"].copy()

    # Build lists of (start, end, volume) pairs
    event_pairs = events[events["event_type"] == "backwash_event_start"][[
        "timestamp", "paired_timestamp", "volume_gal" # Changed to volume_gal
    ]]
    duration_pairs = process[process["event_type"] == "process_start"][[
        "timestamp", "paired_timestamp"
    ]]

    # For a neat y-axis limit
    y_max = 1.0 * event_pairs["volume_gal"].max()

    fig = go.Figure()
    # ---------------- Phase 1 : grey background spans ----------------------------
    for start, end in duration_pairs.itertuples(index=False):
        # --- draw the grey band as a SHAPE (no change) -------------------------
        fig.add_trace(
            go.Scatter(
                x=[start], y=[y_max],
                mode="lines",
                marker=dict(size=20, color="rgba(0,0,0,0)"),  # invisible
                customdata=[[start, end]],
                hovertemplate=(
                    f"<span style='color:{GREY};'>"
                    "<b>Phase 1 : Backwash Process Duration</b><br>"
                    "Start : %{customdata[0]|%Y-%m-%d %H:%M}<br>"
                    "End   : %{customdata[1]|%Y-%m-%d %H:%M}"
                    "</span>"
                    "<extra></extra>"

                ),
                showlegend=False,
                name=""
            )
        )

        fig.add_shape(
            type="rect",
            x0=start, x1=end, y0=0, y1=y_max,
            xref="x", yref="y",
            fillcolor=GREY,
            line_width=0,
            layer="below"
        )

    # ---------------- Phase 2 : orange rectangles --------------------------------
    hover_x = []
    hover_y = []
    hover_cd = []
    line_x = []
    line_y = []
    for start, end, vol in event_pairs.itertuples(index=False):
        # 1) true-duration orange rectangle as a shape
        fig.add_shape(
            type="rect",
            x0=start, x1=end, y0=0, y1=vol,
            xref="x", yref="y",
            fillcolor=ORANGE,
            line_width=0,
            layer="below"
        )

        # 2) a visible vertical line at the event start (pixel-wide, easy to see)
        line_x.extend([start, start, None])  # None breaks the segment between events
        line_y.extend([0, vol, None])

        # 3) invisible hover marker at the midpoint (for nice tooltips)
        mid = start + (end - start) / 2
        hover_x.append(mid)
        hover_y.append(vol)  # doesn’t matter much; we use customdata
        hover_cd.append([start, end, vol])

    # trace for visible orange lines (no hover)
    fig.add_trace(
        go.Scatter(
            x=line_x,
            y=line_y,
            mode="lines",
            line=dict(color=ORANGE, width=2.5),
            hoverinfo="skip",  # <– no hover from these, only for visual
            showlegend=False,
            name=""
        )
    )

    # trace for hover only (invisible markers)
    fig.add_trace(
        go.Scatter(
            x=hover_x,
            y=hover_y,
            mode="markers",
            marker=dict(size=20, color="rgba(0,0,0,0)"),  # invisible
            customdata=hover_cd,
            hovertemplate=(
                f"<span style='color:{ORANGE};'>"
                "<b>Phase 2 : Backwash Event</b><br>"
                "Start : %{customdata[0]|%Y-%m-%d %H:%M}<br>"
                "End   : %{customdata[1]|%Y-%m-%d %H:%M}<br>"
                "Volume: %{customdata[2]:.2f} Gallons"
                "</span>"
                "<extra></extra>"
            ),
            showlegend=False,
            name=""
        )
    )

    # ---------------- Dummy traces for legend icons ------------------------------
    fig.add_trace(go.Scatter(
        x=[None], y=[None],
        mode="markers",
        marker=dict(size=10, color=GREY),
        name="Phase 1 : Backwash Process Duration"
    ))
    fig.add_trace(go.Scatter(
        x=[None], y=[None],
        mode="markers",
        marker=dict(size=10, color=ORANGE),
        name="Phase 2 : Backwash Event"
    ))

    fig.update_yaxes(
        title_text="Backwash Volume (Gallons)",
        title_font_size=utils.AXIS_TITLE_SIZE,
        range=[0, y_max],
        tickfont_size=utils.AXIS_TITLE_SIZE,
    )

    fig.update_xaxes(
        title_text="Date",
        title_font_size=utils.AXIS_TITLE_SIZE,  # Direct replacement: 16 -> 12px variable
        tickfont_size=utils.AXIS_TICK_SIZE,     # Direct replacement: 16 -> 10px variable
    )

    fig.update_layout(

        height=500,
        legend=dict(
            orientation="h",
            yanchor="bottom", y=1.02,
            xanchor="left", x=0,
            font=dict(size=14)
        ),
        margin=dict(l=50, r=20, t=30, b=20),
        hovermode="x",
        yaxis=dict(showgrid=False)
    )

    fig.update_xaxes(tickfont=dict(size=utils.AXIS_TICK_SIZE))
    fig.update_yaxes(tickfont=dict(size=utils.AXIS_TICK_SIZE))
    fig.update_xaxes(title_font=dict(size=utils.AXIS_TITLE_SIZE))
    fig.update_yaxes(title_font=dict(size=utils.AXIS_TITLE_SIZE))
    st.plotly_chart(fig, use_container_width=True)


    # ---------------- Compute metrics -------------------------------------------
    # (Make sure you have the volume_gal calculation lines we added earlier up here)
    
    st.text(" ")
    st.markdown("### **Summary Statistics**")
    
    # Create 3 columns for the cards
    col1, col2, col3 = st.columns(3)

    # Card 1: Backwash Events
    with col1:
        with st.container(border=True):
            st.metric(
                label="Backwash Events",
                value=f"{int(len(events))}"
            )

    # Card 2: Total Volume
    with col2:
        with st.container(border=True):
            st.metric(
                label="Total Volume",
                value=f"{events['volume_gal'].sum():,.0f} gal"
            )

    # Card 3: Average Event Volume
    with col3:
        with st.container(border=True):
            st.metric(
                label="Avg Event Volume",
                value=f"{events['volume_gal'].mean():,.0f} gal"
            )

    # FORCE BREATHING SPACE at the bottom
    st.markdown("<div style='height: 50px;'></div>", unsafe_allow_html=True)