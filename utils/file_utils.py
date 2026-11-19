import os
from werkzeug.utils import secure_filename
from config import Config

def allowed_file(filename, allowed_extensions):
    return "." in filename and filename.rsplit(".", 1)[1].lower() in allowed_extensions

def save_uploaded_file(file_storage, target_folder, prefix=""):
    if not file_storage or file_storage.filename == "":
        return None
    filename = secure_filename(file_storage.filename)
    if prefix:
        filename = f"{prefix}_{filename}"
    filepath = target_folder / filename
    file_storage.save(filepath)
    return str(filepath)
