import os
import io
import json
import shutil
import zipfile
import cv2
import uuid
import mimetypes
from pathlib import Path
from typing import Optional

from fastapi import UploadFile

from config import VIDEOS_DIR, SUPPORTED_FORMATS

FRAMES_DIR = os.path.join(VIDEOS_DIR, ".frames")


def list_videos() -> list[dict]:
    """扫描视频目录，返回所有支持的视频元信息"""
    videos = []
    if not os.path.isdir(VIDEOS_DIR):
        return videos

    for filename in sorted(os.listdir(VIDEOS_DIR)):
        ext = Path(filename).suffix.lower()
        if ext not in SUPPORTED_FORMATS:
            continue

        filepath = os.path.join(VIDEOS_DIR, filename)
        if not os.path.isfile(filepath):
            continue

        video_id = str(uuid.uuid5(uuid.NAMESPACE_URL, filename))
        duration = _get_duration(filepath)
        thumbnail = None
        if duration and duration > 0:
            thumb_filename = f"{video_id}.jpg"
            thumb_path = os.path.join(VIDEOS_DIR, ".thumbnails", thumb_filename)
            if not os.path.exists(thumb_path):
                _extract_and_save_thumbnail(filepath, thumb_path, duration)
            if os.path.exists(thumb_path):
                thumbnail = f"/api/videos/{video_id}/thumbnail"

        videos.append({
            "id": video_id,
            "filename": filename,
            "duration": duration,
            "thumbnail": thumbnail,
        })
    return videos


def get_video_path(video_id: str) -> Optional[str]:
    """根据 video_id 反查文件路径"""
    if not os.path.isdir(VIDEOS_DIR):
        return None
    for filename in os.listdir(VIDEOS_DIR):
        sid = str(uuid.uuid5(uuid.NAMESPACE_URL, filename))
        if sid == video_id:
            return os.path.join(VIDEOS_DIR, filename)
    return None


def get_video_mimetype(filepath: str) -> str:
    mime, _ = mimetypes.guess_type(filepath)
    return mime or "video/mp4"


def get_thumbnail_path(video_id: str) -> Optional[str]:
    thumb_dir = os.path.join(VIDEOS_DIR, ".thumbnails")
    thumb_path = os.path.join(thumb_dir, f"{video_id}.jpg")
    if os.path.exists(thumb_path):
        return thumb_path
    return None


def extract_frame(video_id: str, time_sec: float) -> Optional[bytes]:
    """在指定时间点截取一帧，返回 JPEG 字节"""
    filepath = get_video_path(video_id)
    if filepath is None:
        return None

    cap = cv2.VideoCapture(filepath)
    if not cap.isOpened():
        return None

    cap.set(cv2.CAP_PROP_POS_MSEC, time_sec * 1000)
    ret, frame = cap.read()
    cap.release()

    if not ret:
        return None

    _, buf = cv2.imencode(".jpg", frame, [cv2.IMWRITE_JPEG_QUALITY, 85])
    return buf.tobytes()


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


def _extract_and_save_thumbnail(filepath: str, thumb_path: str, duration: float) -> None:
    """在视频 1/3 处截取缩略图"""
    os.makedirs(os.path.dirname(thumb_path), exist_ok=True)
    t = duration / 3.0
    cap = cv2.VideoCapture(filepath)
    if not cap.isOpened():
        return
    cap.set(cv2.CAP_PROP_POS_MSEC, t * 1000)
    ret, frame = cap.read()
    cap.release()
    if ret:
        _, jpg = cv2.imencode(".jpg", frame, [cv2.IMWRITE_JPEG_QUALITY, 85])
        with open(thumb_path, "wb") as fh:
            fh.write(jpg.tobytes())


async def save_uploaded_video(file: UploadFile) -> dict:
    """保存上传的视频，自动生成缩略图，返回视频元信息"""
    ext = Path(file.filename).suffix.lower()
    if ext not in SUPPORTED_FORMATS:
        raise ValueError(f"不支持的格式：{ext}，支持 {', '.join(SUPPORTED_FORMATS)}")

    os.makedirs(VIDEOS_DIR, exist_ok=True)

    safe_name = _safe_filename(file.filename)
    filepath = os.path.join(VIDEOS_DIR, safe_name)
    with open(filepath, "wb") as f:
        shutil.copyfileobj(file.file, f)

    video_id = str(uuid.uuid5(uuid.NAMESPACE_URL, safe_name))
    duration = _get_duration(filepath)

    thumbnail = None
    if duration and duration > 0:
        thumb_dir = os.path.join(VIDEOS_DIR, ".thumbnails")
        os.makedirs(thumb_dir, exist_ok=True)
        thumb_path = os.path.join(thumb_dir, f"{video_id}.jpg")
        _extract_and_save_thumbnail(filepath, thumb_path, duration)
        if os.path.exists(thumb_path):
            thumbnail = f"/api/videos/{video_id}/thumbnail"

    return {
        "id": video_id,
        "filename": safe_name,
        "duration": duration,
        "thumbnail": thumbnail,
    }


