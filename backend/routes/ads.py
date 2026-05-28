import os
from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import StreamingResponse

from services import ad_service
from routes.videos import _parse_range, _range_stream, _file_iterator

router = APIRouter(prefix="/api/ads", tags=["ads"])


@router.get("")
def get_ads():
    """获取广告列表"""
    return ad_service.list_ads()


@router.get("/{ad_id}/stream")
def stream_ad(ad_id: str, request: Request):
    """流式传输广告视频"""
    filepath = ad_service.get_ad_path(ad_id)
    if filepath is None or not os.path.exists(filepath):
        raise HTTPException(status_code=404, detail="广告未找到")

    file_size = os.path.getsize(filepath)
    mime_type = ad_service.get_ad_mimetype(filepath)

    range_header = request.headers.get("range")
    if range_header:
        start, end = _parse_range(range_header, file_size)
        return _range_stream(filepath, mime_type, file_size, start, end)

    return StreamingResponse(
        _file_iterator(filepath),
        media_type=mime_type,
        headers={"Content-Length": str(file_size)},
    )
