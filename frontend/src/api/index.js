import axios from "axios";

const api = axios.create({ baseURL: "/api" });

export function fetchVideos() {
  return api.get("/videos").then((r) => r.data);
}

export function fetchAds() {
  return api.get("/ads").then((r) => r.data);
}

export function uploadVideo(file, onProgress) {
  const formData = new FormData();
  formData.append("file", file);
  return api.post("/videos/upload", formData, {
    headers: { "Content-Type": "multipart/form-data" },
    onUploadProgress: (e) => {
      if (e.total && onProgress) {
        onProgress(Math.round((e.loaded * 100) / e.total));
      }
    },
  }).then((r) => r.data);
}

export function getVideoStreamUrl(videoId) {
  return `/api/videos/${videoId}/stream`;
}

export function getAdStreamUrl(adId) {
  return `/api/ads/${adId}/stream`;
}

export function getFrameUrl(videoId, time) {
  return `/api/videos/${videoId}/frame?t=${time}`;
}

export function extractFrames(videoId, intervalMode, intervalValue, maxFrames = 500) {
  return api.post(`/videos/${videoId}/frames/extract`, {
    interval_mode: intervalMode,
    interval_value: intervalValue,
    max_frames: maxFrames,
  }).then((r) => r.data);
}

export function fetchFrames(videoId) {
  return api.get(`/videos/${videoId}/frames`).then((r) => r.data);
}

export function getFrameFileUrl(videoId, frameFilename) {
  return `/api/videos/${videoId}/frames/${frameFilename}`;
}

export function deleteVideo(videoId) {
  return api.delete(`/videos/${videoId}`).then((r) => r.data);
}

export function downloadFramesZip(videoId, filenames) {
  return api.post(`/videos/${videoId}/frames/download`, { filenames }, {
    responseType: "blob",
  }).then((r) => r.data);
}
