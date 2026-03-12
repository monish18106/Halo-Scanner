import os
from config import Config

def allowed_file(filename):

    return "." in filename and filename.rsplit(".",1)[1].lower() in Config.ALLOWED_EXTENSIONS


def save_file(file):

    path = os.path.join(Config.UPLOAD_FOLDER,file.filename)

    file.save(path)

    return path