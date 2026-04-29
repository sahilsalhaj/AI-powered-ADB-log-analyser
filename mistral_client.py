import requests
import time
from requests.exceptions import RequestException
from config import MISTRAL_API_URL, MISTRAL_DETAILED_MODEL, MISTRAL_SUMMARY_MODEL
from utils import log_api_call_start, log_api_call_end

def get_chunk_summary(api_key, log_chunk_string, user_query, model=MISTRAL_SUMMARY_MODEL):
    """
    Asks the AI to summarize a chunk of logs and identify important PIDs/TIDs.
    """
    system_prompt = (
        "You are a log analysis assistant. Your task is to process a chunk of logs and extract key information. "
        "1. Briefly summarize the main activities, errors, or warnings in this chunk. Focus ONLY on the provided logs. "
        "2. Based on the user's question and any errors, identify the most relevant Process IDs (PID) and Thread IDs (TID). "
        "3. List the identified PIDs and TIDs at the end in the format: 'RELEVANT_THREADS: [pid:tid, pid:tid, ...]'. If none, write 'RELEVANT_THREADS: []'.\n\n"
        f"The user's overall question is: '{user_query}'"
    )
    
    messages = [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": f"Analyze this log chunk:\n---\n{log_chunk_string}\n---"}
    ]
    
    payload = {"model": model, "messages": messages}
    headers = {
        "Content-Type": "application/json",
        "Accept": "application/json",
        "Authorization": f"Bearer {api_key}",
    }

    # Use request helper with retries
    try:
        # Log API call start
        api_start_time = log_api_call_start("get_chunk_summary", user_query)
        response = _post_with_retries(payload, api_key, timeout=120)
        # Log API call end
        log_api_call_end("get_chunk_summary", api_start_time)
        return response["choices"][0]["message"]["content"]
    except Exception as e:
        # Log API call end on error
        log_api_call_end("get_chunk_summary", api_start_time)
        return f"### API Error during chunk summary\n{e}"

def get_detailed_ai_analysis(api_key, log_data_string, user_query="", model=MISTRAL_DETAILED_MODEL, chat_history=None):
    """Detailed analysis using Mistral with optional user question and chat history."""
    system_prompt = (
        "You are a senior software engineer specializing in system diagnostics. You will be given a set of logs and summaries to analyze. "
        "The context may contain two parts: \n"
        "1. A series of high-level summaries from different log chunks.\n"
        "2. A detailed, chronological history for specific threads of interest that were pulled from the full log.\n\n"
        "Your task is to synthesize ALL of this information to answer the user's question comprehensively. "
        "Correlate the summaries with the detailed thread logs to build a complete picture of the events."
    )

    messages = [{"role": "system", "content": system_prompt}]

    if chat_history:
        # --- NEW FIXED CODE for mistral_client.py ---

# Add the previous chat history, assigning the correct roles
        for entry in chat_history:
            if "question" in entry:
                messages.append({"role": "user", "content": entry["question"]})
            elif "answer" in entry:
                messages.append({"role": "assistant", "content": entry["answer"]})

        # --- END OF FIX ---

    messages.append({"role": "user", "content": f"User Question: \"{user_query}\"\n\nLog Context:\n---\n{log_data_string}\n---"})

    payload = {"model": model, "messages": messages}
    try:
        # Log API call start
        api_start_time = log_api_call_start("get_detailed_ai_analysis")
        response = _post_with_retries(payload, api_key, timeout=180)
        # Log API call end
        log_api_call_end("get_detailed_ai_analysis", api_start_time)
        return response["choices"][0]["message"]["content"]
    except Exception as e:
        # Log API call end on error
        log_api_call_end("get_detailed_ai_analysis", api_start_time)
        return f"### API Error\n{e}"


def get_summary_ai_analysis(api_key, log_messages_string, user_query="", model=MISTRAL_SUMMARY_MODEL, chat_history=None):
    """Summary-only analysis with optional user question and chat history."""
    system_prompt = (
        "You are a software diagnostics assistant. Analyze the following sequence of log messages "
        "and answer the user's question based on them.\n\n"
        f"User question: {user_query}\n\n"
    )

    messages = [{"role": "system", "content": system_prompt}]

    if chat_history:
        for entry in chat_history:
            messages.append({"role": "user", "content": entry["question"]})
            messages.append({"role": "assistant", "content": entry["answer"]})

    messages.append({"role": "user", "content": f"Here are the log messages:\n---\n{log_messages_string}\n---"})

    payload = {"model": model, "messages": messages}
    try:
        # Log API call start
        api_start_time = log_api_call_start("get_summary_ai_analysis")
        response = _post_with_retries(payload, api_key, timeout=180)
        # Log API call end
        log_api_call_end("get_summary_ai_analysis", api_start_time)
        return response["choices"][0]["message"]["content"]
    except Exception as e:
        # Log API call end on error
        log_api_call_end("get_summary_ai_analysis", api_start_time)
        return f"### API Error\nFailed to reach Mistral API: {e}"


# in mistral_client.py: replace _post_with_retries retry logic
def _post_with_retries(payload, api_key, timeout=120, max_retries=2, backoff_factor=1.5):
    headers = {
        "Content-Type": "application/json",
        "Accept": "application/json",
        "Authorization": f"Bearer {api_key}",
    }

    wait = 0.5
    for attempt in range(1, max_retries + 1):
        try:
            resp = requests.post(MISTRAL_API_URL, headers=headers, json=payload, timeout=timeout)
            resp.raise_for_status()
            return resp.json()
        except RequestException as e:
            status = None
            if getattr(e, 'response', None) is not None:
                status = e.response.status_code
                # If rate limited, respect Retry-After if provided
                if status == 429:
                    retry_after = e.response.headers.get("Retry-After")
                    if retry_after:
                        time.sleep(float(retry_after))
                    else:
                        time.sleep(wait)
                elif 400 <= status < 500:
                    # client error (not rate limit) — don't retry
                    raise
            if attempt == max_retries:
                raise
            time.sleep(wait)
            wait *= backoff_factor
