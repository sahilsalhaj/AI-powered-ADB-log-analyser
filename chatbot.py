import streamlit as st
import os
import re
from dotenv import load_dotenv
from mistral_client import get_detailed_ai_analysis, get_summary_ai_analysis, get_chunk_summary
from config import SAFE_TOKEN_LIMIT, TOKEN_BUFFER, CHUNK_TOKEN_LIMIT
import pandas as pd
from utils import log_query_submission, log_processing_complete
import functools
from math import ceil
import io

import tiktoken
tiktoken_encoder = tiktoken.get_encoding("cl100k_base")

load_dotenv()
MISTRAL_API_KEY = os.getenv("MISTRAL_API_KEY")

@st.cache_data(show_spinner=False)
def estimate_tokens(text: str) -> int:
    """
    Fast token estimation with caching. For very large texts, use a
    cheap heuristic (chars / 4) to avoid expensive encoding.
    """
    # cheap heuristic threshold (characters)
    FAST_THRESHOLD_CHARS = 150_000

    if text is None:
        return 0

    # If very large, use lightweight heuristic (fast)
    if len(text) > FAST_THRESHOLD_CHARS:
        return ceil(len(text) / 4)  # empirical heuristic for cl100k_base

    # Otherwise do exact encode (cached by st.cache_data above)
    return len(tiktoken_encoder.encode(text))

