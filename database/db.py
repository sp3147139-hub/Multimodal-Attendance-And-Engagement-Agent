from sqlalchemy import create_engine
from sqlalchemy.orm import declarative_base, sessionmaker, scoped_session
from config import Config

engine = create_engine(
    Config.SQLALCHEMY_DATABASE_URI,
    connect_args={"check_same_thread": False} if "sqlite" in Config.SQLALCHEMY_DATABASE_URI else {},
    echo=False
)

SessionLocal = scoped_session(
    sessionmaker(autocommit=False, autoflush=False, expire_on_commit=False, bind=engine)
)
Base = declarative_base()

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

def init_db():
    import database.models  # noqa: F401
    Base.metadata.create_all(bind=engine)
    
    # Auto-migrate SQLite schema if columns were added
    from sqlalchemy import text
    try:
        with engine.connect() as conn:
            # attendance_records columns
            result = conn.execute(text("PRAGMA table_info(attendance_records)")).fetchall()
            col_names = [row[1] for row in result]
            if col_names and "warning_count" not in col_names:
                conn.execute(text("ALTER TABLE attendance_records ADD COLUMN warning_count INTEGER DEFAULT 0"))
                conn.commit()

            # students columns
            stu_result = conn.execute(text("PRAGMA table_info(students)")).fetchall()
            stu_cols = [row[1] for row in stu_result]
            if stu_cols and "password_hash" not in stu_cols:
                conn.execute(text("ALTER TABLE students ADD COLUMN password_hash VARCHAR(256)"))
                conn.commit()
    except Exception as e:
        pass
