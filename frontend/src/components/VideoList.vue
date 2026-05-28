<template>
  <div class="video-list-page">
    <!-- Hero -->
    <div class="hero">
      <p class="hero-label">Video Frame Extraction Suite</p>
      <h1 class="hero-title">视频库</h1>
      <p class="hero-sub">拖拽文件到页面 · 在线播放 · 智能截帧</p>
      <div class="hero-actions">
        <label class="upload-trigger" :class="{ 'is-dragover': dragOver }">
          <input
            type="file"
            accept=".mp4,.avi,.mkv,.mov,.webm"
            class="file-input"
            @change="onFileSelect"
          />
          <span class="trigger-icon">&#10514;</span>
          <span class="trigger-text">上传视频</span>
        </label>
      </div>
      <div class="hero-line"></div>
    </div>

    <!-- 拖拽上传区 -->
    <transition name="drop-zone">
      <div
        v-if="dragOver"
        class="drag-overlay"
        @dragleave.prevent="onDragLeave"
        @dragover.prevent
        @drop.prevent="onDrop"
      >
        <div class="drag-target">
          <span class="drag-icon">&#9670;</span>
          <span>释放以添加视频</span>
        </div>
      </div>
    </transition>

    <!-- 上传进度 -->
    <transition name="slide-down">
      <div v-if="uploading" class="upload-progress">
        <div class="progress-header">
          <span class="progress-label">{{ uploadFileName }}</span>
          <span class="progress-pct">{{ uploadProgress }}%</span>
        </div>
        <div class="progress-track">
          <div class="progress-fill" :style="{ width: uploadProgress + '%' }"></div>
        </div>
      </div>
    </transition>

    <!-- 加载态 -->
    <div v-if="loading" class="state-box">
      <span class="state-icon state-icon--spin">&#9670;</span>
      <p>正在扫描视频目录&hellip;</p>
    </div>

    <!-- 空态 -->
    <div
      v-else-if="videos.length === 0 && !uploading"
      class="state-box empty-state"
      @dragover.prevent="onDragEnter"
      @dragleave.prevent="onDragLeave"
      @drop.prevent="onDrop"
    >
      <span class="state-icon">&#9673;</span>
      <p class="empty-title">还没有视频</p>
      <p class="empty-hint">拖拽文件到此处，或点击上方"上传视频"</p>
      <p class="empty-formats">支持 MP4 &middot; AVI &middot; MKV &middot; MOV &middot; WebM</p>
    </div>

    <!-- 视频卡片网格 -->
    <div v-else class="video-grid">
      <router-link
        v-for="(video, idx) in videos"
        :key="video.id"
        :to="`/play/${video.id}`"
        class="video-card"
        :style="{ animationDelay: idx * 0.06 + 's' }"
        @dragstart.prevent
      >
        <div class="card-thumb">
          <img
            v-if="video.thumbnail"
            :src="video.thumbnail"
            :alt="video.filename"
            loading="lazy"
          />
          <div v-else class="thumb-placeholder">
            <span class="ph-icon">&#9677;</span>
          </div>
          <div class="thumb-timecode" v-if="video.duration">{{ fmtDuration(video.duration) }}</div>
          <div class="card-overlay">
            <span class="overlay-play">&#9654;</span>
          </div>
          <div class="card-spine"></div>
          <button
            class="card-delete"
            :class="{ 'is-confirming': confirming === video.id }"
            :disabled="deleting === video.id"
            @click.prevent.stop="onDeleteClick($event, video)"
            :title="deleting === video.id ? '删除中...' : '删除视频'"
          >
            <span v-if="deleting === video.id" class="delete-spinner">&#9670;</span>
            <span v-else>&times;</span>
          </button>
          <transition name="confirm-pop">
            <div v-if="confirming === video.id" class="confirm-popover" @click.prevent.stop>
              <span class="confirm-text">确认删除？</span>
              <button class="confirm-btn confirm-btn--yes" @click.prevent.stop="onDeleteConfirm(video)">确认</button>
              <button class="confirm-btn confirm-btn--no" @click.prevent.stop="onDeleteCancel">取消</button>
            </div>
          </transition>
        </div>
        <div class="card-info">
          <span class="card-filename" :title="video.filename">{{ video.filename }}</span>
          <span class="card-format">{{ fmtFormat(video.filename) }}</span>
        </div>
      </router-link>
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted } from "vue";
import { useRouter } from "vue-router";
import { fetchVideos, uploadVideo, deleteVideo } from "../api/index.js";

