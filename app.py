import streamlit as st
import pandas as pd
from io import StringIO
from collections import defaultdict
from datetime import timedelta
from parse_logs import parse_log_data
from chatbot import ai_assistant_panel
from ui_components import load_css, create_timeline_bar_chart, create_pie_chart, create_error_level_area_chart, create_log_events_timeline, create_log_level_kde_flow, create_log_density_heatmap, create_error_distribution_chart, create_component_trend_chart,create_cumulative_log_chart, create_component_hierarchy_bar, create_component_log_count_bar
import hashlib
import warnings
warnings.filterwarnings("ignore", category=DeprecationWarning) 


import tornado.web
tornado.web.RequestHandler.max_body_size = 2 * 1024 * 1024 * 1024
tornado.web.RequestHandler.max_buffer_size = 2 * 1024 * 1024 * 1024

@st.cache_data(show_spinner=False)
def load_log_data_from_upload(uploaded_file):
    stringio = StringIO(uploaded_file.getvalue().decode("utf-8", errors="ignore"))
    parsed = parse_log_data(stringio)
    if not parsed:
        return {}
    return dict(parsed)


def run_streamlit_app():
    st.set_page_config(layout="wide", page_title="ADB Log Analyzer", page_icon="📱")

    # Initialize session state
    for key in ["ai_response", "ai_question", "selected_component", "filters_applied",
                "selected_components", "levels_filter", "keyword_filter", "enable_timeline", "combined_df", "active_file_id"]:
        if key not in st.session_state:
            st.session_state[key] = None if key in ["ai_response", "combined_df", "active_file_id"] else False if key == "filters_applied" else ""

    load_css()    # ...existing code...
 
    st.set_page_config(layout="wide", page_title="ADB Log Analyzer", page_icon="📱")

    # Initialize session state (use setdefault so widgets don't receive duplicate defaults)
    defaults = {
        "ai_response": None,
        "ai_question": "",
        "selected_component": "",
        "filters_applied": False,
        "selected_components": [],
        "levels_filter": ["E", "W", "I", "D", "V"],
        "keyword_filter": "",
        "enable_timeline": False,
        "combined_df": None,
        "active_file_id": None,
    }
    for k, v in defaults.items():
        st.session_state.setdefault(k, v)
