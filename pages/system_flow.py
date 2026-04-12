import numpy as np
import pandas as pd
import calendar
import streamlit as st
import plotly.graph_objects as go
from plotly.subplots import make_subplots

import graph_utils
import utils

## just to make sure
# ---------------------------------------------------------
# Drift detection styling
# ---------------------------------------------------------
DRIFT_FLOW_COLOR = graph_utils.COLORS[0]
DRIFT_TREND_COLOR = graph_utils.COLORS[1]
DRIFT_PREALERT_FILL = "rgba(191, 87, 0, 0.14)"   # light UT-orange tint
DRIFT_NON_EVENT_FILL = "rgba(200, 202, 204, 0.28)"  # grey
DRIFT_START_LINE = "#bf5700"
DRIFT_ALERT_LINE = "#FF6B6B"
DRIFT_END_LINE = "#7a7a7a"


def load_drift_results():
    """
    Load drift results from the dashboard data folder.
    Keep this relative so the dashboard works on any machine.
    """
    drift = pd.read_csv("data/real_time_results1.csv")
    drift["Timestamp"] = pd.to_datetime(drift["Timestamp"])
    drift = drift.sort_values("Timestamp").reset_index(drop=True)

    bool_cols = ["Is_Over_Zero", "Is_Over_Threshold", "Is_Event"]
    for col in bool_cols:
        if col in drift.columns:
            drift[col] = drift[col].astype(bool)

    return drift


def build_drift_intervals(drift: pd.DataFrame) -> list[dict]:
    """
    Build interval records from contiguous Is_Over_Threshold runs.

    For each threshold interval:
      - start_time = first point where Is_Over_Threshold becomes True
      - end_time   = last point before it returns False
      - alert_time = first point where Is_Event becomes True inside that interval
      - event_end  = first timestamp where Is_Event flips back to False after alert
    """
    intervals = []

    mask = drift["Is_Over_Threshold"].fillna(False)
    group_id = (mask != mask.shift(fill_value=False)).cumsum()

    for _, grp in drift.groupby(group_id):
        if not bool(grp["Is_Over_Threshold"].iloc[0]):
            continue

        start_time = grp["Timestamp"].iloc[0]
        end_time = grp["Timestamp"].iloc[-1]

        # Event starts inside this over-threshold run
        event_rows = drift[
            (drift["Timestamp"] >= start_time) &
            (drift["Timestamp"] <= end_time) &
            (drift["Is_Event"])
        ]

        if event_rows.empty:
            intervals.append({
                "start_time": start_time,
                "alert_time": None,
                "event_end": None,
                "end_time": end_time,
                "flagged": False,
            })
            continue

        alert_time = event_rows["Timestamp"].iloc[0]

        # Find when Is_Event changes from True -> False after alert_time
        after_alert = drift[drift["Timestamp"] >= alert_time].copy()
        event_end_rows = after_alert[
            (~after_alert["Is_Event"]) &
            (after_alert["Is_Event"].shift(fill_value=False))
        ]

        if not event_end_rows.empty:
            event_end = event_end_rows["Timestamp"].iloc[0]
        else:
            event_end = drift["Timestamp"].iloc[-1]

        intervals.append({
            "start_time": start_time,
            "alert_time": alert_time,
            "event_end": event_end,
            "end_time": end_time,
            "flagged": True,
        })

    return intervals