const router = useRouter();
const videos = ref([]);
const loading = ref(true);
const dragOver = ref(false);
const uploading = ref(false);
const uploadFileName = ref("");
const uploadProgress = ref(0);
const deleting = ref(null);
const confirming = ref(null);
let dragCounter = 0;

onMounted(async () => {
  await refreshList();
});

async function refreshList() {
  try {
    videos.value = await fetchVideos();
  } finally {
    loading.value = false;
  }
}

function onDragEnter() {
  dragCounter++;
  dragOver.value = true;
}

function onDragLeave() {
  dragCounter--;
  if (dragCounter <= 0) {
    dragCounter = 0;
    dragOver.value = false;
  }
}

function onDrop(e) {
  dragOver.value = false;
  dragCounter = 0;
  const files = e.dataTransfer?.files;
  if (files?.length) handleFile(files[0]);
}

function onFileSelect(e) {
  const file = e.target.files?.[0];
  if (file) handleFile(file);
  e.target.value = "";
}

async function handleFile(file) {
  if (!file) return;
  const validExts = [".mp4", ".avi", ".mkv", ".mov", ".webm"];
  const ext = "." + file.name.split(".").pop().toLowerCase();
  if (!validExts.includes(ext)) {
    alert(`不支持的格式：${ext}`);
    return;
  }
  uploading.value = true;
  uploadFileName.value = file.name;
  uploadProgress.value = 0;
  try {
    const result = await uploadVideo(file, (pct) => {
      uploadProgress.value = pct;
    });
    await refreshList();
    router.push(`/play/${result.id}`);
  } catch (e) {
    alert("上传失败：" + (e.response?.data?.detail || e.message));
  } finally {
    uploading.value = false;
  }
}

function onDeleteClick(e, video) {
  e.preventDefault();
  e.stopPropagation();
  if (confirming.value === video.id) {
    confirming.value = null;
  } else {
    confirming.value = video.id;
  }
}

function onDeleteCancel() {
  confirming.value = null;
}

async function onDeleteConfirm(video) {
  confirming.value = null;
  deleting.value = video.id;
  try {
    await deleteVideo(video.id);
    await refreshList();
  } catch (err) {
    alert("删除失败：" + (err.response?.data?.detail || err.message));
  } finally {
    deleting.value = null;
  }
}

function fmtDuration(s) {
  if (!s) return "";
  const m = Math.floor(s / 60);
  const sec = Math.floor(s % 60);
  return `${String(m).padStart(2, "0")}:${String(sec).padStart(2, "0")}`;
}

function fmtFormat(filename) {
  const ext = filename.split(".").pop().toUpperCase();
  return ext || "";
}
</script>

<style scoped>
.video-list-page {
  max-width: 1100px;
  margin: 0 auto;
}

/* ---- hero ---- */
.hero {
  text-align: center;
  padding: 24px 0 32px;
  margin-bottom: 36px;
}

.hero-label {
  font-size: 0.6rem;
  color: var(--accent-gold);
  letter-spacing: 0.25em;
  text-transform: uppercase;
  margin-bottom: 10px;
  font-weight: 500;
}

.hero-title {
  font-family: var(--font-display);
  font-size: 2.8rem;
  font-weight: 700;
  letter-spacing: -0.04em;
  line-height: 1.15;
  margin-bottom: 8px;
  background: linear-gradient(
    90deg,
    var(--accent-gold) 0%,
    var(--accent-amber) 30%,
    var(--accent-rosegold) 60%,
    var(--accent-amber) 80%,
    var(--accent-gold) 100%
  );
  background-size: 200% auto;
  -webkit-background-clip: text;
  background-clip: text;
  -webkit-text-fill-color: transparent;
  animation: shimmer 5s linear infinite;
}

