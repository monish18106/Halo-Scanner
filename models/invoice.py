from pymongo import MongoClient
from config import Config

client = MongoClient(Config.MONGO_URI)

db = client[Config.DB_NAME]

collection = db["invoices"]

def save_invoice(data):

    result = collection.insert_one(data)

    return str(result.inserted_id)