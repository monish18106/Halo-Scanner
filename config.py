import os
from dotenv import load_dotenv

load_dotenv()

class Config:

    BASE_DIR = os.path.abspath(os.path.dirname(__file__))
    UPLOAD_FOLDER = os.path.join(BASE_DIR, "uploads")
    EXPORT_FOLDER = os.path.join(BASE_DIR, "exports")

    MONGO_URI = "mongodb://localhost:27017/"
    DB_NAME = "invoice_db"

    GROQ_API_KEY = os.getenv("GROQ_API_KEY")

    ALLOWED_EXTENSIONS = {"pdf", "png", "jpg", "jpeg", "tiff", "webp", "heic", "heif", "docx", "doc", "xlsx", "xls"}