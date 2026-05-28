import os
import uuid
import mimetypes
from pathlib import Path
from typing import Optional

import cv2

from config import ADS_DIR, SUPPORTED_FORMATS


def list_ads() -> list[dict]:
    """扫描广告目录，返回所有支持的广告视频"""
    ads = []
    if not os.path.isdir(ADS_DIR):
        return ads

    for filename in sorted(os.listdir(ADS_DIR)):
        ext = Path(filename).suffix.lower()
        if ext not in SUPPORTED_FORMATS:
            continue

        filepath = os.path.join(ADS_DIR, filename)
        if not os.path.isfile(filepath):
            continue

        ad_id = str(uuid.uuid5(uuid.NAMESPACE_URL, filename))
        duration = _get_duration(filepath)
        ads.append({
            "id": ad_id,
            "filename": filename,
            "duration": duration,
        })
    return ads


def _get_duration(filepath: str) -> Optional[float]:
    cap = cv2.VideoCapture(filepath)
    if not cap.isOpened():
        return None
    fps = cap.get(cv2.CAP_PROP_FPS)
    frame_count = cap.get(cv2.CAP_PROP_FRAME_COUNT)
    cap.release()
    if fps and frame_count and fps > 0:
        return round(frame_count / fps, 1)
    return None


def get_ad_path(ad_id: str) -> Optional[str]:
    """根据 ad_id 反查文件路径"""
    if not os.path.isdir(ADS_DIR):
        return None
    for filename in os.listdir(ADS_DIR):
        sid = str(uuid.uuid5(uuid.NAMESPACE_URL, filename))
        if sid == ad_id:
            return os.path.join(ADS_DIR, filename)
    return None


def get_ad_mimetype(filepath: str) -> str:
    mime, _ = mimetypes.guess_type(filepath)
    return mime or "video/mp4"
