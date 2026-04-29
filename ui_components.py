import streamlit as st
import pandas as pd
import plotly.express as px
import numpy as np
from scipy.stats import gaussian_kde
import plotly.graph_objects as go


# ✅ Common Plotly configuration (new)
PLOTLY_CONFIG = {
    "displaylogo": False,
    "scrollZoom": True,
    "modeBarButtonsToRemove": ["select2d", "lasso2d"]
}



def load_css():
    st.markdown("""
    <style>
    .scrollable-container {
        display: flex;
        overflow-x: auto;
        gap: 15px;
        padding: 10px 0;
    }
    .card {
        background: linear-gradient(145deg, #2a2d3a, #1f2129);
        border-radius: 16px;
        padding: 15px;
        min-width: 200px;
        max-width: 200px;
        cursor: pointer;
        transition: transform 0.2s ease, border 0.2s ease;
        display: inline-block;
        box-shadow: 0 8px 32px 0 rgba(31, 38, 135, 0.37);
    }
    .card:hover { transform: translateY(-5px); }
    .card.selected { border: 2px solid #667eea; }
    .card-title { color: #fff; font-weight: 600; margin-bottom: 10px; font-size: 15px; }
    .dashboard-header { background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); padding: 25px; border-radius: 16px; margin-bottom: 30px; }
    </style>
    """, unsafe_allow_html=True)

def create_pie_chart(errors, warnings, info, debug, verbose):

    """Creates a donut-style pie chart for log level distribution."""

    fig = go.Figure(data = [go.Pie(
        labels = ["Errors", "Warnings", "Info", "Debug", "Verbose"],
        values = [errors, warnings, info, debug, verbose],
        hole = .8,
        marker_colors=["#ff4757", "#ffa502", "#5f27cd", "#1dd1a1", "#feca57"],
        textfont=dict(color="black") 
    )])
    fig.update_layout(
        showlegend=True,
        height=300,
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        margin=dict(t=0, b=0, l=0, r=0)
    )
    return fig

def create_component_hierarchy_bar(df):
    """
    Horizontal bar graph:
    X-axis  → Number of logs
    Y-axis  → Component.Subcomponent hierarchy
    """
    if df.empty or "component" not in df.columns:
        return None

    # Group logs by component (including subcomponents)
    comp_counts = df["component"].value_counts().reset_index()
    comp_counts.columns = ["Component", "Log Count"]

    fig = px.bar(
        comp_counts,
        x="Log Count",
        y="Component",
        orientation="h",
        title="Logs per Component (with Subcomponents)",
        color="Log Count",
        color_continuous_scale="Viridis"
    )

    fig.update_layout(
        yaxis=dict(autorange="reversed"),  # Highest count on top
        plot_bgcolor="rgba(0,0,0,0)",
        paper_bgcolor="rgba(0,0,0,0)",
        margin=dict(l=80, r=30, t=50, b=40),
        height=500
    )

    return fig


def create_log_density_heatmap(logs_df):
    
    """Creates a heatmap showing log density by hour and day."""

    if logs_df.empty or 'timestamp_dt' not in logs_df.columns:
        return None

    df = logs_df.copy()
    df['hour'] = df['timestamp_dt'].dt.hour
    df['day'] = df['timestamp_dt'].dt.date

    fig = px.density_heatmap(
        df,
        x='hour',
        y='day',
        z=None,
        color_continuous_scale='Viridis',
        title="Log Density by Hour and Day"
    )
    fig.update_layout(
        paper_bgcolor='rgba(0,0,0,0)',
        plot_bgcolor='rgba(31,33,41,0.8)',
        font=dict(color='white'),
        height=350,
        margin=dict(t=50, b=0, l=0, r=0)
    )
    return fig

def create_component_trend_chart(logs_df):

    """
    Creates a line chart showing log counts over time for each component.
    X-axis: Time (5-minute intervals)
    Y-axis: Log count
    """
    
    if logs_df.empty or 'timestamp_dt' not in logs_df.columns or 'component' not in logs_df.columns:
        return None
    df = logs_df.copy()
    grouped = df.groupby([pd.Grouper(key='timestamp_dt', freq='5min'), 'component']).size().reset_index(name='count')
    fig = px.line(
        grouped,
        x='timestamp_dt',
        y='count',
        color='component',
        title="Component Log Trend Over Time"
    )
    fig.update_layout(
        paper_bgcolor='rgba(0,0,0,0)',
        plot_bgcolor='rgba(31,33,41,0.8)',
        font=dict(color='white'),
        height=350
    )
    return fig

