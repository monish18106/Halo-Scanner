import os
from dotenv import load_dotenv

load_dotenv()

class Config:

    UPLOAD_FOLDER = "uploads"
    EXPORT_FOLDER = "exports"

    MONGO_URI = "mongodb://localhost:27017/"
    DB_NAME = "invoice_db"

    GROQ_API_KEY = os.getenv("GROQ_API_KEY")

    ALLOWED_EXTENSIONS = {"pdf","png","jpg","jpeg","tiff","webp"}