def make_drift_detection_figure(drift: pd.DataFrame, intervals: list[dict]) -> go.Figure:
    """
    Two-panel figure:
      1) Flow
      2) Trend

    Overlays are drawn on the upper subplot only.
    """
    fig = make_subplots(
        rows=2,
        cols=1,
        shared_xaxes=True,
        vertical_spacing=0.08,
        row_heights=[0.62, 0.38],
    )

    # ---------- Upper subplot: flow ----------
    fig.add_trace(
        go.Scatter(
            x=drift["Timestamp"],
            y=drift["Flow_Rate"],
            mode="lines",
            name="Flow (GPM)",
            line=dict(color=DRIFT_FLOW_COLOR, width=2.2),
            hovertemplate="Time: %{x|%Y-%m-%d %H:%M}<br>Flow: %{y:,.2f} GPM<extra></extra>",
        ),
        row=1, col=1
    )

    # ---------- Lower subplot: trend ----------
    fig.add_trace(
        go.Scatter(
            x=drift["Timestamp"],
            y=drift["Trend"],
            mode="lines",
            name="Trend (GPM)",
            line=dict(color=DRIFT_TREND_COLOR, width=1.8),
            hovertemplate="Time: %{x|%Y-%m-%d %H:%M}<br>Trend: %{y:.2f} GPM<extra></extra>",
        ),
        row=2, col=1
    )
    # Optional zero line on trend panel
    fig.add_hline(
        y=0,
        line=dict(color="rgba(80,80,80,0.45)", dash="dash", width=1),
        row=2, col=1
    )

    # ---------- Event overlays on top panel ----------
    for i, item in enumerate(intervals):
        start_time = item["start_time"]
        alert_time = item["alert_time"]
        event_end = item["event_end"]
        end_time = item["end_time"]
        flagged = item["flagged"]

        if flagged:
            # pre-alert shaded region: threshold start -> alert time
            fig.add_vrect(
                x0=start_time,
                x1=alert_time,
                fillcolor=DRIFT_PREALERT_FILL,
                opacity=1.0,
                line_width=0,
                layer="below",
                row=1, col=1
            )

            # start line
            fig.add_vline(
                x=start_time,
                line=dict(color=DRIFT_START_LINE, width=2, dash="dot"),
                row=1, col=1
            )

            # alert/event line
            fig.add_vline(
                x=alert_time,
                line=dict(color=DRIFT_ALERT_LINE, width=2, dash="solid"),
                row=1, col=1
            )

            # event end line
            fig.add_vline(
                x=event_end,
                line=dict(color=DRIFT_END_LINE, width=2, dash="dash"),
                row=1, col=1
            )

        else:
            # non-event threshold run: grey shading start -> back under threshold
            fig.add_vrect(
                x0=start_time,
                x1=end_time,
                fillcolor=DRIFT_NON_EVENT_FILL,
                opacity=1.0,
                line_width=0,
                layer="below",
                row=1, col=1
            )

            fig.add_vline(
                x=start_time,
                line=dict(color=DRIFT_END_LINE, width=2, dash="dot"),
                row=1, col=1
            )

    # Dummy legend entries for shapes/markers
    fig.add_trace(
        go.Scatter(
            x=[None], y=[None],
            mode="lines",
            line=dict(color=DRIFT_START_LINE, width=2, dash="dot"),
            name="Start time"
        ),
        row=1, col=1
    )
    fig.add_trace(
        go.Scatter(
            x=[None], y=[None],
            mode="lines",
            line=dict(color=DRIFT_ALERT_LINE, width=2, dash="solid"),
            name="Alert time"
        ),
        row=1, col=1
    )
    fig.add_trace(
        go.Scatter(
            x=[None], y=[None],
            mode="lines",
            line=dict(color=DRIFT_END_LINE, width=2, dash="dash"),
            name="Event clears"
        ),
        row=1, col=1
    )
    fig.add_trace(
        go.Scatter(
            x=[None], y=[None],
            mode="markers",
            marker=dict(size=10, color=DRIFT_PREALERT_FILL),
            name="Pre-alert period"
        ),
        row=1, col=1
    )
    fig.add_trace(
        go.Scatter(
            x=[None], y=[None],
            mode="markers",
            marker=dict(size=10, color=DRIFT_NON_EVENT_FILL),
            name="Non-event case"
        ),
        row=1, col=1
    )

    # Shared styling to match the rest of the dashboard
    fig.update_yaxes(
        title_text="Flow (GPM)",
        title_font=dict(size=utils.AXIS_TITLE_SIZE),
        tickfont=dict(size=utils.AXIS_TICK_SIZE),
        row=1, col=1
    )
    fig.update_yaxes(
        title_text="Trend (GPM)",
        title_font=dict(size=utils.AXIS_TITLE_SIZE),
        tickfont=dict(size=utils.AXIS_TICK_SIZE),
        row=2, col=1
    )
    fig.update_xaxes(
        title_text="Time",
        title_font=dict(size=utils.AXIS_TITLE_SIZE),
        tickfont=dict(size=utils.AXIS_TICK_SIZE),
        row=2, col=1
    )

    fig.update_annotations(font=dict(size=utils.CHART_TITLE_SIZE))

    fig.update_layout(
        height=700,
        hovermode="x unified",
        margin=dict(l=20, r=20, t=50, b=20),
        legend=dict(
            orientation="h",
            yanchor="bottom",
            y=1.02,
            xanchor="left",
            x=0,
            font=dict(size=utils.AXIS_TITLE_SIZE)
        )
    )

    return fig