def run_advanced_snippet_analysis(df: pd.DataFrame, user_query: str, chat_history):
    """
    Performs a more surgical analysis by creating focused snippets around key events (errors, warnings, query keywords)
    and backtracking within the relevant threads for root cause analysis.
    """
    st.info("Large log file detected. Starting advanced snippet analysis...")

    df = df.reset_index(drop=True) # Ensure unique, 0-based index
    df['pid_tid'] = df['pid'].astype(str) + ':' + df['tid'].astype(str)

    # 1. Identify Primary Points of Interest (errors, warnings, keywords)
    with st.spinner("Step 1/4: Identifying primary points of interest (Errors, Warnings, Keywords)..."):
        error_warning_indices = df[df['level'].isin(['E', 'W'])].index.tolist()

        keyword_indices = []
        if user_query:
            keywords = [kw for kw in re.split(r"\s+", user_query) if len(kw) > 2]
            if keywords:
                mask = df['message'].str.contains('|'.join(map(re.escape, keywords)), case=False, na=False)
                keyword_indices = df[mask].index.tolist()

        key_event_indices = sorted(set(error_warning_indices + keyword_indices))
        if not key_event_indices:
            st.warning("No specific errors, warnings, or keywords found to analyze. Returning a short summary.")
            return get_detailed_ai_analysis(MISTRAL_API_KEY, df.head(1000).to_string(), user_query, chat_history)

    st.info(f"Found {len(key_event_indices)} primary points of interest.")

    # 2. Cluster nearby events to avoid huge overlap
    with st.spinner("Step 2/4: Clustering nearby events..."):
        CLUSTER_WINDOW = 20  # lines
        clusters = []
        current = [key_event_indices[0]]
        for idx in key_event_indices[1:]:
            if idx - current[-1] <= CLUSTER_WINDOW:
                current.append(idx)
            else:
                clusters.append(current)
                current = [idx]
        clusters.append(current)

    st.info(f"Grouped into {len(clusters)} event clusters.")

    # Cap clusters to avoid explosion; prioritize clusters with more events
    MAX_CLUSTERS = 10
    if len(clusters) > MAX_CLUSTERS:
        clusters = sorted(clusters, key=lambda c: len(c), reverse=True)[:MAX_CLUSTERS]
        st.info(f"Too many clusters, keeping top {MAX_CLUSTERS} by event count.")

    # 3. Create one snippet per cluster
    with st.spinner(f"Step 3/4: Creating {len(clusters)} focused snippets..."):
        snippets = []
        progress = st.progress(0)
        

        def format_log_rows(df_slice: pd.DataFrame) -> str:
            expected_cols = {'timestamp', 'level', 'pid', 'tid', 'component', 'message'}
            if expected_cols.issubset(df_slice.columns):
                buf = io.StringIO()
                write = buf.write
                for _, r in df_slice.iterrows():
                    write(
                        f"{r['timestamp']} {r['pid']:>5} {r['tid']:>5} "
                        f"{r['level']} {r['component']}: {r['message']}\n"
                    )
                return buf.getvalue()
            else:
                return df_slice.to_string(header=False, index=False)


        for i, cluster in enumerate(clusters):
            cluster_start = cluster[0]
            cluster_end = cluster[-1]

            # Primary thread backtrack (for the first event in cluster)
            primary_thread = df.loc[cluster_start, 'pid_tid']
            thread_hist = df.loc[:cluster_start-1]
            thread_hist = thread_hist[thread_hist['pid_tid'] == primary_thread]
            backtrack = thread_hist.tail(5)

            # Local context spanning the whole cluster
            local_start = max(0, cluster_start - 10)
            local_end = min(len(df), cluster_end + 11)
            context_df = df.iloc[local_start:local_end]

            # Cap context rows per cluster to keep size reasonable
            MAX_CONTEXT_ROWS = 60
            if len(context_df) > MAX_CONTEXT_ROWS:
                # keep head and tail of the cluster's context (formatted compactly)
                head = context_df.head(MAX_CONTEXT_ROWS // 2)
                tail = context_df.tail(MAX_CONTEXT_ROWS // 2)
                context_str = format_log_rows(head) + "\n...\n" + format_log_rows(tail)
            else:
                context_str = format_log_rows(context_df)

            parts = [f"--- Event Cluster lines {cluster_start}-{cluster_end} (Primary: {primary_thread}) ---"]
            if not backtrack.empty:
                parts.append("Causal Backtrack (last logs from primary thread):")
                parts.append(format_log_rows(backtrack))
            parts.append(f"Cluster context (lines {local_start}-{local_end}):")
            parts.append(context_str)

            snippets.append("\n".join(parts))
            # progress expects 0..100 in some Streamlit versions — use int percent
            progress.progress(int((i + 1) / max(1, len(clusters)) * 100))
        progress.empty()

    # 4. Consolidate and try to fit into token limit with progressive reduction
    with st.spinner("Step 4/4: Consolidating snippets and performing final analysis..."):
        # ----------------------------------------------
        # FAST TOKEN ESTIMATION BEFORE FULL JOIN
        # ----------------------------------------------
        sample_snippets = snippets[:3]  # sample first 3 clusters
        sample_text = "\n\n".join(sample_snippets)

        sample_tokens = estimate_tokens(sample_text)
        tokens_per_snippet = sample_tokens / max(1, len(sample_snippets))
        estimated_total_tokens = int(tokens_per_snippet * len(snippets))

        final_tokens = estimated_total_tokens
        st.info(f"Estimated context tokens: {final_tokens}")

        # Build full context ONLY if under limit
        if final_tokens + TOKEN_BUFFER <= SAFE_TOKEN_LIMIT:
            final_context = "\n\n".join(snippets)
        else:
            final_context = None  # will be created after reductions


        # prepare safe defaults for reduction variables
        reduced_snippets = snippets
        shortened = snippets

        # If still too large, iteratively reduce: first drop backtracks, then shorten contexts, then sample clusters
        if final_tokens + TOKEN_BUFFER > SAFE_TOKEN_LIMIT:
            st.warning("Context too large — reducing detail to fit token limits.")

            # 1) remove backtracks (robust regex targeting our markers)
            reduced_snippets = []
            for s in snippets:
                s2 = re.sub(r"Causal Backtrack[\s\S]*?Cluster context", "Cluster context", s, flags=re.IGNORECASE)
                reduced_snippets.append(s2)
            final_context = "\n\n".join(reduced_snippets)
            final_tokens = estimate_tokens(final_context)

        if final_tokens + TOKEN_BUFFER > SAFE_TOKEN_LIMIT:
            # 2) aggressively shorten each snippet (take only first N chars)
            shortened = [s[:4000] for s in reduced_snippets]
            final_context = "\n\n".join(shortened)
            final_tokens = estimate_tokens(final_context)

        if final_tokens + TOKEN_BUFFER > SAFE_TOKEN_LIMIT:
            # 3) sample top-N clusters (already capped earlier but keep safety)
            sampled = shortened[:MAX_CLUSTERS]
            final_context = "\n\n".join(sampled)
            final_tokens = estimate_tokens(final_context)

        st.info(f"Final context size after reduction: {final_tokens} tokens.")

        final_answer = get_detailed_ai_analysis(
            api_key=MISTRAL_API_KEY,
            log_data_string=final_context,
            user_query=user_query,
            chat_history=chat_history
        )

    return final_answer


def ai_assistant_panel():
    # --- Setup and Checks ---
    combined_df = st.session_state.get("combined_df")
    if combined_df is None or combined_df.empty:
        st.info("No logs available for AI analysis. Apply filters first.")
        return

    st.subheader("🤖 AI Assistant")
    if not MISTRAL_API_KEY:
        st.warning("MISTRAL_API_KEY missing. AI features disabled.")
        return

    # --- Initialize Chat History in Session State ---
    if "messages" not in st.session_state:
        st.session_state.messages = []

    # ==================================================================
    # --- START OF FIX ---
    # 1. Create a container for the chat history with a fixed height
    # This makes the *history* scrollable, not the whole tab.
    # You can adjust the height (e.g., 500px) as needed.
    history_container = st.container(height=500)
    # ==================================================================

    # --- Display Prior Chat Messages (INSIDE the new container) ---
    with history_container:
        for message in st.session_state.messages:
            with st.chat_message(message["role"]): # "user" or "assistant"
                st.markdown(message["content"])
                if "mode" in message:
                    st.caption(f"Analysis Mode: {message['mode']}")

    # --- Chat Input and New Message Handling (OUTSIDE the new container) ---
    if prompt := st.chat_input("Ask about the selected logs..."):
        # Log query submission
        query_start_time = log_query_submission(prompt)

        # 1. Add user message to history.
        st.session_state.messages.append({"role": "user", "content": prompt})

        # (We will display the user message in the next run)
        
        # 2. Generate and display the assistant's response.
        with history_container:
            # Display the user's new prompt *inside* the container
            with st.chat_message("user"):
                st.markdown(prompt)

            with st.chat_message("assistant"):
                with st.spinner("Analyzing logs..."):
                    # (Your existing logic for getting ai_answer...)
                    # ...
                    # ==================================================================
                    # Reformat history (This logic is correct from your file)
                    simple_chat_history = []
                    for msg in st.session_state.messages[:-1]: 
                        if msg['role'] == 'user':
                            simple_chat_history.append({"question": msg['content']})
                        elif msg['role'] == 'assistant':
                            simple_chat_history.append({"answer": msg['content']})
                    # ==================================================================
                    
                    log_columns = ['timestamp', 'level', 'pid', 'tid', 'message']
                    for col in log_columns:
                        if col not in combined_df.columns:
                            combined_df[col] = 'N/A'

                    # --------------------------------------------
                    # FAST TOKEN ESTIMATION (NO FULL STRING YET)
                    # --------------------------------------------
                    SAMPLE_ROWS = 200  # how many rows to sample
                    sample_df = combined_df.head(SAMPLE_ROWS)[log_columns].apply(
                        lambda r: f"{r['timestamp']} {r['level']} [{r['pid']}:{r['tid']}] {r['message']}",
                        axis=1
                    )
                    sample_text = "\n".join(sample_df.tolist())

                    sample_tokens = estimate_tokens(sample_text)
                    avg_tokens_per_row = sample_tokens / max(1, len(sample_df))

                    estimated_total_tokens = int(avg_tokens_per_row * len(combined_df))

                    use_detailed_mode = (estimated_total_tokens + TOKEN_BUFFER) <= SAFE_TOKEN_LIMIT

                    # --------------------------------------------
                    # ONLY BUILD THE FULL STRING IF WE NEED IT
                    # --------------------------------------------
                    if use_detailed_mode:
                        full_log_string = "\n".join(
                            combined_df[log_columns].apply(
                                lambda r: f"{r['timestamp']} {r['level']} [{r['pid']}:{r['tid']}] {r['message']}",
                                axis=1
                            )
                        )
                        token_count = estimate_tokens(full_log_string)
                    else:
                        # fallback mode → no need to build full string
                        token_count = estimated_total_tokens


                    if use_detailed_mode:
                        mode = "Detailed"
                        ai_answer = get_detailed_ai_analysis(
                            api_key=MISTRAL_API_KEY,
                            log_data_string=full_log_string,
                            user_query=prompt,
                            chat_history=simple_chat_history
                        )
                    else:
                        mode = "Advanced Snippet Analysis"
                        ai_answer = run_advanced_snippet_analysis(
                            combined_df.copy(),
                            prompt,
                            simple_chat_history
                        )
                    
                    st.markdown(ai_answer)
                    # 3. Add the assistant's full response to the chat history.
                    st.session_state.messages.append({
                        "role": "assistant",
                        "content": ai_answer,
                        "mode": mode
                    })

                    # Log processing complete
                    log_processing_complete(query_start_time)
        
        # ==================================================================
        # --- START OF FIX ---
        # 4. Rerun the script. This is important to make the new messages
        # appear in the history container correctly.
        # st.rerun()
        # --- END OF FIX ---
        # ==================================================================
