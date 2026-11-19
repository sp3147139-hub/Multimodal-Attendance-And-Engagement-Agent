import sys
from pathlib import Path

# Add project root to sys.path
PROJECT_ROOT = Path(__file__).resolve().parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from app import create_app
from database.seed import seed_database

if __name__ == "__main__":
    # Ensure database is seeded with sample credentials and demo session
    seed_database()
    app = create_app()
    print("\n========================================================")
    print(" Multimodal Attendance & Engagement Agent (v2.0) Active ")
    print(" Access URL: http://127.0.0.1:5000                     ")
    print(" Admin Login: admin@multimodal.ai | Pass: Admin@123     ")
    print(" Teacher Login: teacher@multimodal.ai | Pass: Teacher@123")
    print("========================================================\n")
    app.run(host="0.0.0.0", port=5000, debug=True)