def create_component_log_count_bar(df):

    """
    Creates a horizontal bar chart showing number of logs per component.
    X-axis: Log count
    Y-axis: Component names
    """
    
    if "component" not in df.columns:
        return None

    component_counts = df["component"].value_counts().reset_index()
    component_counts.columns = ["Component", "Log Count"]

    fig = px.bar(
        component_counts,
        x="Log Count",
        y="Component",
        orientation="h",
        title="Log Count per Component",
        color="Log Count",
        color_continuous_scale="Viridis"
    )
    fig.update_layout(
        yaxis=dict(autorange="reversed"),  # Highest count on top
        plot_bgcolor="rgba(0,0,0,0)",
        paper_bgcolor="rgba(0,0,0,0)",
        margin=dict(l=80, r=30, t=50, b=40),
        height=450
    )
    return fig

def create_cumulative_log_chart(logs_df):
    
    """
    Creates a line chart showing cumulative log count over time.
    X-axis: Time
    Y-axis: Cumulative log count
    """
    
    if logs_df.empty or 'timestamp_dt' not in logs_df.columns:
        return None
    df = logs_df.sort_values('timestamp_dt')
    df['Cumulative Count'] = range(1, len(df) + 1)
    fig = px.line(df, x='timestamp_dt', y='Cumulative Count', title="Cumulative Log Count Over Time")
    fig.update_layout(
        paper_bgcolor='rgba(0,0,0,0)',
        plot_bgcolor='rgba(31,33,41,0.8)',
        font=dict(color='white'),
        height=350
    )
    return fig

def create_donut_chart(errors, warnings, info, debug, verbose):
    
    """Creates a donut chart for log level distribution."""

    fig = go.Figure(data=[go.Pie(
        labels=["Errors", "Warnings", "Info", "Debug", "Verbose"],
        values=[errors, warnings, info, debug, verbose],
        hole=0.7,
        marker_colors=["#ff4757", "#ffa502", "#5f27cd", "#1dd1a1", "#feca57"]
    )])
    fig.update_layout(
        title="Log Level Distribution (Donut)",
        paper_bgcolor='rgba(0,0,0,0)',
        plot_bgcolor='rgba(0,0,0,0)',
        font=dict(color='white'),
        height=300
    )
    return fig


def create_error_distribution_chart(logs_df):
    
    """
    Bar chart showing distribution of error logs by component.
    X-axis: Components
    Y-axis: Number of error logs
    """
    
    if logs_df.empty or 'component' not in logs_df.columns or 'level' not in logs_df.columns:
        return None
    df = logs_df[logs_df['level'] == 'E']
    grouped = df.groupby('component').size().reset_index(name='Error Count').sort_values('Error Count', ascending=False)
    fig = px.bar(
        grouped,
        x='component',
        y='Error Count',
        color='Error Count',
        title="Error Distribution by Component"
    )
    fig.update_layout(
        paper_bgcolor='rgba(0,0,0,0)',
        plot_bgcolor='rgba(31,33,41,0.8)',
        font=dict(color='white'),
        height=350
    )
    return fig


def create_log_level_kde_flow(logs_df):

    """
    Smoothed KDE-style curve for each log level over log sequence.
    Area under the curve is translucent to see overlaps.
    """
   
    if logs_df.empty:
        return None

    df = logs_df.copy()
    df = df.sort_values('timestamp_dt').reset_index(drop=True)

    # Use log sequence to avoid gaps
    df['x_seq'] = df.index

    # RGBA Colors with alpha for translucent fill
    color_map = {
        'E': 'rgba(255, 71, 87, 0.3)',
        'W': 'rgba(255, 165, 2, 0.3)',
        'I': 'rgba(95, 39, 205, 0.3)',
        'D': 'rgba(72, 219, 251, 0.3)',
        'V': 'rgba(10, 189, 227, 0.3)'
    }
    line_color_map = {
        'E': 'rgba(255, 71, 87, 1)',
        'W': 'rgba(255, 165, 2, 1)',
        'I': 'rgba(95, 39, 205, 1)',
        'D': 'rgba(72, 219, 251, 1)',
        'V': 'rgba(10, 189, 227, 1)'
    }

    fig = go.Figure()

    for level in ['E', 'W', 'I', 'D', 'V']:
        xs = df[df['level'] == level]['x_seq'].values
        if len(xs) < 2:
            continue  # skip if too few points for KDE

        # KDE smoothing
        kde = gaussian_kde(xs)
        x_eval = np.linspace(xs.min(), xs.max(), 500)
        y_eval = kde(x_eval)

        # Normalize y for visual consistency
        y_eval = y_eval / y_eval.max()

        fig.add_trace(
            go.Scatter(
                x=x_eval,
                y=y_eval,
                mode='lines',
                line=dict(color=line_color_map[level], width=2),
                fill='tozeroy',
                fillcolor=color_map[level],  # translucent fill
                name=level,
                hoverinfo='name+x+y'
            )
        )

    fig.update_layout(
        title="Log Level Flow (KDE Curves)",
        xaxis=dict(title='Log Sequence', showgrid=True, gridcolor='rgba(255,255,255,0.1)'),
        yaxis=dict(title='Density', showgrid=True, gridcolor='rgba(255,255,255,0.1)'),
        paper_bgcolor='rgba(0,0,0,0)',
        plot_bgcolor='rgba(31,33,41,0.8)',
        font=dict(color='white'),
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
        margin=dict(t=50, b=20, l=20, r=20),
        height=300,
        hovermode='x unified'
    )

    return fig
    
