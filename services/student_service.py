from database.db import SessionLocal
from database.models import Student, Classroom

class StudentService:
    def get_all_students(self, classroom_id=None, search=None):
        db = SessionLocal()
        try:
            query = db.query(Student).filter_by(is_active=True)
            if classroom_id:
                query = query.filter_by(classroom_id=classroom_id)
            if search:
                pattern = f"%{search}%"
                query = query.filter(
                    (Student.full_name.ilike(pattern)) | (Student.student_id.ilike(pattern)) | (Student.email.ilike(pattern))
                )
            students = query.order_by(Student.student_id).all()
            return [s.to_dict() for s in students]
        finally:
            db.close()

    def get_student_by_id(self, student_id):
        db = SessionLocal()
        try:
            s = db.query(Student).filter_by(id=student_id).first()
            return s.to_dict() if s else None
        finally:
            db.close()

    def create_student(self, data):
        db = SessionLocal()
        try:
            # Check unique constraints
            existing = db.query(Student).filter(
                (Student.student_id == data["student_id"]) | (Student.email == data["email"])
            ).first()
            if existing:
                return None, "Student ID or Email already exists"

            student = Student(
                student_id=data["student_id"],
                full_name=data["full_name"],
                email=data["email"],
                gender=data.get("gender", "Not specified"),
                classroom_id=data.get("classroom_id"),
                photo_path=data.get("photo_path"),
                biometric_consent=data.get("biometric_consent", False),
                is_active=True
            )
            db.add(student)
            db.commit()
            return student.to_dict(), "Student registered successfully"
        finally:
            db.close()

    def update_student(self, student_id, data):
        db = SessionLocal()
        try:
            student = db.query(Student).filter_by(id=student_id).first()
            if not student:
                return None, "Student not found"

            student.full_name = data.get("full_name", student.full_name)
            student.email = data.get("email", student.email)
            student.gender = data.get("gender", student.gender)
            if "classroom_id" in data:
                student.classroom_id = data["classroom_id"]
            if "biometric_consent" in data:
                student.biometric_consent = data["biometric_consent"]
            if "photo_path" in data and data["photo_path"]:
                student.photo_path = data["photo_path"]

            db.commit()
            return student.to_dict(), "Student updated successfully"
        finally:
            db.close()

    def delete_student(self, student_id):
        db = SessionLocal()
        try:
            student = db.query(Student).filter_by(id=student_id).first()
            if not student:
                return False, "Student not found"
            db.delete(student)
            db.commit()
            return True, "Student deleted successfully"
        finally:
            db.close()

    # Classroom operations
    def get_all_classrooms(self):
        db = SessionLocal()
        try:
            classrooms = db.query(Classroom).all()
            return [c.to_dict() for c in classrooms]
        finally:
            db.close()

    def create_classroom(self, data):
        db = SessionLocal()
        try:
            existing = db.query(Classroom).filter_by(code=data["code"]).first()
            if existing:
                return None, "Classroom code already exists"

            cr = Classroom(
                name=data["name"],
                code=data["code"],
                capacity=data.get("capacity", 40),
                description=data.get("description", "")
            )
            db.add(cr)
            db.commit()
            return cr.to_dict(), "Classroom created successfully"
        finally:
            db.close()

    def delete_classroom(self, classroom_id):
        db = SessionLocal()
        try:
            cr = db.query(Classroom).filter_by(id=classroom_id).first()
            if not cr:
                return False, "Classroom not found"
            db.delete(cr)
            db.commit()
            return True, "Classroom deleted successfully"
        finally:
            db.close()
