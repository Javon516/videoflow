import os
from fastapi import APIRouter, Body, HTTPException, Request, UploadFile, File
from fastapi.responses import StreamingResponse, Response

from services import video_service

router = APIRouter(prefix="/api/videos", tags=["videos"])


@router.post("/upload")
async def upload_video(file: UploadFile = File(...)):
    """上传视频文件"""
    if not file.filename:
        raise HTTPException(status_code=400, detail="文件名不能为空")
    try:
        result = await video_service.save_uploaded_video(file)
        return result
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get("")
def get_videos():
    """获取视频列表"""
    return video_service.list_videos()


@router.get("/{video_id}/stream")
def stream_video(video_id: str, request: Request):
    """流式传输视频，支持 Range 请求供播放器拖动"""
    filepath = video_service.get_video_path(video_id)
    if filepath is None or not os.path.exists(filepath):
        raise HTTPException(status_code=404, detail="视频未找到")

    file_size = os.path.getsize(filepath)
    mime_type = video_service.get_video_mimetype(filepath)

    range_header = request.headers.get("range")
    if range_header:
        start, end = _parse_range(range_header, file_size)
        return _range_stream(filepath, mime_type, file_size, start, end)

    return StreamingResponse(
        _file_iterator(filepath),
        media_type=mime_type,
        headers={"Content-Length": str(file_size)},
    )


@router.get("/{video_id}/frame")
def get_frame(video_id: str, t: float = 0):
    """截取指定秒数的一帧画面"""
    if t < 0:
        raise HTTPException(status_code=400, detail="时间参数不能为负数")
    jpeg_bytes = video_service.extract_frame(video_id, t)
    if jpeg_bytes is None:
        raise HTTPException(status_code=404, detail="帧截取失败")
    return Response(content=jpeg_bytes, media_type="image/jpeg")


@router.get("/{video_id}/thumbnail")
def get_thumbnail(video_id: str):
    """获取视频缩略图"""
    thumb_path = video_service.get_thumbnail_path(video_id)
    if thumb_path is None or not os.path.exists(thumb_path):
        raise HTTPException(status_code=404, detail="缩略图不可用")
    with open(thumb_path, "rb") as f:
        return Response(content=f.read(), media_type="image/jpeg")


# ── 批量截帧 ───────────────────────────────────────────

@router.post("/{video_id}/frames/extract")
def extract_frames(video_id: str, body: dict = Body(...)):
    """批量截取视频帧"""
    filepath = video_service.get_video_path(video_id)
    if filepath is None:
        raise HTTPException(status_code=404, detail="视频未找到")

    interval_mode = body.get("interval_mode", "seconds")
    interval_value = float(body.get("interval_value", 5))
    max_frames = int(body.get("max_frames", 500))

    if interval_mode not in ("seconds", "frames"):
        raise HTTPException(status_code=400, detail="interval_mode 必须是 seconds 或 frames")
    if interval_value <= 0:
        raise HTTPException(status_code=400, detail="interval_value 必须大于 0")
    if max_frames < 1 or max_frames > 2000:
        raise HTTPException(status_code=400, detail="max_frames 范围 1-2000")

    try:
        return video_service.extract_frames_batch(video_id, interval_mode, interval_value, max_frames)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/{video_id}/frames")
def list_frames(video_id: str):
    """列出已提取的帧"""
    if video_service.get_video_path(video_id) is None:
        raise HTTPException(status_code=404, detail="视频未找到")
    return video_service.list_extracted_frames(video_id)


@router.get("/{video_id}/frames/{frame_filename}")
def serve_frame_file(video_id: str, frame_filename: str):
    """返回单帧 JPEG"""
    fpath = video_service.get_frame_file_path(video_id, frame_filename)
    if fpath is None:
        raise HTTPException(status_code=404, detail="帧文件不存在")
    with open(fpath, "rb") as f:
        return Response(content=f.read(), media_type="image/jpeg")


@router.post("/{video_id}/frames/download")
def download_frames_zip(video_id: str, body: dict = Body(...)):
    """打包选中帧为 ZIP 下载"""
    filenames = body.get("filenames", [])
    if not filenames:
        raise HTTPException(status_code=400, detail="未指定帧文件名")
    zip_bytes = video_service.create_frames_zip(video_id, filenames)
    if zip_bytes is None:
        raise HTTPException(status_code=404, detail="未找到任何帧文件")
    return Response(
        content=zip_bytes,
        media_type="application/zip",
        headers={"Content-Disposition": f'attachment; filename="frames_{video_id}.zip"'},
    )


@router.delete("/{video_id}/frames")
def delete_frames(video_id: str):
    """删除已提取的帧"""
    ok = video_service.delete_frames(video_id)
    return {"deleted": ok}


@router.delete("/{video_id}")
def delete_video(video_id: str):
    """删除视频"""
    ok = video_service.delete_video(video_id)
    if not ok:
        raise HTTPException(status_code=404, detail="视频未找到")
    return {"deleted": True}


def _parse_range(range_header: str, file_size: int) -> tuple[int, int]:
    unit, _, ranges = range_header.partition("=")
    if unit != "bytes":
        return 0, file_size - 1
    start_str, _, end_str = ranges.partition("-")
    start = int(start_str) if start_str else 0
    end = int(end_str) if end_str else file_size - 1
    return max(0, start), min(end, file_size - 1)


def _range_stream(path: str, mime: str, file_size: int, start: int, end: int):
    content_length = end - start + 1

    def chunk_reader():
        with open(path, "rb") as f:
            f.seek(start)
            remaining = content_length
            while remaining > 0:
                chunk_size = min(64 * 1024, remaining)
                data = f.read(chunk_size)
                if not data:
                    break
                remaining -= len(data)
                yield data

    return StreamingResponse(
        chunk_reader(),
        status_code=206,
        media_type=mime,
        headers={
            "Content-Range": f"bytes {start}-{end}/{file_size}",
            "Accept-Ranges": "bytes",
            "Content-Length": str(content_length),
        },
    )


def _file_iterator(path: str, chunk_size: int = 64 * 1024):
    with open(path, "rb") as f:
        while True:
            data = f.read(chunk_size)
            if not data:
                break
            yield data
