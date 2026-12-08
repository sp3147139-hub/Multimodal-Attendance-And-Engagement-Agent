import os
from werkzeug.utils import secure_filename
from config import Config


def allowed_file(filename, allowed_extensions):
    if not filename or "." not in filename:
        return False
    # Reject null-byte or path-traversal attempts
    if "\x00" in filename or "/" in filename or "\\" in filename:
        return False
    ext = filename.rsplit(".", 1)[1].lower()
    return ext in {e.lower() for e in allowed_extensions}


def validate_uploaded_file(file_storage, allowed_extensions):
    """Validates an uploaded FileStorage object. Returns (is_valid, error_message)."""
    if not file_storage or not file_storage.filename:
        return False, "No file selected."
    raw_name = file_storage.filename
    if ".." in raw_name or "/" in raw_name or "\\" in raw_name:
        return False, "Invalid filename (path traversal detected)."
    if not allowed_file(raw_name, allowed_extensions):
        allowed_str = ", ".join(sorted(allowed_extensions))
        return False, f"Unsupported file type. Allowed extensions: {allowed_str}"
    return True, None


def save_uploaded_file(file_storage, target_folder, prefix=""):
    if not file_storage or file_storage.filename == "":
        return None
    filename = secure_filename(file_storage.filename)
    if not filename:
        return None
    if prefix:
        filename = f"{prefix}_{filename}"
    filepath = target_folder / filename
    file_storage.save(filepath)
    return str(filepath)
