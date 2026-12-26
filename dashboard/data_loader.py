import os
import pandas as pd

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_DIR = os.path.dirname(BASE_DIR)

def load_csv(filename: str, folder: str = "outputs") -> pd.DataFrame:
    file_path = os.path.join(PROJECT_DIR, folder, filename)
    if not os.path.exists(file_path):
        alt_path = os.path.join(PROJECT_DIR, filename)
        if os.path.exists(alt_path):
            file_path = alt_path
        else:
            return pd.DataFrame()
    try:
        return pd.read_csv(file_path)
    except Exception:
        return pd.DataFrame()