# ...existing code...

    # ...existing

    st.markdown("""
    <div class="dashboard-header">
        <h1 style='color:white; margin:0;'>📱 ADB Log Analyzer Dashboard</h1>
        <p style='color: rgba(255,255,255,0.8); margin-top:5px;'>Upload and analyze your Android Debug Bridge logs with AI insights</p>
    </div>
    """, unsafe_allow_html=True)

    uploaded_file = st.file_uploader("Choose a log file (.txt or .log)", type=["txt", "log"])
    if not uploaded_file:
        st.info("👆 Please upload a log file to begin analysis")
        return

    # If the user selected a different file (by content), reset all filters to defaults
    try:
        file_bytes = uploaded_file.getvalue()
        new_file_id = hashlib.md5(file_bytes).hexdigest()
    except Exception:
        # fallback to name-based id
        new_file_id = getattr(uploaded_file, "name", "")

    if st.session_state.get("active_file_id") != new_file_id:
        st.session_state.active_file_id = new_file_id
        # reset filters for new file
        st.session_state.filters_applied = False
        st.session_state.selected_components = []
        st.session_state.levels_filter = ["E", "W", "I", "D", "V"]
        st.session_state.keyword_filter = ""
        st.session_state.enable_timeline = False
        st.session_state.combined_df = None

    with st.spinner("Parsing log file..."):
        data = load_log_data_from_upload(uploaded_file)
        if not data:
            st.error("❌ No logs could be parsed from the log file.")
            return
        all_component_tags = list(data.keys())

    component_options = []
    top_level_components = defaultdict(list)

    for comp in all_component_tags:
        if '.' in comp:
            top = comp.split('.')[0]
            top_level_components[top].append(comp)
        else:
            component_options.append(comp)

    for top_comp, subs in top_level_components.items():
        component_options.append(f"{top_comp} (all_subclasses)")
        component_options.extend(subs)

    st.success(f"✅ Parsed! Found {len(data)} components.")

    # ----------------- Filters -----------------
    st.subheader("⚙️ Filters")

    with st.form("filters_form"):
        # use explicit session_state-backed keys so widget values reflect session state on rerun
        st.multiselect(
            "Choose Components",
            component_options,
            default=st.session_state.selected_components or [],
            placeholder="Select one or more components",
            key="selected_components"
        )

        st.multiselect(
            "Select Log Levels",
            ["E", "W", "I", "D", "V"],
            default=st.session_state.levels_filter or ["E", "W", "I", "D", "V"],
            key="levels_filter"
        )

        st.text_input("Keyword Filter", value=st.session_state.keyword_filter or "", key="keyword_filter")

        st.checkbox(
            "Enable Timeline Filter (optional; slower for huge files)",
            value=st.session_state.enable_timeline or False,
            key="enable_timeline"
        )

        if st.form_submit_button("Apply Filters"):
            st.session_state.filters_applied = True

    # place Clear Filters outside the form so it triggers an immediate rerun and updates widgets
    def clear_filters():
        st.session_state.filters_applied = False
        st.session_state.selected_components = []
        st.session_state.levels_filter = ["E", "W", "I", "D", "V"]
        st.session_state.keyword_filter = ""
        st.session_state.enable_timeline = False
        st.session_state.combined_df = None

    st.button("Clear Filters", on_click=clear_filters)

    if not st.session_state.filters_applied:
        st.stop()

    # ----------------- Apply filters -----------------
    filtered_logs = []
    total_counts = dict(E=0, W=0, I=0, D=0, V=0)

    for comp in st.session_state.selected_components if st.session_state.selected_components else component_options:
        if comp.endswith("(all_subclasses)"):
            top_comp = comp.split(" ")[0]
            relevant_components = [top_comp] + top_level_components[top_comp]
        else:
            relevant_components = [comp]
        for rc in relevant_components:
            logs = data.get(rc, {}).get("logs", [])
            if not logs:
                continue
            df = pd.DataFrame(logs)
            df['component'] = rc  # <--- add this
            if st.session_state.levels_filter:
                df = df[df["level"].isin(st.session_state.levels_filter)]
            if st.session_state.keyword_filter:
                df = df[df["message"].str.contains(st.session_state.keyword_filter, case=False, na=False)]
            filtered_logs.append(df)
            for lvl in total_counts:
                total_counts[lvl] += (df["level"] == lvl).sum()

    if filtered_logs:
        combined_df = pd.concat(filtered_logs, ignore_index=True)
        st.session_state.combined_df = combined_df
    else:
        st.warning("No logs found for the selected filters.")
        return

    if st.session_state.enable_timeline:
        st.info("Timeline filter enabled — building timestamps...")

        combined_df = pd.concat(filtered_logs, ignore_index=True)
        if combined_df.empty:
            st.warning("No logs to display after filtering.")
            st.stop()

        combined_df['timestamp_dt'] = pd.to_datetime(
            combined_df['timestamp'].astype(str),
            format="%m-%d %H:%M:%S.%f",
            errors='coerce'
        )
        combined_df = combined_df.dropna(subset=['timestamp_dt'])
        # Logs don't include year; pandas/to_datetime defaults to year 1900.
        # Replace year with the current year so timeline uses recent dates.
        current_year = pd.Timestamp.now().year
        combined_df['timestamp_dt'] = combined_df['timestamp_dt'].apply(lambda d: d.replace(year=current_year))
        combined_df = combined_df.sort_values('timestamp_dt').reset_index(drop=True)

        # Use first and last timestamps from the filtered & sorted logs for the slider range
        min_ts = combined_df['timestamp_dt'].iloc[0].to_pydatetime()
        max_ts = combined_df['timestamp_dt'].iloc[-1].to_pydatetime()
        if min_ts == max_ts:
            max_ts = min_ts + timedelta(seconds=1)

        time_range_ui = st.slider(
            "Select Timeline Range",
            min_value=min_ts,
            max_value=max_ts,
            value=(min_ts, max_ts)
        )

        if st.session_state.selected_components:
            selected_comps = []
            for comp in st.session_state.selected_components:
                if comp.endswith("(all_subclasses)"):
                    top_comp = comp.split(" ")[0]
                    selected_comps.extend([top_comp] + top_level_components[top_comp])
                else:
                    selected_comps.append(comp)
        else:
            selected_comps = combined_df['component'].unique()

        sliced_logs = []
        for comp in selected_comps:
            comp_df = combined_df[combined_df['component'] == comp]
            mask = (comp_df['timestamp_dt'] >= time_range_ui[0]) & (comp_df['timestamp_dt'] <= time_range_ui[1])
            if mask.any():
                start_idx = mask.idxmax()   # first True
                end_idx = mask[::-1].idxmax()  # last True
                sliced_logs.append(comp_df.loc[start_idx:end_idx])

        if sliced_logs:
            combined_df = pd.concat(sliced_logs, ignore_index=True)
        else:
            combined_df = pd.DataFrame(columns=combined_df.columns)  # empty

        st.session_state.combined_df = combined_df




    overview_tab, ai_tab, raw_tab = st.tabs(
        ["Overview", "AI Assistant", "Raw Logs"]
    )

    with overview_tab:
        st.subheader("📊 Overview Metrics")
        c1, c2, c3, c4, c5 = st.columns(5)
        c1.metric("❌ Errors", total_counts["E"])
        c2.metric("⚠️ Warnings", total_counts["W"])
        c3.metric("ℹ️ Info", total_counts["I"])
        c4.metric("🐞 Debug", total_counts["D"])
        c5.metric("🔹 Verbose", total_counts["V"])

        st.subheader("Log Level Distribution")
        st.plotly_chart(create_pie_chart(
            total_counts["E"], total_counts["W"], total_counts["I"], total_counts["D"], total_counts["V"]
        ), width="stretch")

    # st.subheader("🏗️ Logs per Component")
    # component_bar = create_component_log_count_bar(st.session_state.combined_df)
    # if component_bar:
    #     st.plotly_chart(component_bar, use_container_width=True)

    # NEW HIERARCHY BAR
        hier_bar = create_component_hierarchy_bar(st.session_state.combined_df)
        if hier_bar:
            st.plotly_chart(hier_bar, use_container_width=True)

    # with timeline_tab:
    #     st.subheader("📈 Timeline View")

    #     if not st.session_state.enable_timeline:
    #         st.info("Timeline filter disabled — enable it above to view time-based data.")
    #         st.stop()

    #     graphs = [
    #         ("📊 Timeline Bar Chart", create_timeline_bar_chart),
    #         ("📈 Log Events Line Chart", create_log_events_timeline),
    #         ("📉 Error Level Area Chart", create_error_level_area_chart),
    #         ("🥧 Log Level KDE/Pie Chart", create_log_level_kde_flow),
    #         ("🔥 Log Density Heatmap", create_log_density_heatmap),
    #         ("⚠️ Error Distribution Chart", create_error_distribution_chart),
    #         ("🧩 Component Trend Chart", create_component_trend_chart),
    #         ("📈 Cumulative Log Count", create_cumulative_log_chart),
    #     ]

    #     st.markdown("#### Select charts to visualize")
    #     selected_graphs = st.multiselect(
    #         "Choose which charts to display:",
    #         [title for title, _ in graphs],
    #         default=[title for title, _ in graphs],  # show all by default
    #         key="selected_graphs_timeline"
    #     )

    #     # Render charts dynamically, 2 per row
    #     visible_graphs = [(t, f) for (t, f) in graphs if t in selected_graphs]
    #     for i in range(0, len(visible_graphs), 2):
    #         cols = st.columns(2)
    #         for j, col in enumerate(cols):
    #             if i + j < len(visible_graphs):
    #                 graph_title, graph_func = visible_graphs[i + j]
    #                 with col:
    #                     st.markdown(f"##### {graph_title}")
    #                     try:
    #                         fig = graph_func(st.session_state.combined_df)
    #                         if fig is not None:
    #                             st.plotly_chart(fig, width="stretch")
    #                         else:
    #                             st.info(f"{graph_title} — no applicable data.")
    #                     except Exception as e:
    #                         st.warning(f"⚠️ Failed to render {graph_title}: {e}")


    with ai_tab:
        ai_assistant_panel()

    with raw_tab:
        st.subheader("📄 Raw Logs")
        # Provide a downloadable text file that reconstructs original log lines
        if not combined_df.empty:
            def _format_log_line(r):
                ts = str(r.get('timestamp', ''))
                pid = str(r.get('pid', ''))
                tid = str(r.get('tid', ''))
                level = str(r.get('level', ''))
                comp = str(r.get('component', ''))
                msg = str(r.get('message', ''))
                # align pid/tid columns similar to original adb output
                return f"{ts}  {pid.rjust(5)}  {tid.rjust(5)} {level} {comp}: {msg}"

            txt_lines = combined_df.fillna('').apply(_format_log_line, axis=1).tolist()
            txt_data = "\n".join(txt_lines)
            st.download_button("Download Raw Logs (txt)", txt_data, file_name="filtered_logs.txt", mime="text/plain")

        st.dataframe(combined_df, width="stretch")



if __name__ == "__main__":
    run_streamlit_app()