def _safe_filename(filename: str) -> str:
    """生成安全的文件名，处理重名"""
    base = Path(filename).stem
    ext = Path(filename).suffix.lower()
    safe_base = "".join(c for c in base if c.isalnum() or c in "._- ()[]（）")
    if not safe_base:
        safe_base = "video"
    candidate = safe_base + ext
    counter = 1
    while os.path.exists(os.path.join(VIDEOS_DIR, candidate)):
        candidate = f"{safe_base}_{counter}{ext}"
        counter += 1
    return candidate


# ── 批量截帧 ───────────────────────────────────────────

def get_frames_dir(video_id: str) -> str:
    return os.path.join(FRAMES_DIR, video_id)


def list_extracted_frames(video_id: str) -> list[dict]:
    frames_dir = get_frames_dir(video_id)
    if not os.path.isdir(frames_dir):
        return []
    frames = []
    for fname in sorted(os.listdir(frames_dir)):
        if not fname.lower().endswith(".jpg"):
            continue
        fpath = os.path.join(frames_dir, fname)
        if not os.path.isfile(fpath):
            continue
        time_sec = _parse_time_from_filename(fname)
        frames.append({
            "filename": fname,
            "time_sec": time_sec,
            "url": f"/api/videos/{video_id}/frames/{fname}",
        })
    return frames


def extract_frames_batch(
    video_id: str,
    interval_mode: str,
    interval_value: float,
    max_frames: int = 500,
) -> dict:
    filepath = get_video_path(video_id)
    if filepath is None:
        raise ValueError("视频未找到")

    cap = cv2.VideoCapture(filepath)
    if not cap.isOpened():
        raise ValueError("无法打开视频")

    fps = cap.get(cv2.CAP_PROP_FPS)
    total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    if fps <= 0 or total_frames <= 0:
        cap.release()
        raise ValueError("视频 FPS 或帧数异常")

    if interval_mode == "seconds":
        step_frames = max(1, int(interval_value * fps))
    elif interval_mode == "frames":
        step_frames = max(1, int(interval_value))
    else:
        cap.release()
        raise ValueError("interval_mode 必须是 seconds 或 frames")

    # 生成待截取的帧索引列表
    indices = list(range(0, total_frames, step_frames))
    if len(indices) > max_frames:
        indices = indices[:max_frames]

    frames_dir = get_frames_dir(video_id)
    shutil.rmtree(frames_dir, ignore_errors=True)
    os.makedirs(frames_dir, exist_ok=True)

    # 顺序读取每一帧，按步长筛选，避免 CAP_PROP_POS_MSEC 跳帧不可靠
    extracted = []
    cursor = 0  # indices 列表中的位置
    frame_idx = 0

    while frame_idx < total_frames and cursor < len(indices):
        ret, frame = cap.read()
        if not ret:
            break

        if frame_idx == indices[cursor]:
            time_sec = round(frame_idx / fps, 2)
            fname = f"image_{cursor + 1:02d}.jpg"
            outpath = os.path.join(frames_dir, fname)
            _, jpg = cv2.imencode(".jpg", frame, [cv2.IMWRITE_JPEG_QUALITY, 85])
            with open(outpath, "wb") as fh:
                fh.write(jpg.tobytes())
            extracted.append({
                "filename": fname,
                "time_sec": time_sec,
                "url": f"/api/videos/{video_id}/frames/{fname}",
            })
            cursor += 1

        frame_idx += 1

    cap.release()
    return {
        "video_id": video_id,
        "fps": round(fps, 2),
        "total_frames": total_frames,
        "total_extracted": len(extracted),
        "frames": extracted,
    }


def get_frame_file_path(video_id: str, frame_filename: str) -> Optional[str]:
    fpath = os.path.join(get_frames_dir(video_id), frame_filename)
    if os.path.isfile(fpath):
        return fpath
    return None


def create_frames_zip(video_id: str, filenames: list[str]) -> Optional[bytes]:
    frames_dir = get_frames_dir(video_id)
    if not os.path.isdir(frames_dir):
        return None
    buf = io.BytesIO()
    added = 0
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
        for fname in filenames:
            fpath = os.path.join(frames_dir, fname)
            if os.path.isfile(fpath):
                zf.write(fpath, fname)
                added += 1
    if added == 0:
        return None
    return buf.getvalue()


def delete_frames(video_id: str) -> bool:
    frames_dir = get_frames_dir(video_id)
    if os.path.isdir(frames_dir):
        shutil.rmtree(frames_dir)
        return True
    return False


def delete_video(video_id: str) -> bool:
    """删除视频文件及其缩略图、已提取的帧"""
    filepath = get_video_path(video_id)
    if filepath is None:
        return False

    os.remove(filepath)

    thumb_path = get_thumbnail_path(video_id)
    if thumb_path and os.path.exists(thumb_path):
        os.remove(thumb_path)

    frames_dir = get_frames_dir(video_id)
    if os.path.isdir(frames_dir):
        shutil.rmtree(frames_dir)

    return True


def _parse_time_from_filename(fname: str) -> Optional[float]:
    stem = Path(fname).stem
    parts = stem.split("_")
    if len(parts) >= 3:
        try:
            return float(parts[-1])
        except ValueError:
            pass
    return None
