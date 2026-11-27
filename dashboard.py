"""
Multimodal Attendance & Engagement Agent - Streamlit Dashboard Entrypoint
Alias for streamlit_app.py to support both:
  - streamlit run dashboard.py
  - streamlit run streamlit_app.py
"""

import runpy
import os

if __name__ == "__main__":
    target = os.path.join(os.path.dirname(__file__), "streamlit_app.py")
    runpy.run_path(target, run_name="__main__")
