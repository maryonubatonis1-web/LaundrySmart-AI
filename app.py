"""
LaundrySmart AI — Entry Point
Allows running the application via `streamlit run app.py` or `streamlit run main.py`.
"""
import runpy
from pathlib import Path

if __name__ == "__main__":
    main_file = Path(__file__).resolve().parent / "main.py"
    runpy.run_path(str(main_file), run_name="__main__")
else:
    # When imported by streamlit execution
    main_file = Path(__file__).resolve().parent / "main.py"
    runpy.run_path(str(main_file), run_name="__main__")