def system_flow_page():
    st.markdown("""
        <style>
        .stHeadingContainer {
            margin-bottom: -20px;
        }
        </style>
        """, unsafe_allow_html=True)

    st.title("System Flow")
    DEMAND_COL = "Master Meter Flow Rate, GPM"

    data = pd.read_csv("data/raw_timeseries_data.csv", index_col=0)
    data = pd.read_csv("data/1_raw sensor data/3_system_flow.csv", index_col=0)
    data.index = pd.to_datetime(data.index)
    data = data.resample("60min").mean()  # ensure regular 1-h intervals

    freq_map = {
        "Daily": "D",
        "Weekly": "W",
        "Monthly": "MS",
        "Annually": "YS",
    }
    agg_map = {
        "Average": "mean",
        "Sum": "sum",
        "Maximum": "max",
        "Minimum": "min",
        "Median": "median",
    }

    col1, col2 = st.columns([1, 3])
    with col1:
        freq_label = st.selectbox("Resampling period", list(freq_map.keys()), index=1)
        freq = freq_map[freq_label]
    with col2:
        # agg_for_plot = st.selectbox("Aggregation for plot", list(agg_map.keys()), index=0)
        period_options = build_period_options(data.index, freq_label)
        selected_periods = st.multiselect("Select periods to present", period_options, key="selected_periods")

    def _select_all():
        st.session_state.selected_periods = period_options

    st.button("Select all", on_click=_select_all)

    #######################################################################################################
    # aggregated plot - keep for optional future use
    x_domain, x_kind = get_x_domain(freq_label)

    # aligned = {}
    # for p in selected_periods:
    #     if freq_label == "Daily":
    #         label = pd.Timestamp(p).strftime("%Y-%m-%d")
    #         aligned[label] = series_for_daily(data[DEMAND_COL].astype(float), p, how=agg_map[agg_for_plot])
    #     elif freq_label == "Weekly":
    #         start, end = p.split(" - ")
    #         label = f"{pd.Timestamp(start).date()} → {pd.Timestamp(end).date()}"
    #         aligned[label] = series_for_weekly(data[DEMAND_COL].astype(float), start, end, how=agg_map[agg_for_plot])
    #     elif freq_label == "Monthly":
    #         # p is "YYYY-MM"
    #         period = pd.Period(p, freq="M")
    #         ts = period.to_timestamp()
    #         label = ts.strftime("%b %Y")  # e.g. "Jan 2023"
    #         aligned[label] = series_for_monthly(
    #             data[DEMAND_COL].astype(float),
    #             year=ts.year,
    #             month=ts.month,
    #             how=agg_map[agg_for_plot],
    #         )
    #     elif freq_label == "Annually":
    #         year = int(p)
    #         label = str(year)
    #         aligned[label] = series_for_monthly_by_year(
    #             data[DEMAND_COL].astype(float),
    #             year=year,
    #             how=agg_map[agg_for_plot],
    #         )
    #######################################################################################################
    st.subheader("Hourly profiles", )
    aligned = {}
    hourly_fig = go.Figure()
    sys_flow_series = data[DEMAND_COL].astype(float)
    
    if freq_label == "Daily":
        x_hours = list(range(24))
        for i, p in enumerate(selected_periods):
            label = pd.Timestamp(p).strftime("%Y-%m-%d")
            hourly_ser = series_for_daily(sys_flow_series, p, how="mean")
            hourly_fig.add_trace(
                go.Scatter(
                    x=x_hours,
                    y=hourly_ser.values,
                    mode="lines",
                    line=dict(color=graph_utils.COLORS[i % len(graph_utils.COLORS)]),
                    name=label,
                )
            )
            aligned[label] = hourly_ser
        # UPDATED: Explicit title
        hourly_fig.update_xaxes(title="Hour of the day")

    if freq_label == "Weekly":
        # Normalize each selected week to an "hour of week" axis: 0..167
        x_hours = list(range(24 * 7))
        for i, p in enumerate(selected_periods):
            start, end = p.split(" - ")
            hourly_ser = hourly_series_for_week(sys_flow_series, start, end)
            hourly_fig.add_trace(
                go.Scatter(
                    x=x_hours[:len(hourly_ser)],
                    y=hourly_ser.values,
                    mode="lines",
                    line=dict(color=graph_utils.COLORS[i % len(graph_utils.COLORS)]),
                    name=p,
                    hovertemplate='(%{x:.1f}, %{y:.1f})<br>%{fullData.name}<extra></extra>'

                )
            )
            aligned[p] = hourly_ser
        
        # UPDATED: X-axis shows Day of Week instead of Hours
        tick_vals = [i * 24 for i in range(7)]
        tick_text = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
        hourly_fig.update_xaxes(title="Day of the week", tickvals=tick_vals, ticktext=tick_text)

    elif freq_label == "Monthly":
        # Normalize each selected month to an "hour of month" axis: 0..(31*24-1)
        x_hours = list(range(31 * 24))
        for i, p in enumerate(selected_periods):
            period = pd.Period(p, freq="M")
            ts = period.to_timestamp()
            label = ts.strftime("%b %Y")  # e.g. "Jan 2023"

            hourly_ser = hourly_series_for_month_aligned(sys_flow_series, ts.year, ts.month)
            if hourly_ser.empty:
                continue

            hourly_fig.add_trace(
                go.Scatter(
                    x=x_hours[:len(hourly_ser)],
                    y=hourly_ser.values,
                    mode="lines",
                    line=dict(color=graph_utils.COLORS[i % len(graph_utils.COLORS)]),
                    name=label,
                    hovertemplate='(%{x:.1f}, %{y:.1f})<br>%{fullData.name}<extra></extra>'
                )
            )
            aligned[p] = hourly_ser
            
        # UPDATED: X-axis shows Day of Month (every 5 days)
        days = [1, 5, 10, 15, 20, 25, 30]
        tick_vals = [(d - 1) * 24 for d in days]
        tick_text = [str(d) for d in days]
        hourly_fig.update_xaxes(title="Day of the month", tickvals=tick_vals, ticktext=tick_text)

    elif freq_label == "Annually":
        # Normalize each selected year to an "hour of year" axis: 0..(365*24-1)
        x_hours = list(range(365 * 24))
        for i, p in enumerate(selected_periods):
            year = int(p)
            label = str(year)
            hourly_ser = hourly_series_for_year_aligned(sys_flow_series, year)
            if hourly_ser.empty:
                continue
            hourly_fig.add_trace(
                go.Scatter(
                    x=x_hours[:len(hourly_ser)],
                    y=hourly_ser.values,
                    mode="lines",
                    line=dict(color=graph_utils.COLORS[i % len(graph_utils.COLORS)]),
                    name=label,
                    hovertemplate='(%{x:.1f}, %{y:.1f})<br>%{fullData.name}<extra></extra>'
                )
            )
            aligned[p] = hourly_ser
        
        # UPDATED: X-axis shows Month Name
        months = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
        days_in_month = [31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31]
        # Cumulative hours at the start of each month
        tick_vals = np.cumsum([0] + days_in_month[:-1]) * 24
        hourly_fig.update_xaxes(title="Month of the year", tickvals=tick_vals, ticktext=months)

    hourly_fig.update_layout(
        yaxis_title="Consumption (GPM)",
        yaxis=dict(tickformat=",.0f"),
    )
    # Apply global font sizes
    hourly_fig.update_xaxes(tickfont=dict(size=utils.AXIS_TICK_SIZE))
    hourly_fig.update_yaxes(tickfont=dict(size=utils.AXIS_TICK_SIZE))
    hourly_fig.update_xaxes(title_font=dict(size=utils.AXIS_TITLE_SIZE))
    hourly_fig.update_yaxes(title_font=dict(size=utils.AXIS_TITLE_SIZE))
    hourly_fig.update_layout(margin=dict(t=5))
    st.plotly_chart(hourly_fig, use_container_width=True)

    # Add Statistics table
    def summarize_period(ser: pd.Series) -> pd.Series:
        s = ser.dropna()
        return pd.Series({
            "Average (GPM)": s.mean(),
            "Min (GPM)": s.min(),
            "Max (GPM)": s.max(),
            # UPDATED: Convert Flow (GPM) * Time (60 min) = Volume (Gallons)
            "Total (Gal)": s.sum() * 60.0,
        })
    # Rows = selected periods (labels), Columns = stats
    stats_df = pd.DataFrame({label: summarize_period(ser) for label, ser in aligned.items()}).T

    # Optional: nice formatting
    fmt = {c: "{:,.2f}" for c in stats_df.columns}

    st.text(" ")
    st.subheader("Aggregated Statistics", )
    csv = stats_df.to_csv(index=True).encode("utf-8")
    st.download_button(
        label="Download Table",
        data=csv,
        file_name="statistics.csv",
        mime="text/csv",
    )

    def stats_table_plotly(df, col_width=120):

        # Build header + cells
        header_vals = ([df.index.name or "Period"] + list(df.columns))
        cells_vals = [df.index.astype(str).tolist()] + [df[c].tolist() for c in df.columns]

        fig = go.Figure(data=[go.Table(
            columnwidth=[col_width] * len(header_vals),
            header=dict(values=header_vals,
                        align="center",
                        # Header matches recommended 16px Bold
                        font=dict(size=utils.CHART_TITLE_SIZE, weight='bold'),
                        height=36),
            cells=dict(values=cells_vals,
                       align="center",
                       height=36,
                       format=[None] + [",.2f"] * len(df.columns),
                       # Cells match recommended 12px (Table Value)
                       font=dict(size=utils.AXIS_TITLE_SIZE))
        )])
        # Auto height: ~row_count * row_height + header
        fig.update_layout(margin=dict(l=0, r=0, t=0, b=0),
                          height=min(250, int((len(df) + 1) * 32 + 40))
                          )
        st.plotly_chart(fig, use_container_width=True)

    stats_table_plotly(stats_df)

    st.subheader("Monthly Totals", )
    # Data was resampled above to hourly resolution
    # convert data to hourly units: from GPM to gallons per hour
    data[DEMAND_COL] = data[DEMAND_COL].astype(float) * 60.0
    # Now we sum hours per month-year thereby getting total gallons per month in Gallons units
    totals = data[DEMAND_COL].astype(float).groupby([data.index.month, data.index.year]).sum()
    totals = totals.reset_index()
    totals.columns = ["month", "year", "total"]

    pivot_df = totals.pivot(index="month", columns="year", values="total")
    fig = go.Figure()
    for i, year in enumerate(pivot_df.columns):
        months = pivot_df.index
        month_names = [calendar.month_name[m] for m in months]
        values = pivot_df[year].values / 1000000  # in millions of gallons
        color = graph_utils.BAR_COLORS[i]

        hover = (
            f"<span style='color:{color};'>"
            # UPDATED: Changed 'GPM' to 'MG' and added decimal places (.2f)
            "%{customdata[0]} %{customdata[1]}: %{y:,.2f} MG"
            "</span><extra></extra>"
        )

        fig.add_trace(
            go.Bar(
                x=[calendar.month_name[m] for m in pivot_df.index],  # month names
                y=values,
                name=str(year),
                customdata=np.stack([month_names, np.full(len(values), year)], axis=-1),
                hovertemplate=hover,
                marker=dict(
                    color=graph_utils.BAR_COLORS[i],
                    line=dict(
                        color="black",  # edge color
                        width=1  # edge thickness
                    )
                )
            )
        )

    # Update layout
    fig.update_layout(
        barmode="group",  # side-by-side grouped bars
        yaxis_title="Monthly Consumption<br>(MG)",
        yaxis=dict(tickformat=",.0f")
    )

    fig.update_xaxes(tickfont=dict(size=utils.AXIS_TICK_SIZE))
    fig.update_yaxes(tickfont=dict(size=utils.AXIS_TICK_SIZE))
    fig.update_xaxes(title_font=dict(size=utils.AXIS_TITLE_SIZE))
    fig.update_yaxes(title_font=dict(size=utils.AXIS_TITLE_SIZE))
    fig.update_layout(margin=dict(t=0))
    st.plotly_chart(fig, use_container_width=True)


    st.divider()
    st.subheader("Drift Detection")

    drift = load_drift_results()

    # Optional date filter for this section only
    drift["Date"] = drift["Timestamp"].dt.date
    drift_min = drift["Timestamp"].min().date()
    drift_max = drift["Timestamp"].max().date()

    drift_window = st.slider(
        "Select drift detection window",
        min_value=drift_min,
        max_value=drift_max,
        value=(drift_min, drift_max),
        key="drift_window"
    )

    drift_filtered = drift[
        (drift["Timestamp"] >= pd.Timestamp(drift_window[0])) &
        (drift["Timestamp"] <= pd.Timestamp(drift_window[1]) + pd.Timedelta(days=1) - pd.Timedelta(seconds=1))
    ].copy()

    intervals = build_drift_intervals(drift_filtered)
    drift_fig = make_drift_detection_figure(drift_filtered, intervals)
    st.plotly_chart(drift_fig, use_container_width=True)


