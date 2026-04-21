# HaloScanner - Invoice Data Extraction System

## 📄 Project Overview

**HaloScanner** is an intelligent invoice processing system that automatically extracts structured data from PDF, images, and documents using **OCR (Optical Character Recognition)** and **LLM (Large Language Models)**.

### What It Does
- Uploads PDFs, images, and documents (DOCX, XLSX, etc.)
- Automatically extracts invoice details: vendor, buyer, items, taxes, totals
- Detects & validates GSTIN (Indian tax ID)
- Exports results as JSON and PDF
- Stores all data in MongoDB with full history
- Provides a dashboard to view and manage extracted invoices

### Key Features
✅ Multi-format support (PDF, PNG, JPG, TIFF, WEBP, HEIC, DOCX, XLSX)  
✅ Smart image preprocessing with 4 OCR strategies  
✅ AI-powered data extraction using Groq Llama LLM  
✅ GSTIN validation & GST tax calculation  
✅ Batch processing with multi-page support  
✅ Download exports as JSON or PDF  
✅ Full invoice history & duplicate detection  

---

## 🚀 Quick Start

### Prerequisites
- **Python 3.7+**
- **MongoDB** (local or remote)
- **Groq API Key** (free tier available at https://console.groq.com)

### Step 1: Clone the Repository
```bash
git clone https://github.com/YOUR-USERNAME/haloscanner.git
cd haloscanner

### step 2: Create Virtual Environment
# Windows
python -m venv venv
venv\Scripts\activate

# macOS/Linux
python3 -m venv venv
source venv/bin/activate

### Step 3: Install Dependencies
pip install -r requirements.txt

### Step 4: Set Up Environment Variables
GROQ_API_KEY=your_groq_api_key_here


### Step 5: Start MongoDB# If MongoDB is installed locally
mongod

# Or use Docker
docker run -d -p 27017:27017 --name mongodb mongo

### Step 6: Run the Application
python app.py



Project Structure

haloscanner/
├── app.py                 # Main Flask application
├── config.py              # Configuration settings
├── requirements.txt       # Python dependencies
├── routes/
│   ├── invoice_routes.py  # Upload & export API
│   └── dashboard_routes.py # Dashboard & history
├── services/
│   ├── ocr_service.py      # OCR extraction (PaddleOCR)
│   ├── llm_service.py      # LLM processing (Groq)
│   ├── preprocess_service.py # Image preprocessing
│   ├── pdf_service.py      # PDF to image conversion
│   ├── export_service.py   # JSON & PDF export
│   └── validation_service.py # GSTIN & tax validation
├── models/
│   └── invoice.py          # MongoDB schema
├── templates/              # HTML UI
├── static/                 # CSS, JS, assets
├── uploads/                # Temporary uploaded files
└── exports/                # Generated exports

### config.py

Adjust these settings as needed:

# MongoDB connection
MONGO_URI = "mongodb://localhost:27017/"
DB_NAME = "invoice_db"

# Allowed file types
ALLOWED_EXTENSIONS = {"pdf", "png", "jpg", "jpeg", "tiff", "webp", "heic", "heif", "docx", "doc", "xlsx", "xls"}

# Upload & export folders
UPLOAD_FOLDER = "uploads"
EXPORT_FOLDER = "exports"