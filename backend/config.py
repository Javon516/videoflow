import os

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = os.path.join(BASE_DIR, "data")
VIDEOS_DIR = os.path.join(DATA_DIR, "videos")
ADS_DIR = os.path.join(DATA_DIR, "ads")

SUPPORTED_FORMATS = {".mp4", ".avi", ".mkv", ".mov", ".webm"}
