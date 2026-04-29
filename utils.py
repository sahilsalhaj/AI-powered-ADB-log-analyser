import logging
import time
from datetime import datetime

# Set up logging configuration
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    datefmt='%Y-%m-%d %H:%M:%S',
    handlers=[
        logging.FileHandler('chatbot_processing.log'),
        logging.StreamHandler()
    ]
)

def log_query_submission(query):
    """Log when a query is submitted by the user."""
    logging.info(f"Query submitted: {query}")
    return time.time()

def log_api_call_start(api_name, query=None):
    """Log when an API call starts."""
    if query:
        logging.info(f"API call started: {api_name} with query: {query}")
    else:
        logging.info(f"API call started: {api_name}")
    return time.time()

def log_api_call_end(api_name, start_time):
    """Log when an API call ends with duration."""
    duration = time.time() - start_time
    logging.info(f"API call ended: {api_name} after {duration:.2f} seconds")

def log_processing_complete(start_time):
    """Log when processing is complete with total duration."""
    duration = time.time() - start_time
    logging.info(f"Processing complete after {duration:.2f} seconds")
