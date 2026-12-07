"""Entry point for Streamlit Community Cloud, whose default main file is streamlit_app.py at the repo root.

The app itself lives in app/streamlit_app.py; either path works as the main file.
"""
import runpy
from pathlib import Path

runpy.run_path(str(Path(__file__).resolve().parent / "app" / "streamlit_app.py"), run_name="__main__")