def build_period_options(idx: pd.DatetimeIndex, mode: str):
    idx = idx.sort_values()
    if mode == "Daily":
        # unique calendar dates present in data
        dates = pd.to_datetime(idx.date).unique()
        # return label and value both as date for simplicity
        options = [(d.strftime("%Y-%m-%d")) for d in dates]
        return options

    if mode == "Weekly":
        # ISO weeks aligned to Monday. For each week, show [start..end]
        weeks = idx.to_series().dt.to_period("W-MON").unique()
        options = []
        for w in weeks:
            start = w.start_time.normalize()
            end = w.end_time.normalize()
            label = f"{start.date()} - {end.date()}"
            options.append((label))
        return options

    if mode == "Monthly":
        # unique month-year periods present in the data
        months = idx.to_period("M").unique()
        # store as YYYY-MM; we can pretty-print later as "Jan 2023"
        options = [m.strftime("%Y-%m") for m in months]
        return options

    if mode == "Annually":
        years = pd.Index(idx.year.unique()).sort_values()
        options = [f"{int(y)}" for y in years]
        return options

    return []


def get_x_domain(mode: str):
    if mode == "Daily":
        # hours 0..23
        return list(range(24)), "hour"
    if mode == "Weekly":
        # Monday - Sunday mapped to 0..6
        days = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
        return days, "dow"  # day-of-week label
    if mode == "Monthly":
        return list(range(1, 32)), "dom"
    if mode == "Annually":
        # Months of the year Jan - Dec
        months = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
        return months, "month"
    return [], ""


