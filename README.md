# HealthScan AI

Medical Report Analyzer - Upload blood test reports (PDF/image), extract data using OCR, and get AI-powered analysis with RAG + Gemini.

## Tech Stack

- **Backend**: Python 3.11 + Flask
- **Database**: MySQL
- **Vector DB**: ChromaDB (RAG)
- **LLM**: Google Gemini 1.5 Flash
- **OCR**: PyMuPDF + Tesseract
- **Frontend**: HTML5 + CSS3 + Vanilla JS + Chart.js

## Prerequisites

1. **Python 3.11+** installed
2. **MySQL** installed and running
3. **Tesseract OCR** installed on system

## Setup Instructions

### Step 1: Install Tesseract OCR

**Windows:**
1. Download Tesseract installer from: https://github.com/UB-Mannheim/tesseract/wiki
2. Run the installer (e.g., `tesseract-ocr-w64-setup-5.3.1.20230401.exe`)
3. Note the installation path (default: `C:\Program Files\Tesseract-OCR`)
4. Add to PATH: `C:\Program Files\Tesseract-OCR`
5. Verify: Run `tesseract --version` in terminal

**macOS:**
```bash
brew install tesseract
```

**Linux (Ubuntu/Debian):**
```bash
sudo apt-get update
sudo apt-get install tesseract-ocr
```

### Step 2: Configure Environment Variables

Edit the `.env` file with your credentials:

```env
GEMINI_API_KEY=your_gemini_api_key_here
MYSQL_USER=root
MYSQL_PASSWORD=your_mysql_password
MYSQL_HOST=localhost
MYSQL_DB=healthscan
FLASK_SECRET_KEY=change_this_to_random_string
UPLOAD_FOLDER=uploads
```

To get Gemini API key:
1. Go to https://aistudio.google.com/app/apikey
2. Create a new API key
3. Copy to `.env` file

### Step 3: Install Dependencies

```bash
cd healthscan
pip install -r requirements.txt
```

### Step 4: Create MySQL Database

The app will auto-create the database on first run. Make sure MySQL is running.

### Step 5: Run the Application

```bash
python app.py
```

The app will start at: http://127.0.0.1:5000

## Usage

1. **Upload**: Go to homepage, fill patient details, drag/drop PDF or image of blood report
2. **Analyze**: System extracts text via OCR, runs RAG + Gemini analysis
3. **Results**: View risk score, biomarker analysis, red flags, lifestyle tips
4. **Dashboard**: View all reports, search by patient, see trend charts

## Project Structure

```
healthscan/
├── app.py                 # Flask entry point
├── config.py              # Configuration
├── requirements.txt       # Dependencies
├── .env                   # Environment variables
├── models/
│   └── database.py        # SQLAlchemy models
├── services/
│   ├── ocr_service.py     # PDF/Image text extraction
│   ├── rag_service.py     # ChromaDB RAG pipeline
│   └── gemini_service.py  # Gemini API calls
├── routes/
│   ├── upload.py          # Upload endpoint
│   ├── analyze.py         # Analysis endpoint
│   └── dashboard.py       # Dashboard + trends API
├── templates/
│   ├── base.html          # Layout
│   ├── index.html         # Upload page
│   ├── results.html       # Analysis results
│   └── dashboard.html     # Reports dashboard
└── static/
    ├── css/style.css      # Styles
    └── js/main.js         # JavaScript
```

## Troubleshooting

- **OCR not working**: Ensure Tesseract is in PATH
- **Gemini API errors**: Check API key in `.env`
- **Database connection**: Verify MySQL credentials in `.env`
- **ChromaDB errors**: Delete `chroma_store` folder and restart

## API Keys
env
env.example
