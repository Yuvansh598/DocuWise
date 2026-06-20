# DocuWise

DocuWise is an intelligent, locally-run desktop document manager that leverages AI (NVIDIA NIM and Google Gemini) to extract, analyze, and automatically organize your documents, finding duplicates and highlighting key files so you can save time and storage space.

## Features
- **AI-Powered Analysis**: Automatically categorizes files, generates subjects, summaries, and determines importance.
- **Duplicate Detection**: Finds similar and identical documents based on content embeddings to help you save space.
- **Local SQLite Database**: All metadata is stored locally and stays on your machine.
- **Desktop UI**: A modern PyQt6 interface to manage and browse your scanned folders.
- **Resilient Pipeline**: Gracefully handles missing files, errors, and rate limits without crashing.

---

## 🛠️ Prerequisites

Before you begin, ensure you have the following installed on your system:
- **Python 3.10+** (Python 3.12 is recommended)
- **Git**

You will also need API keys for the AI providers:
- **NVIDIA NIM API Key** (Primary): Obtain from [build.nvidia.com](https://build.nvidia.com/)
- **Google Gemini API Key** (Secondary): Obtain from [aistudio.google.com](https://aistudio.google.com/)

---

## 🚀 Setup Instructions

### 1. Clone the Repository
Open your terminal or command prompt and run:
```bash
git clone https://github.com/Yuvansh598/DocuWise.git
cd DocuWise
```

### 2. Create a Virtual Environment
It is highly recommended to isolate the project dependencies. Run the following command in the project directory:

**Windows:**
```cmd
python -m venv venv
venv\Scripts\activate
```

**macOS/Linux:**
```bash
python3 -m venv venv
source venv/bin/activate
```

### 3. Install Dependencies
With the virtual environment activated, install the required packages:
```bash
pip install -r requirements.txt
```

---

## 🔑 Configuring API Keys (Important!)

Your API keys must **NOT** be placed directly inside the code (e.g., `config.py`) to prevent them from being accidentally pushed to GitHub.

DocuWise uses a `.env` file to securely load these keys.

1. In the root directory of the project, you will find a file named `.env.example`.
2. **Create a new file** in the same directory and name it `.env`.
3. Open the `.env` file and add your actual API keys like this:

```ini
NVIDIA_API_KEY=your_actual_nvidia_key_here
GEMINI_API_KEY=your_actual_gemini_key_here
```

*(Note: The `.env` file is already listed in `.gitignore`, so it will be safely ignored by Git.)*

---

## 🖥️ Running the Application

Once your virtual environment is active and your `.env` file is set up, you can launch the DocuWise desktop interface by running:

```bash
python main.py
```

### How to use:
1. When the UI opens, click **"Browse Folder"** and select a folder containing the documents you want to organize.
2. Click **"Scan Documents"**. The pipeline will run in the background (Extracting text -> AI Analysis -> Generating Embeddings).
3. Review your documents in the table, check the **Duplicates** panel to save space, and view your **Category Distribution**!

---

## 📁 Project Structure

- `main.py` - Entry point for the PyQt6 desktop application.
- `config.py` - Central configuration and settings (loads API keys via python-dotenv).
- `core/` - The backend engine.
  - `pipeline.py` - Orchestrates the scan, extract, analyze, and embed stages.
  - `scanner.py` - Discovers files on the filesystem.
  - `extractor.py` - Extracts text from PDFs, DOCX, PPTX, etc.
  - `analyzer.py` - Calls NVIDIA NIM or Gemini to classify and summarize text.
  - `embedder.py` - Generates vector embeddings for duplicate detection.
  - `database.py` - Local SQLite database operations.
- `ui/` - The frontend application.
  - `main_window.py` - The main dashboard layout and background worker.
  - `document_table.py` - The interactive table and document details panel.
  - `file_actions.py` - Shared helpers for opening files and right-click menus.
- `storage/` - Automatically created directory where your local `docuwise.db` is stored.
