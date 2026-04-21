import os
from flask import Flask, render_template
from config import Config

from routes.invoice_routes import invoice_routes
from routes.dashboard_routes import dashboard_routes

app = Flask(__name__)

app.config.from_object(Config)

# Ensure required folders exist
os.makedirs(Config.UPLOAD_FOLDER, exist_ok=True)
os.makedirs(Config.EXPORT_FOLDER, exist_ok=True)

app.register_blueprint(invoice_routes)
app.register_blueprint(dashboard_routes)


@app.route("/")
def landing():
    return render_template("home.html")


@app.route("/upload_page")
def upload_page():
    return render_template("upload.html")

if __name__ == "__main__":
    app.run(debug=True)