# 📱 ADB Log Analyzer Dashboard

An intelligent log analysis tool that combines a powerful Streamlit dashboard with a cutting-edge AI assistant to help you visualize, filter, and understand complex Android Debug Bridge (ADB) logs.

## ✨ Features

- **Interactive Dashboard**: A clean, modern interface for visualizing log data.
- **Advanced Filtering**: Sift through logs by component, log level, keywords, and time range.
- **AI-Powered Analysis**: Ask questions in natural language and get detailed insights from an AI assistant powered by Mistral.
- **Smart Log Handling**: Intelligently processes huge log files that exceed normal token limits by summarizing and focusing on the most critical events.
- **Rich Visualizations**: A suite of charts and graphs to help you spot trends and anomalies, including:
  - Log Level Distribution (Pie Chart)
  - Log Activity Over Time (Bar Chart)
  - Error & Warning Levels Over Time (Area Chart)
  - Log Events by Component (Scatter Plot)
  - Log Level Density Flow (KDE Plot)

## 🚀 Getting Started

### Prerequisites

- Python 3.8+
- An API key from [Mistral AI](https://mistral.ai/)

### Installation


1.  **Install the required packages:**
    ```bash
    pip install -r requirements.txt
    ```

2.  **Set up your environment variables:**
    Create a file named `.env` in the root of the project and add your Mistral API key:
    ```
    MISTRAL_API_KEY="your_mistral_api_key_here"
    ```

### Running the Application

Launch the Streamlit app with the following command:

```bash
streamlit run app.py
```

Your browser should open with the dashboard at `http://localhost:8501`.

## 📊 Dashboard Walkthrough

### 1. Upload Your Log File

Drag and drop your ADB log file (`.txt` or `.log`) into the file uploader. The application will immediately parse it.

### 2. Apply Filters

Use the **Filters** section to narrow down the data:

- **Choose Components**: Select specific log tags to focus on. The tool automatically groups related tags (e.g., `ActivityManager` and its sub-components). You can select an `(all_subclasses)` option to include all related logs.
- **Select Log Levels**: Filter by log severity (Error, Warning, Info, Debug, Verbose).
- **Keyword Filter**: Search for specific terms within log messages.
- **Enable Timeline Filter**: Activate this for time-based analysis. This is optional as it can be slower for very large files.

### 3. Explore the Dashboard Tabs

#### 📊 Overview

Get a high-level summary of your log data:
- **Metrics**: Total counts for each log level.
- **Log Level Distribution**: A pie chart showing the percentage of each log level.

#### 📈 Timeline

If the timeline filter is enabled, this tab provides time-series visualizations:
- **Log Activity Over Time**: A bar chart showing the volume of logs per second.
- **Error & Warning Levels Over Time**: An area chart to track critical issues.
- **Log Events by Component**: A scatter plot showing which components were logging at what time.
- **Log Level Density Flow**: A smoothed KDE plot to visualize the concentration of different log levels.

#### 🤖 AI Assistant

This is where you can interact with the AI to analyze the filtered logs:
- **Ask a Question**: Type a question in plain English (e.g., "What caused the crash around 14:32?" or "Why is the app running so slowly?").
- **Get Insights**: The AI will analyze the logs and provide a detailed answer. If the log data is too large, it will automatically switch to an **Advanced Snippet Analysis** mode, where it intelligently extracts the most relevant parts of the log to answer your question.

#### 📄 Raw Logs

View the filtered log data in a simple table format.

## 🧠 How the AI Works

The AI assistant has two modes:

1.  **Detailed Mode**: If the filtered log data is small enough, it sends the entire context to the Mistral model for a comprehensive analysis.
2.  **Advanced Snippet Analysis**: For large log files, the application performs a multi-step process to avoid exceeding token limits while still providing a deep analysis:
    - It identifies "points of interest" (errors, warnings, and keyword matches).
    - It clusters nearby events to group related activity.
    - It creates focused "snippets" around each cluster, including a **causal backtrack** to trace the history of the primary thread involved.
    - This curated, high-value context is then sent to the AI, allowing it to perform a deep analysis on a massive amount of data.

This intelligent approach ensures you get meaningful insights even from the largest and most complex log files.



# Project Structure
```bash
adb_log_analyzer/
│
├── app.py                   # Main Streamlit application
├── chatbot.py               # AI assistant panel using Mistral API
├── mitrsl_client.py         # Mistral API interaction functions
├── parse_logs.py            # Core log parsing logic & CLI wrapper
├── ui_components.py         # Plotly visualizations and CSS
├── utils.py                 # Helper functions (component hierarchy)
├── config.py                # Config variables & constants (customisable)
└── requirements.txt
```
 