def series_for_daily(s: pd.Series, the_date, how):
    mask = s.index.date == pd.Timestamp(the_date).date()
    ss = s.loc[mask]
    if ss.empty:
        return pd.Series(index=range(24), dtype=float)
    grouped = ss.groupby(ss.index.hour)
    if how == "sum":
        out = grouped.sum()
    elif how == "mean":
        out = grouped.mean()
    elif how == "max":
        out = grouped.max()
    elif how == "min":
        out = grouped.min()
    elif how == "median":
        out = grouped.median()
    return out.reindex(range(24), fill_value=np.nan)


def series_for_weekly(s: pd.Series, start_date, end_date, how="sum"):
    start = pd.Timestamp(start_date)
    end = pd.Timestamp(end_date) + pd.Timedelta(days=1) - pd.Timedelta(microseconds=1)
    ss = s.loc[(s.index >= start) & (s.index <= end)]
    if ss.empty:
        return pd.Series(index=["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"], dtype=float)
    # map to Mon..Sun
    dow_names = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
    grouped = ss.groupby(ss.index.dayofweek)
    if how == "sum":
        out = grouped.sum()
    elif how == "mean":
        out = grouped.mean()
    elif how == "max":
        out = grouped.max()
    elif how == "min":
        out = grouped.min()
    elif how == "median":
        out = grouped.median()
    out.index = [dow_names[i] for i in out.index]
    return out.reindex(dow_names, fill_value=np.nan)