@keyframes shimmer {
  to { background-position: 200% center; }
}

.hero-sub {
  font-size: 0.88rem;
  color: var(--text-secondary);
  margin-bottom: 22px;
}

.hero-actions {
  display: flex;
  justify-content: center;
  margin-bottom: 22px;
}

.hero-line {
  width: 56px;
  height: 2px;
  margin: 0 auto;
  background: linear-gradient(90deg, var(--accent-gold), var(--accent-amber), var(--accent-rosegold));
}

/* ---- upload trigger ---- */
.upload-trigger {
  display: inline-flex;
  align-items: center;
  gap: 8px;
  padding: 12px 26px;
  background: transparent;
  border: 1px solid var(--accent-gold);
  border-radius: var(--radius);
  cursor: pointer;
  transition: background var(--transition-smooth), border-color var(--transition-smooth), box-shadow var(--transition-smooth);
  position: relative;
  overflow: hidden;
  box-shadow: 0 0 12px var(--accent-glow);
}

.upload-trigger::before {
  content: "";
  position: absolute;
  inset: 0;
  background: linear-gradient(135deg, rgba(212, 168, 83, 0.08), transparent 60%);
  opacity: 0;
  transition: opacity var(--transition-smooth);
}

.upload-trigger:hover::before,
.upload-trigger.is-dragover::before { opacity: 1; }

.upload-trigger:hover,
.upload-trigger.is-dragover {
  border-color: var(--accent-amber);
  box-shadow: 0 0 22px var(--accent-glow-strong), 0 0 40px rgba(212, 168, 83, 0.05);
}

.file-input {
  position: absolute;
  inset: 0;
  opacity: 0;
  cursor: pointer;
}

.trigger-icon {
  font-size: 1.05rem;
  color: var(--accent-gold);
  position: relative;
  z-index: 1;
}

.trigger-text {
  font-size: 0.85rem;
  color: var(--accent-gold);
  font-weight: 500;
  position: relative;
  z-index: 1;
}

/* ---- drag overlay ---- */
.drag-overlay {
  position: fixed;
  inset: 0;
  z-index: 500;
  background: rgba(15, 15, 15, 0.88);
  backdrop-filter: blur(8px);
  display: flex;
  align-items: center;
  justify-content: center;
}

.drag-target {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 16px;
  padding: 80px 120px;
  border: 2px dashed rgba(212, 168, 83, 0.3);
  border-radius: var(--radius-lg);
  background: rgba(212, 168, 83, 0.03);
  color: var(--accent-gold);
  font-size: 1.1rem;
}

.drag-icon {
  font-size: 2.4rem;
  animation: logo-pulse 2s ease-in-out infinite;
  color: var(--accent-gold);
}

/* ---- upload progress ---- */
.upload-progress {
  margin-bottom: 28px;
  padding: 18px 22px;
  background: var(--bg-elevated);
  border: 1px solid var(--border);
  border-radius: var(--radius);
}

.progress-header {
  display: flex;
  justify-content: space-between;
  margin-bottom: 10px;
}

.progress-label {
  font-size: 0.85rem;
  color: var(--text-primary);
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  max-width: 80%;
}

.progress-pct {
  font-family: var(--font-mono);
  font-size: 0.8rem;
  color: var(--accent-gold);
}

.progress-track {
  height: 3px;
  background: rgba(255, 255, 255, 0.05);
  border-radius: 2px;
  overflow: hidden;
}

.progress-fill {
  height: 100%;
  background: linear-gradient(90deg, var(--accent-gold), var(--accent-amber), var(--accent-rosegold));
  border-radius: 2px;
  transition: width 0.3s ease;
}

/* ---- states ---- */
.state-box {
  padding: 100px 0;
  text-align: center;
  color: var(--text-muted);
}

.state-icon {
  display: block;
  font-size: 2rem;
  margin-bottom: 16px;
  color: var(--accent-gold);
}

