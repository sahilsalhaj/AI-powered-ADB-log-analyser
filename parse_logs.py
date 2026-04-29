import re
import os
import argparse
import json
from collections import defaultdict

# --- Core Parsing Logic ---

def parse_log_data(log_file_stream):
    """
    Parses log data from a file-like object (stream) and returns a nested dictionary.

    Args:
        log_file_stream: A file-like object (e.g., from open() or StringIO).

    Returns:
        A defaultdict containing the parsed log data, organized by component.
    """
    log_pattern = re.compile(
        r'^(?P<timestamp>\d{2}-\d{2}\s\d{2}:\d{2}:\d{2}\.\d{3})\s+'
        r'(?P<pid>\d+)\s+(?P<tid>\d+)\s+'
        r'(?P<level>[A-Z])\s+'
        r'(?P<tag>[^:]+):\s+'
        r'(?P<message>.*)$'
    )
    
    all_logs = defaultdict(lambda: {"error_count": 0, "warning_count": 0, "logs": []})
    
    total_lines = 0
    matched_lines = 0
    unmatched_lines = 0

    for line in log_file_stream:
        total_lines += 1
        match = log_pattern.match(line.strip())
        if match:
            matched_lines += 1
            log_data = match.groupdict()
            tag = log_data.pop('tag').strip()
            level = log_data.get('level')

            if level == 'E':
                all_logs[tag]['error_count'] += 1
            elif level == 'W':
                all_logs[tag]['warning_count'] += 1
            
            all_logs[tag]['logs'].append(log_data)
        else:
            unmatched_lines += 1
    return all_logs

def run_cli_parser(log_file_path, output_json_path):
    """
    Wrapper function to run the parser from the command line, handling file I/O.
    """
    print(f"Starting to parse '{log_file_path}'...")
    if not os.path.exists(log_file_path):
        print(f"Error: Log file not found at '{log_file_path}'")
        return

    try:
        with open(log_file_path, 'r', encoding='utf-8', errors='ignore') as log_file:
            all_logs = parse_log_data(log_file)
        
        print("\n--- In-Memory Aggregation Complete ---")
        print("Writing all components to a single JSON file...")

        with open(output_json_path, 'w', encoding='utf-8') as json_file:
            json.dump(all_logs, json_file, indent=4)
        
        total_errors = sum(data['error_count'] for data in all_logs.values())
        total_warnings = sum(data['warning_count'] for data in all_logs.values())

        print("\n--- Parsing Complete ---")
        print(f"Components found:      {len(all_logs):,}")
        print(f"Total Errors found:    {total_errors:,}")
        print(f"Total Warnings found:  {total_warnings:,}")
        print(f"Nested JSON report saved to: '{output_json_path}'")

    except MemoryError:
        print("\n--- Memory Error ---")
        print("The log file is too large to process into a single nested JSON in memory.")
    except Exception as e:
        print(f"\nAn error occurred during parsing: {e}")

if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="An ADB log parser that creates a single, nested JSON file organized by component tag."
    )
    parser.add_argument(
        "logfile", 
        help="Path to the adb log file you want to parse."
    )
    
    args = parser.parse_args()
    
    input_log_file = args.logfile
    results_dir = 'results'
    os.makedirs(results_dir, exist_ok=True)
    
    base_name = os.path.basename(input_log_file)
    file_name_without_ext = os.path.splitext(base_name)[0]
    output_filename = f"{file_name_without_ext}_report.json"
    output_path = os.path.join(results_dir, output_filename)
    
    run_cli_parser(input_log_file, output_path)