def series_for_monthly(s: pd.Series, year: int, month: int, how="sum"):
    """
    Aggregate a given month-year into a day-of-month profile.

    Returns a Series indexed by day-of-month 1..31.
    """
    mask = (s.index.year == year) & (s.index.month == month)
    ss = s.loc[mask]
    days = range(1, 32)
    if ss.empty:
        return pd.Series(index=days, dtype=float)

    grouped = ss.groupby(ss.index.day)
    if how == "sum":
        out = grouped.sum()
    elif how == "mean":
        out = grouped.mean()
    elif how == "max":
        out = grouped.max()
    elif how == "min":
        out = grouped.min()
    elif how == "median":
        out = grouped.median()
    else:
        raise ValueError(f"Unknown aggregation: {how}")

    # ensure we always have 1..31 for consistent x_domain
    return out.reindex(days, fill_value=np.nan)


def series_for_monthly_by_year(s: pd.Series, year: int, how="sum"):
    ss = s.loc[(s.index.year == int(year))]
    months = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
    if ss.empty:
        return pd.Series(index=months, dtype=float)
    grouped = ss.groupby(ss.index.month)
    if how == "sum":
        out = grouped.sum()
    elif how == "mean":
        out = grouped.mean()
    elif how == "max":
        out = grouped.max()
    elif how == "min":
        out = grouped.min()
    elif how == "median":
        out = grouped.median()
    # map 1..12 -> month names
    out.index = [months[m - 1] for m in out.index]
    return out.reindex(months, fill_value=np.nan)