def create_timeline_bar_chart(logs_df):
    
    """
    Bar chart showing log counts per minute, colored by log level.
    X-axis is categorical to avoid gaps for missing minutes.
    """
    
    if logs_df.empty or 'timestamp' not in logs_df.columns:
        return None

    df = logs_df.copy()
    current_year = pd.Timestamp.now().year
    df['timestamp'] = df['timestamp'].astype(str)

    df['timestamp_dt'] = pd.to_datetime(
        f"{current_year}-" + df['timestamp'].str.replace(" ", "-", regex=False),
        format="%Y-%m-%d-%H:%M:%S.%f",
        errors='coerce'
    )
    df = df.dropna(subset=['timestamp_dt'])
    if df.empty:
        return None

    # Round timestamps to nearest minute (or second, depending on your data)
    df['time_bin'] = df['timestamp_dt'].dt.floor('min')

    # Group only the timestamps that actually exist
    grouped = df.groupby(['time_bin', 'level']).size().reset_index(name='count')

    fig = px.bar(
        grouped,
        x='time_bin',
        y='count',
        color='level',
        color_discrete_map={'E': '#ff4757', 'W': '#ffa502', 'I': '#5f27cd', 'D': '#48dbfb', 'V': '#0abde3'},
        labels={'count': 'Log Count', 'time_bin': 'Time'},
        height=400,
        title="Log Events Overview"
    )

    fig.update_layout(
        paper_bgcolor='rgba(0,0,0,0)',
        plot_bgcolor='rgba(31,33,41,0.8)',
        font=dict(color='white'),
        xaxis=dict(
            gridcolor='rgba(255,255,255,0.1)',
            type='category'  # key change: treat x-axis as categorical to skip gaps
        ),
        yaxis=dict(gridcolor='rgba(255,255,255,0.1)'),
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
        margin=dict(t=50, b=0, l=0, r=0),
        hovermode='x unified'
    )
    return fig


def create_error_level_line_chart(logs_df):
    
    """
    Line chart showing log counts per minute for each log level.
    X-axis: Time
    Y-axis: Log count
    """
    
    if logs_df.empty or 'timestamp_dt' not in logs_df.columns:
        return None
    df = logs_df.copy()
    grouped = df.groupby([pd.Grouper(key='timestamp_dt', freq='1min'), 'level']).size().reset_index(name='count')
    fig = px.line(
        grouped,
        x='timestamp_dt',
        y='count',
        color='level',
        color_discrete_map={'E': '#ff4757', 'W': '#ffa502', 'I': '#5f27cd', 'D': '#48dbfb', 'V': '#0abde3'},
        labels={'count': 'Log Count', 'timestamp_dt': 'Time'},
        title="Log Events Trend"
    )
    fig.update_layout(
        paper_bgcolor='rgba(0,0,0,0)',
        plot_bgcolor='rgba(31,33,41,0.8)',
        font=dict(color='white'),
        xaxis=dict(gridcolor='rgba(255,255,255,0.1)'),
        yaxis=dict(gridcolor='rgba(255,255,255,0.1)'),
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
        margin=dict(t=50, b=0, l=0, r=0)
    )
    return fig

