from flask import Blueprint, render_template, request, redirect, url_for, flash, jsonify
from routes.auth import login_required
from services.student_service import StudentService
from utils.file_utils import save_uploaded_file, allowed_file
from config import Config

students_bp = Blueprint("students", __name__, url_prefix="/students")
student_service = StudentService()

@students_bp.route("/")
@login_required
def index():
    classroom_id = request.args.get("classroom_id", type=int)
    search = request.args.get("search", "").strip()
    
    students = student_service.get_all_students(classroom_id=classroom_id, search=search)
    classrooms = student_service.get_all_classrooms()
    
    return render_template(
        "admin/students.html",
        students=students,
        classrooms=classrooms,
        selected_classroom=classroom_id,
        search_query=search
    )

@students_bp.route("/add", methods=["POST"])
@login_required
def add_student():
    student_id = request.form.get("student_id", "").strip()
    full_name = request.form.get("full_name", "").strip()
    email = request.form.get("email", "").strip()
    gender = request.form.get("gender", "Not specified")
    classroom_id = request.form.get("classroom_id", type=int)
    biometric_consent = bool(request.form.get("biometric_consent"))

    photo_path = None
    if "photo" in request.files:
        photo_file = request.files["photo"]
        if photo_file and allowed_file(photo_file.filename, Config.ALLOWED_IMAGE_EXTENSIONS):
            photo_path = save_uploaded_file(photo_file, Config.STUDENTS_FOLDER, prefix=student_id)

    data = {
        "student_id": student_id,
        "full_name": full_name,
        "email": email,
        "gender": gender,
        "classroom_id": classroom_id,
        "biometric_consent": biometric_consent,
        "photo_path": photo_path
    }

    res, msg = student_service.create_student(data)
    if res:
        flash(msg, "success")
    else:
        flash(msg, "danger")

    return redirect(url_for("students.index"))

@students_bp.route("/<int:student_id>/delete", methods=["POST"])
@login_required
def delete_student(student_id):
    success, msg = student_service.delete_student(student_id)
    if success:
        flash(msg, "success")
    else:
        flash(msg, "danger")
    return redirect(url_for("students.index"))

@students_bp.route("/<int:student_id>/edit", methods=["POST"])
@login_required
def edit_student(student_id):
    full_name = request.form.get("full_name", "").strip()
    email = request.form.get("email", "").strip()
    gender = request.form.get("gender", "Not specified")
    classroom_id = request.form.get("classroom_id", type=int)
    biometric_consent = bool(request.form.get("biometric_consent"))

    data = {
        "full_name": full_name,
        "email": email,
        "gender": gender,
        "classroom_id": classroom_id,
        "biometric_consent": biometric_consent
    }

    if "photo" in request.files:
        photo_file = request.files["photo"]
        if photo_file and allowed_file(photo_file.filename, Config.ALLOWED_IMAGE_EXTENSIONS):
            data["photo_path"] = save_uploaded_file(photo_file, Config.STUDENTS_FOLDER, prefix=f"edit_{student_id}")

    res, msg = student_service.update_student(student_id, data)
    if res:
        flash(msg, "success")
    else:
        flash(msg, "danger")

    return redirect(url_for("students.index"))