def hourly_series_for_week(s: pd.Series, start_date, end_date) -> pd.Series:
    """
    Return a 1D hourly series for a given [start_date, end_date] week,
    aligned to a 0..167 'hour of week' index.
    """
    start = pd.Timestamp(start_date)
    # include the full last day up to 23:00
    end = pd.Timestamp(end_date) + pd.Timedelta(days=1) - pd.Timedelta(hours=1)

    ss = s.loc[(s.index >= start) & (s.index <= end)]
    if ss.empty:
        return pd.Series(index=pd.RangeIndex(24 * 7), dtype=float)

    # ensure hourly frequency
    ss = ss.resample("h").mean()

    expected_len = 24 * 7
    ss = ss.iloc[:expected_len]  # just in case there is extra data
    # normalize index to 0..len-1 so we can align weeks on top of each other
    ss.index = pd.RangeIndex(len(ss))

    # pad if we have fewer than 168 points
    if len(ss) < expected_len:
        ss = ss.reindex(pd.RangeIndex(expected_len))

    return ss


def hourly_series_for_month(s: pd.Series, year: int, month: int) -> pd.Series:
    ss = s[(s.index.year == year) & (s.index.month == month)]
    if ss.empty:
        return pd.Series(dtype=float)
    return ss.resample("h").mean()


def hourly_series_for_year(s: pd.Series, year: int) -> pd.Series:
    """
    Return an hourly series for a given year, indexed by the actual timestamps.
    """
    ss = s.loc[s.index.year == int(year)]
    if ss.empty:
        return pd.Series(dtype=float)

    ss = ss.resample("h").mean()
    return ss


def hourly_series_for_month_aligned(s: pd.Series, year: int, month: int) -> pd.Series:
    """
    Return a 1D hourly series for a given month-year,
    aligned to a 0..(31*24-1) 'hour of month' index.
    """
    start = pd.Timestamp(year=year, month=month, day=1)

    # first day of the next month
    if month == 12:
        next_month = pd.Timestamp(year=year + 1, month=1, day=1)
    else:
        next_month = pd.Timestamp(year=year, month=month + 1, day=1)

    # include full last day up to 23:00
    end = next_month - pd.Timedelta(hours=1)

    ss = s.loc[(s.index >= start) & (s.index <= end)]
    if ss.empty:
        return pd.Series(index=pd.RangeIndex(31 * 24), dtype=float)

    ss = ss.resample("h").mean().sort_index()

    expected_len = 31 * 24
    ss = ss.iloc[:expected_len]          # just in case
    ss.index = pd.RangeIndex(len(ss))    # 0..len-1

    if len(ss) < expected_len:
        ss = ss.reindex(pd.RangeIndex(expected_len))

    return ss


def hourly_series_for_year_aligned(s: pd.Series, year: int) -> pd.Series:
    """
    Return a 1D hourly series for a given year,
    aligned to a 0..(365*24-1) 'hour of year' index.

    For leap years, the extra day is truncated.
    """
    start = pd.Timestamp(year=year, month=1, day=1)
    end = pd.Timestamp(year=year + 1, month=1, day=1) - pd.Timedelta(hours=1)

    ss = s.loc[(s.index >= start) & (s.index <= end)]
    if ss.empty:
        return pd.Series(index=pd.RangeIndex(365 * 24), dtype=float)

    ss = ss.resample("h").mean().sort_index()

    expected_len = 365 * 24
    ss = ss.iloc[:expected_len]        # truncate if leap year or extra data
    ss.index = pd.RangeIndex(len(ss))  # 0..len-1

    if len(ss) < expected_len:
        ss = ss.reindex(pd.RangeIndex(expected_len))

    return ss