def create_error_level_area_chart(logs_df):

    """
    Area chart showing log counts per minute for each log level.
    X-axis: Time
    Y-axis: Log count
    """
    
    if logs_df.empty or 'timestamp_dt' not in logs_df.columns:
        return None
    df = logs_df.copy()
    grouped = df.groupby([pd.Grouper(key='timestamp_dt', freq='1min'), 'level']).size().reset_index(name='count')
    fig = px.area(
        grouped,
        x='timestamp_dt',
        y='count',
        color='level',
        color_discrete_map={'E': '#ff4757', 'W': '#ffa502', 'I': '#5f27cd', 'D': '#48dbfb', 'V': '#0abde3'},
        labels={'count': 'Log Count', 'timestamp_dt': 'Time'},
        title="Log Events Area Chart"
    )
    fig.update_layout(
        paper_bgcolor='rgba(0,0,0,0)',
        plot_bgcolor='rgba(31,33,41,0.8)',
        font=dict(color='white'),
        xaxis=dict(gridcolor='rgba(255,255,255,0.1)'),
        yaxis=dict(gridcolor='rgba(255,255,255,0.1)'),
        height=300,
        margin=dict(t=50, b=0, l=0, r=0)
    )
    return fig

def create_log_level_flow_chart(logs_df):
    """
    Stacked area chart showing flow of log levels over time.
    Each curve represents a log level; area is shaded with translucent color.
    """
    if logs_df.empty or 'timestamp_dt' not in logs_df.columns:
        return None

    df = logs_df.copy()

    # Round timestamps to nearest minute to aggregate
    df['time_bin'] = df['timestamp_dt'].dt.floor('min')

    # Count logs per level per time_bin
    grouped = df.groupby(['time_bin', 'level']).size().reset_index(name='count')

    # Ensure all levels are present per timestamp for stacking
    levels = ['E', 'W', 'I', 'D', 'V']
    full_index = pd.MultiIndex.from_product([grouped['time_bin'].unique(), levels], names=['time_bin', 'level'])
    grouped = grouped.set_index(['time_bin', 'level']).reindex(full_index, fill_value=0).reset_index()

    # Colors
    color_map = {'E': '#ff4757', 'W': '#ffa502', 'I': '#5f27cd', 'D': '#48dbfb', 'V': '#0abde3'}

    # Plot stacked area chart
    fig = px.area(
        grouped,
        x='time_bin',
        y='count',
        color='level',
        color_discrete_map=color_map,
        labels={'count': 'Log Count', 'time_bin': 'Time'},
        title="Log Level Flow Over Time"
    )

    # Make areas slightly translucent
    for trace in fig.data:
        trace.update(opacity=0.5, line=dict(width=2))

    fig.update_layout(
        paper_bgcolor='rgba(0,0,0,0)',
        plot_bgcolor='rgba(31,33,41,0.8)',
        font=dict(color='white'),
        xaxis=dict(gridcolor='rgba(255,255,255,0.1)'),
        yaxis=dict(gridcolor='rgba(255,255,255,0.1)'),
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
        margin=dict(t=50, b=0, l=0, r=0),
        hovermode='x unified',
        height=300
    )

    return fig
def create_log_events_timeline(logs_df):
    """
    Timeline where each log entry is a single thin bar colored by its level.
    X-axis is based on log sequence to avoid huge gaps between logs.
    """
    if logs_df.empty:
        return None

    df = logs_df.copy()
    df = df.sort_values('timestamp_dt').reset_index(drop=True)

    # Color map
    color_map = {'E': '#ff4757', 'W': '#ffa502', 'I': '#5f27cd', 'D': '#48dbfb', 'V': '#0abde3'}
    df['color'] = df['level'].map(color_map)
    df['y'] = 1

    # Use log sequence as x-axis to avoid empty gaps
    df['x_seq'] = df.index


    fig = go.Figure()

    fig.add_trace(
        go.Bar(
            x=df['x_seq'],
            y=df['y'],
            marker_color=df['color'],
            width=1,  # one pixel per log
            hovertext=df.apply(
                lambda r: f"{r['timestamp_dt']}<br>{r['component']}<br>{r['level']}: {r['message']}", axis=1
            ),
            hoverinfo='text'
        )
    )

    fig.update_layout(
        title="Log Events Flow Timeline",
        showlegend=False,
        xaxis=dict(
            title='Log Sequence',
            showgrid=True,
            gridcolor='rgba(255,255,255,0.1)',
            tickvals=[]  # hide ticks since it's sequence
        ),
        yaxis=dict(showticklabels=False),
        paper_bgcolor='rgba(0,0,0,0)',
        plot_bgcolor='rgba(31,33,41,0.8)',
        margin=dict(t=50, b=20, l=20, r=20),
        hovermode='x unified',
        height=250
    )

    return fig
