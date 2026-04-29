import pandas as pd
from parse_logs import parse_log_data

def analyze_log_data(log_file_path):
    """
    Analyze the log data from a file and print detailed information about the DataFrame.

    Args:
        log_file_path (str): Path to the log file to analyze.
    """
    try:
        with open(log_file_path, 'r', encoding='utf-8', errors='ignore') as log_file:
            all_logs = parse_log_data(log_file)

        # Convert the nested dictionary to a DataFrame
        logs_list = []
        for component, data in all_logs.items():
            for log in data['logs']:
                log['Component'] = component
                logs_list.append(log)

        df = pd.DataFrame(logs_list)

        # Print detailed information about the DataFrame
        print("DataFrame Info:")
        print(df.info())

        print("\nDataFrame Head:")
        print(df.head())

        print("\nDataFrame Columns:")
        print(df.columns)

        print("\nDataFrame Shape:")
        print(df.shape)

        print("\nDataFrame Description:")
        print(df.describe())

        print("\nDataFrame Sample:")
        print(df.sample(5))

        print("\nDataFrame Component Counts:")
        print(df['Component'].value_counts())

    except Exception as e:
        print(f"An error occurred while analyzing the log data: {e}")

if __name__ == "__main__":
    log_file_path = input("Enter the path to the log file: ")
    analyze_log_data(log_file_path)