.state-icon--spin {
  animation: spin 2s linear infinite;
}

@keyframes spin {
  to { transform: rotate(360deg); }
}

.empty-title {
  font-family: var(--font-display);
  font-size: 1.4rem;
  color: var(--text-secondary);
  margin-bottom: 8px;
}

.empty-hint {
  font-size: 0.9rem;
  margin-bottom: 12px;
}

.empty-formats {
  font-size: 0.75rem;
  color: var(--text-muted);
  letter-spacing: 0.06em;
}

.empty-state {
  border: 1px dashed var(--border);
  border-radius: var(--radius-lg);
  cursor: pointer;
  transition: border-color var(--transition-smooth), background var(--transition-smooth);
}

.empty-state:hover {
  border-color: rgba(212, 168, 83, 0.15);
  background: rgba(212, 168, 83, 0.02);
}

/* ---- video grid ---- */
.video-grid {
  display: grid;
  grid-template-columns: repeat(2, 1fr);
  gap: 22px;
}

.video-card {
  text-decoration: none;
  color: inherit;
  background: var(--bg-card);
  border: 1px solid var(--border);
  border-radius: var(--radius);
  overflow: hidden;
  transition: border-color var(--transition-smooth), transform var(--transition-smooth), box-shadow var(--transition-smooth);
  animation: card-rise 0.5s ease both;
}

@keyframes card-rise {
  from { opacity: 0; transform: translateY(20px); }
  to { opacity: 1; transform: translateY(0); }
}

.video-card:hover {
  border-color: var(--accent-gold);
  transform: translateY(-5px);
  box-shadow: var(--shadow-elevated), var(--shadow-gold);
}

/* thumb */
.card-thumb {
  position: relative;
  aspect-ratio: 16 / 9;
  background: rgba(18, 16, 13, 0.5);
  overflow: hidden;
}

.card-thumb img {
  width: 100%;
  height: 100%;
  object-fit: cover;
  transition: transform 0.5s ease, filter 0.5s ease;
}

.video-card:hover .card-thumb img {
  transform: scale(1.04);
  filter: brightness(1.12) saturate(1.1);
}

.thumb-timecode {
  position: absolute;
  top: 8px;
  left: 10px;
  font-family: var(--font-mono);
  font-size: 0.65rem;
  color: var(--accent-gold);
  background: rgba(15, 15, 15, 0.85);
  padding: 4px 10px;
  border-radius: 3px;
  letter-spacing: 0.03em;
  z-index: 2;
  border: 1px solid rgba(212, 168, 83, 0.1);
}

.card-spine {
  position: absolute;
  left: 0;
  top: 0;
  bottom: 0;
  width: 2px;
  background: linear-gradient(180deg, transparent, var(--accent-gold), var(--accent-amber), transparent);
  opacity: 0;
  transition: opacity var(--transition-smooth);
}

.video-card:hover .card-spine { opacity: 1; }

.thumb-placeholder {
  width: 100%;
  height: 100%;
  display: flex;
  align-items: center;
  justify-content: center;
}

.ph-icon {
  font-size: 2.4rem;
  color: var(--text-muted);
  opacity: 0.15;
}

.card-overlay {
  position: absolute;
  inset: 0;
  display: flex;
  align-items: center;
  justify-content: center;
  background: radial-gradient(ellipse at center, rgba(0,0,0,0.65) 0%, rgba(0,0,0,0.25) 60%);
  opacity: 0;
  transition: opacity var(--transition-smooth);
}

.video-card:hover .card-overlay { opacity: 1; }

.overlay-play {
  font-size: 2.6rem;
  color: var(--accent-gold);
  filter: drop-shadow(0 0 12px rgba(212, 168, 83, 0.4));
  transition: transform 0.3s ease;
}

.video-card:hover .overlay-play { transform: scale(1.1); }

