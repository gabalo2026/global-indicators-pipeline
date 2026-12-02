import os
import time


def ensure_directory_exists(path: str) -> None:
    os.makedirs(path, exist_ok=True)

def file_exists(file: str) -> bool:
    return os.path.exists(file)

def get_folder_path(base_path, source, dataset_name, batch_id):
    return os.path.join(base_path, source, dataset_name, f"ingest_date={batch_id}")

def get_silver_path(base_path, table, batch_id):
    return os.path.join(base_path, table, f"ingest_date={batch_id}")

def is_file_fresh(path: str, max_age_hours: float) -> bool:
    """True if the file exists and was modified within max_age_hours."""
    if not file_exists(path):
        return False

    age_hours = (time.time() - os.path.getmtime(path)) / 3600
    return age_hours <= max_age_hours