/* ---- delete button ---- */
.card-delete {
  position: absolute;
  top: 8px;
  right: 10px;
  z-index: 5;
  width: 28px;
  height: 28px;
  border-radius: var(--radius);
  border: 1px solid rgba(212, 168, 83, 0.2);
  background: rgba(15, 15, 15, 0.85);
  color: var(--accent-gold);
  font-size: 1.1rem;
  display: flex;
  align-items: center;
  justify-content: center;
  cursor: pointer;
  opacity: 0;
  transform: scale(0.85);
  transition: opacity var(--transition-smooth), transform var(--transition-smooth), background 0.2s, border-color 0.2s, box-shadow 0.2s;
  line-height: 1;
  padding: 0;
}

.video-card:hover .card-delete {
  opacity: 1;
  transform: scale(1);
}

.card-delete:hover:not(:disabled) {
  background: rgba(200, 60, 60, 0.15);
  border-color: rgba(220, 80, 80, 0.5);
  color: #e06060;
  box-shadow: 0 0 10px rgba(220, 80, 80, 0.2);
}

.card-delete:disabled {
  opacity: 0.6;
  cursor: not-allowed;
}

.delete-spinner {
  display: inline-block;
  animation: spin 1s linear infinite;
  font-size: 0.7rem;
}

.card-delete.is-confirming {
  opacity: 1;
  transform: scale(1);
  background: rgba(200, 60, 60, 0.2);
  border-color: rgba(220, 80, 80, 0.5);
  color: #e06060;
  box-shadow: 0 0 10px rgba(220, 80, 80, 0.25);
}

/* ---- confirm popover ---- */
.confirm-popover {
  position: absolute;
  top: 8px;
  right: 44px;
  z-index: 10;
  display: flex;
  align-items: center;
  gap: 6px;
  padding: 6px 10px;
  background: var(--bg-elevated);
  border: 1px solid rgba(220, 80, 80, 0.3);
  border-radius: var(--radius);
  box-shadow: 0 4px 20px rgba(0, 0, 0, 0.7);
  white-space: nowrap;
}

.confirm-text {
  font-size: 0.75rem;
  color: var(--text-secondary);
}

.confirm-btn {
  padding: 3px 10px;
  border-radius: 3px;
  font-size: 0.72rem;
  font-family: var(--font-body);
  cursor: pointer;
  border: 1px solid transparent;
  transition: background 0.15s, border-color 0.15s;
}

.confirm-btn--yes {
  background: rgba(200, 60, 60, 0.2);
  border-color: rgba(220, 80, 80, 0.35);
  color: #e06060;
}

.confirm-btn--yes:hover {
  background: rgba(200, 60, 60, 0.35);
}

.confirm-btn--no {
  background: transparent;
  border-color: var(--border);
  color: var(--text-muted);
}

.confirm-btn--no:hover {
  border-color: rgba(255, 255, 255, 0.15);
  color: var(--text-secondary);
}

/* confirm popover transition */
.confirm-pop-enter-active { transition: all 0.18s ease; }
.confirm-pop-leave-active { transition: all 0.12s ease; }
.confirm-pop-enter-from { opacity: 0; transform: translateX(6px); }
.confirm-pop-leave-to { opacity: 0; transform: translateX(6px); }

/* card info */
.card-info {
  padding: 14px 18px;
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 12px;
  border-top: 1px solid var(--border);
}

.card-filename {
  font-size: 0.88rem;
  font-weight: 500;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.card-format {
  font-family: var(--font-mono);
  font-size: 0.62rem;
  font-weight: 500;
  color: var(--accent-gold);
  background: rgba(212, 168, 83, 0.06);
  padding: 4px 10px;
  border-radius: 3px;
  border: 1px solid rgba(212, 168, 83, 0.12);
  flex-shrink: 0;
  letter-spacing: 0.03em;
}

/* ---- transitions ---- */
.drop-zone-enter-active,
.drop-zone-leave-active { transition: opacity 0.2s ease; }
.drop-zone-enter-from,
.drop-zone-leave-to { opacity: 0; }

.slide-down-enter-active,
.slide-down-leave-active { transition: all 0.3s ease; }
.slide-down-enter-from,
.slide-down-leave-to { opacity: 0; transform: translateY(-8px); }
</style>
