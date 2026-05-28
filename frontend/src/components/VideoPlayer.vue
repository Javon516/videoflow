<template>
  <div class="player-page">
    <router-link to="/" class="back-link">
      <span class="back-arrow">&larr;</span>
      <span>返回视频库</span>
    </router-link>

    <div v-if="loading" class="state-box">
      <span class="state-icon state-icon--spin">&#9670;</span>
      <p>正在加载播放器&hellip;</p>
    </div>

    <template v-else>
      <!-- 广告状态条 -->
      <transition name="slide-down">
        <div v-if="phase === 'ad'" class="ad-banner">
          <div class="ad-left">
            <span class="ad-dot"></span>
            <span class="ad-tag">广告</span>
          </div>
          <span class="ad-skip">
            <template v-if="adSkippable">即将结束&hellip;</template>
            <template v-else>剩余 {{ adCountdown }} 秒</template>
          </span>
        </div>
      </transition>

      <!-- 视频区域 -->
      <div class="cinema-box">
        <div class="cinema-matte"></div>
        <div class="video-stage">
          <video
            v-if="phase === 'ad' && adVideo"
            ref="adVideoRef"
            :src="getAdStreamUrl(adVideo.id)"
            class="video-player"
            autoplay
            muted
            @ended="onAdEnded"
            @timeupdate="onAdTimeUpdate"
          ></video>

          <video
            v-show="phase === 'main'"
            ref="mainVideoRef"
            :src="getVideoStreamUrl(videoId)"
            class="video-player"
            controls
            @timeupdate="onMainTimeUpdate"
            @canplay="onMainReady"
          ></video>

          <!-- HUD top bar -->
          <div class="hud-top">
            <span class="hud-timecode">00:00:00:00</span>
            <span class="hud-rec" v-if="phase === 'main'">&#9670; REC</span>
          </div>

          <!-- HUD corner accents -->
          <div class="hud-corner hud-corner--tl"></div>
          <div class="hud-corner hud-corner--tr"></div>
          <div class="hud-corner hud-corner--bl"></div>
          <div class="hud-corner hud-corner--br"></div>
        </div>
        <div class="cinema-matte"></div>
      </div>

      <!-- 影片信息 -->
      <div class="player-meta">
        <div class="meta-left">
          <h1 class="meta-title">{{ currentLabel }}</h1>
          <span class="meta-waveform">
            <span v-for="i in 20" :key="i" class="wf-bar" :style="{ height: (20 + Math.random() * 80) + '%', animationDelay: i * 0.1 + 's' }"></span>
          </span>
        </div>
        <div class="player-actions">
          <button class="action-btn action-btn--primary" @click="captureFrame" :disabled="capturing || phase !== 'main'">
            <span class="action-icon">&#9674;</span>
            <span>{{ capturing ? '截取中...' : '截取当前帧' }}</span>
          </button>
          <button
            class="action-btn action-btn--secondary"
            :class="{ 'is-open': showBatchPanel }"
            @click="toggleBatchPanel"
            :disabled="phase !== 'main'"
          >
            <span class="action-icon">&#9783;</span>
            <span>批量截帧</span>
          </button>
        </div>
      </div>

      <!-- 截帧预览 -->
      <transition name="frame-reveal">
        <div v-if="capturedFrameUrl" class="frame-result">
          <div class="frame-strip">
            <img :src="capturedFrameUrl" alt="截取的视频帧" />
          </div>
          <div class="frame-meta">
            <div class="frame-label">
              <span class="frame-dot">&#9670;</span>
              <span>已截取帧</span>
            </div>
            <div class="frame-right">
              <span class="frame-time">{{ capturedTime }}</span>
              <button class="frame-dismiss" @click="capturedFrameUrl = null">关闭</button>
            </div>
          </div>
        </div>
      </transition>

      <!-- 批量截帧面板 -->
      <transition name="panel-expand">
        <div v-if="showBatchPanel" class="batch-panel">
          <!-- 设置区 -->
          <div class="batch-settings">
            <div class="batch-header">
              <span class="batch-title">批量截帧</span>
              <span class="batch-desc">按固定帧间隔从视频中提取帧序列</span>
            </div>

            <div class="batch-controls">
              <div class="batch-input-row">
                <label class="input-label">
                  间隔帧数
                  <input
                    v-model.number="batchInterval"
                    type="number"
                    class="batch-input"
                    min="1"
                    step="1"
                  />
                </label>

                <label class="input-label">
                  最大帧数
                  <input
                    v-model.number="batchMaxFrames"
                    type="number"
                    class="batch-input batch-input--small"
                    min="1"
                    max="2000"
                    step="10"
                  />
                </label>
              </div>

              <button
                class="action-btn action-btn--secondary action-btn--primary"
                @click="startBatchExtract"
                :disabled="batchExtracting"
              >
                <span class="action-icon">&#9670;</span>
                <span>{{ batchExtracting ? '截取中...' : '开始截取' }}</span>
              </button>
            </div>
          </div>

          <!-- 进度 -->
          <transition name="slide-down">
            <div v-if="batchExtracting" class="batch-progress-bar">
              <span class="progress-hint">正在处理帧序列&hellip;</span>
              <div class="progress-track">
                <div class="progress-fill progress-fill--indeterminate"></div>
              </div>
            </div>
          </transition>

          <!-- 结果区 -->
          <transition name="frame-reveal">
            <div v-if="batchFrames.length > 0 && !batchExtracting" class="batch-results">
              <!-- 选择工具栏 -->
              <div class="selection-bar">
                <div class="selection-info">
                  <span class="selection-count">
                    <span class="count-num">{{ batchFrames.length }}</span> 帧已截取
                  </span>
                  <span v-if="selectedCount > 0" class="selection-picked">
                    已选 <span class="count-num">{{ selectedCount }}</span> 帧
                  </span>
                </div>
                <div class="selection-actions">
                  <button class="sel-btn" @click="selectAll" v-if="selectedCount < batchFrames.length">
                    全选
                  </button>
                  <button class="sel-btn" @click="deselectAll" v-else>取消全选</button>
                  <button
                    class="action-btn action-btn--secondary action-btn--primary action-btn--small"
                    :disabled="selectedCount === 0"
                    @click="downloadSelected"
                  >
                    下载 ZIP
                  </button>
                </div>
              </div>

              <!-- 帧网格 -->
              <div class="frame-grid">
                <div
                  v-for="(f, idx) in batchFrames"
                  :key="f.filename"
                  class="frame-cell"
                  :class="{ selected: isSelected(f.filename) }"
                >
                  <div class="cell-thumb" @click.stop="openPreview(idx)">
                    <img
                      :src="getFrameFileUrl(videoId, f.filename)"
                      :alt="f.filename"
                      loading="lazy"
                    />
                    <div class="cell-check" @click.stop="toggleSelection(f.filename)">
                      <span v-if="isSelected(f.filename)" class="check-mark">&#10003;</span>
                    </div>
                    <div class="cell-overlay"></div>
                  </div>
                  <span class="cell-time">第{{ idx + 1 }}张 &middot; {{ fmtTime(f.time_sec) }}</span>
                </div>
              </div>
            </div>
          </transition>

          <!-- 清空按钮 -->
          <div v-if="batchFrames.length > 0 && !batchExtracting" class="batch-footer">
            <button class="frame-dismiss" @click="clearBatchFrames">清除全部帧</button>
          </div>
        </div>
      </transition>
    </template>

    <!-- 帧预览弹窗 -->
    <transition name="preview-fade">
      <div v-if="previewIndex >= 0" class="preview-overlay" @click.self="closePreview" @keydown.self="onPreviewKeydown">
        <div class="preview-modal">
          <div class="preview-topbar">
            <div class="preview-info">
              <span class="preview-dot">&#9670;</span>
              <span class="preview-label">帧预览</span>
              <span class="preview-timecode">{{ previewFrame ? fmtTime(previewFrame.time_sec) : '' }}</span>
              <span class="preview-counter">{{ previewIndex + 1 }} / {{ batchFrames.length }}</span>
            </div>
            <div class="preview-hint">← → 切换 · Esc 关闭</div>
            <button class="preview-close" @click="closePreview">&times;</button>
          </div>
          <div class="preview-stage">
            <button class="preview-arrow preview-arrow--left" @click="prevPreview" :disabled="previewIndex <= 0">&lsaquo;</button>
            <div class="preview-image-wrap">
              <img
                v-if="previewFrame"
                :src="getFrameFileUrl(videoId, previewFrame.filename)"
                :alt="previewFrame.filename"
                class="preview-image"
              />
            </div>
            <button class="preview-arrow preview-arrow--right" @click="nextPreview" :disabled="previewIndex >= batchFrames.length - 1">&rsaquo;</button>
          </div>
          <div class="preview-bottombar">
            <span class="preview-filename">{{ previewFrame ? previewFrame.filename : '' }}</span>
            <button v-if="previewFrame" class="preview-download" @click="downloadPreviewFrame">下载此帧</button>
          </div>
        </div>
      </div>
    </transition>
  </div>
</template>

<script setup>
import { ref, computed, onMounted, onUnmounted } from "vue";
import {
  fetchAds,
  getAdStreamUrl,
  getVideoStreamUrl,
  getFrameUrl,
  extractFrames,
  getFrameFileUrl,
  downloadFramesZip,
} from "../api/index.js";

const props = defineProps({ videoId: String });

// ── 播放器状态 ──
const loading = ref(true);
const phase = ref("ad");
const adVideo = ref(null);
const adVideoRef = ref(null);
const mainVideoRef = ref(null);
const adSkippable = ref(false);
const adCountdown = ref(0);
const adDuration = ref(0);
const capturedFrameUrl = ref(null);
const capturedTime = ref("");
const capturing = ref(false);

// ── 批量截帧状态 ──
const showBatchPanel = ref(false);
const batchInterval = ref(5);
const batchMaxFrames = ref(500);
const batchExtracting = ref(false);
const batchFrames = ref([]);
const selectedFilenames = ref([]);

const selectedCount = computed(() => selectedFilenames.value.length);

// ── 帧预览状态 ──
const previewIndex = ref(-1);
const previewFrame = computed(() => {
  if (previewIndex.value < 0 || previewIndex.value >= batchFrames.value.length) return null;
  return batchFrames.value[previewIndex.value];
});

const currentLabel = computed(() => {
  if (phase.value === "ad" && adVideo.value)
    return `广告：${adVideo.value.filename}`;
  return `播放中`;
});

// ── 播放器逻辑 ──
onMounted(async () => {
  window.addEventListener('keydown', onPreviewKeydown);
  try {
    const ads = await fetchAds();
    if (ads.length > 0) {
      const pick = ads[Math.floor(Math.random() * ads.length)];
      adVideo.value = pick;
      adDuration.value = pick.duration || 0;
      adCountdown.value = Math.ceil(pick.duration || 5);
    } else {
      startMainVideo();
    }
  } catch {
    startMainVideo();
  } finally {
    loading.value = false;
  }
});

onUnmounted(() => {
  window.removeEventListener('keydown', onPreviewKeydown);
});

function onAdTimeUpdate() {
  if (!adSkippable.value && adVideoRef.value) {
    const dur = adDuration.value || adVideoRef.value.duration || 5;
    const remaining = Math.ceil(dur - adVideoRef.value.currentTime);
    adCountdown.value = Math.max(0, remaining);
    if (remaining <= 0) {
      adSkippable.value = true;
    }
  }
}

function startMainVideo() {
  phase.value = "main";
  const video = mainVideoRef.value;
  if (!video) return;
  video.muted = true;
  video.play().then(() => {
    video.muted = false;
  }).catch(() => {});
}

function onAdEnded() {
  startMainVideo();
}

function onMainReady() {
  if (phase.value === "main") {
    const video = mainVideoRef.value;
    if (!video) return;
    video.muted = true;
    video.play().then(() => {
      video.muted = false;
    }).catch(() => {});
  }
}

function onMainTimeUpdate() {}

async function captureFrame() {
  if (capturing.value) return;
  const videoEl = mainVideoRef.value;
  if (!videoEl) return;
  capturing.value = true;
  try {
    const t = videoEl.currentTime;
    const url = getFrameUrl(props.videoId, t);
    capturedFrameUrl.value = url;
    capturedTime.value = `${t.toFixed(1)} 秒`;
  } finally {
    capturing.value = false;
  }
}

// ── 批量截帧逻辑 ──
function toggleBatchPanel() {
  showBatchPanel.value = !showBatchPanel.value;
}

async function startBatchExtract() {
  if (batchExtracting.value) return;
  batchExtracting.value = true;
  batchFrames.value = [];
  selectedFilenames.value = [];
  try {
    const result = await extractFrames(
      props.videoId,
      "frames",
      batchInterval.value,
      batchMaxFrames.value
    );
    batchFrames.value = result.frames || [];
  } catch (e) {
    alert("截取失败：" + (e.response?.data?.detail || e.message));
  } finally {
    batchExtracting.value = false;
  }
}

function isSelected(filename) {
  return selectedFilenames.value.includes(filename);
}

function toggleSelection(filename) {
  const idx = selectedFilenames.value.indexOf(filename);
  if (idx >= 0) {
    selectedFilenames.value = selectedFilenames.value.filter((f) => f !== filename);
  } else {
    selectedFilenames.value = [...selectedFilenames.value, filename];
  }
}

function selectAll() {
  selectedFilenames.value = batchFrames.value.map((f) => f.filename);
}

function deselectAll() {
  selectedFilenames.value = [];
}

async function downloadSelected() {
  if (selectedFilenames.value.length === 0) return;
  try {
    const blob = await downloadFramesZip(props.videoId, selectedFilenames.value);
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `frames_${props.videoId}.zip`;
    document.body.appendChild(a);
    a.click();
    document.body.removeChild(a);
    URL.revokeObjectURL(url);
  } catch (e) {
    alert("下载失败：" + (e.response?.data?.detail || e.message));
  }
}

function openPreview(idx) {
  previewIndex.value = idx;
}

function closePreview() {
  previewIndex.value = -1;
}

function prevPreview() {
  if (previewIndex.value > 0) previewIndex.value--;
}

function nextPreview() {
  if (previewIndex.value < batchFrames.value.length - 1) previewIndex.value++;
}

function onPreviewKeydown(e) {
  if (e.key === 'Escape') closePreview();
  if (e.key === 'ArrowLeft') prevPreview();
  if (e.key === 'ArrowRight') nextPreview();
}

function downloadPreviewFrame() {
  if (!previewFrame.value) return;
  const url = getFrameFileUrl(props.videoId, previewFrame.value.filename);
  const a = document.createElement('a');
  a.href = url;
  a.download = previewFrame.value.filename;
  document.body.appendChild(a);
  a.click();
  document.body.removeChild(a);
}

function clearBatchFrames() {
  batchFrames.value = [];
  selectedFilenames.value = [];
}

function frameIndex(filename) {
  const m = filename.match(/image_(\d+)/);
  return m ? parseInt(m[1], 10) : '?';
}

function fmtTime(sec) {
  if (sec == null) return "--:--";
  const m = Math.floor(sec / 60);
  const s = sec % 60;
  return `${m}:${s.toFixed(1).padStart(4, "0")}`;
}
</script>

<style scoped>
.player-page {
  max-width: 1000px;
  margin: 0 auto;
}

/* ---- back link ---- */
.back-link {
  display: inline-flex;
  align-items: center;
  gap: 8px;
  margin-bottom: 24px;
  color: var(--text-muted);
  text-decoration: none;
  font-size: 0.85rem;
  transition: color var(--transition-smooth);
}

.back-link:hover { color: var(--accent-gold); text-shadow: 0 0 8px rgba(212, 168, 83, 0.2); }

.back-arrow {
  font-family: var(--font-display);
  font-size: 1rem;
  transition: transform 0.2s ease;
}

.back-link:hover .back-arrow { transform: translateX(-3px); }

/* ---- state ---- */
.state-box {
  padding: 120px 0;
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

/* ---- ad banner ---- */
.ad-banner {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 12px 20px;
  margin-bottom: 16px;
  background: var(--bg-elevated);
  border: 1px solid rgba(212, 168, 83, 0.25);
  border-radius: var(--radius);
  box-shadow: 0 0 12px rgba(212, 168, 83, 0.08);
}

.ad-left {
  display: flex;
  align-items: center;
  gap: 10px;
}

.ad-dot {
  width: 6px;
  height: 6px;
  border-radius: 50%;
  background: var(--accent-gold);
  box-shadow: 0 0 6px var(--accent-gold);
  animation: logo-pulse 1.5s ease-in-out infinite;
}

.ad-tag {
  font-size: 0.78rem;
  font-weight: 600;
  letter-spacing: 0.14em;
  color: var(--accent-gold);
  text-transform: uppercase;
  text-shadow: 0 0 6px rgba(212, 168, 83, 0.3);
}

.ad-skip {
  font-size: 0.78rem;
  color: var(--text-muted);
}

/* ---- cinema box ---- */
.cinema-box {
  position: relative;
  width: 100%;
}

.cinema-matte {
  height: 8px;
  background: var(--bg-deep);
  position: relative;
  z-index: 2;
}

.cinema-matte:first-child {
  border-bottom: 1px solid rgba(212, 168, 83, 0.1);
}

.cinema-matte:last-child {
  border-top: 1px solid rgba(212, 168, 83, 0.1);
}

.video-stage {
  position: relative;
  width: 100%;
  background: #000;
  border-left: 1px solid rgba(212, 168, 83, 0.15);
  border-right: 1px solid rgba(212, 168, 83, 0.15);
  overflow: hidden;
}

.video-player {
  width: 100%;
  display: block;
  max-height: 560px;
  background: #000;
}

/* ---- HUD elements ---- */
.hud-top {
  position: absolute;
  top: 10px;
  left: 16px;
  display: flex;
  align-items: center;
  gap: 14px;
  z-index: 3;
  pointer-events: none;
}

.hud-timecode {
  font-family: var(--font-mono);
  font-size: 0.7rem;
  color: var(--accent-gold);
  background: rgba(15, 15, 15, 0.8);
  padding: 3px 10px;
  border-radius: 2px;
  letter-spacing: 0.06em;
}

.hud-rec {
  font-size: 0.6rem;
  color: var(--accent-gold);
  letter-spacing: 0.1em;
  animation: logo-pulse 1.2s ease-in-out infinite;
  text-shadow: 0 0 6px rgba(212, 168, 83, 0.5);
}

/* HUD corners */
.hud-corner {
  position: absolute;
  z-index: 2;
  pointer-events: none;
  opacity: 0.4;
}

.hud-corner::before,
.hud-corner::after {
  content: "";
  position: absolute;
}

.hud-corner--tl { top: 6px; left: 6px; }
.hud-corner--tl::before { width: 16px; height: 1px; background: var(--accent-gold); top: 0; left: 0; }
.hud-corner--tl::after { width: 1px; height: 16px; background: var(--accent-gold); top: 0; left: 0; }

.hud-corner--tr { top: 6px; right: 6px; }
.hud-corner--tr::before { width: 16px; height: 1px; background: var(--accent-gold); top: 0; right: 0; }
.hud-corner--tr::after { width: 1px; height: 16px; background: var(--accent-gold); top: 0; right: 0; }

.hud-corner--bl { bottom: 6px; left: 6px; }
.hud-corner--bl::before { width: 16px; height: 1px; background: var(--accent-gold); bottom: 0; left: 0; }
.hud-corner--bl::after { width: 1px; height: 16px; background: var(--accent-gold); bottom: 0; left: 0; }

.hud-corner--br { bottom: 6px; right: 6px; }
.hud-corner--br::before { width: 16px; height: 1px; background: var(--accent-gold); bottom: 0; right: 0; }
.hud-corner--br::after { width: 1px; height: 16px; background: var(--accent-gold); bottom: 0; right: 0; }

/* ---- meta ---- */
.player-meta {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-top: 20px;
  gap: 20px;
}

.meta-left {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.meta-title {
  font-family: var(--font-display);
  font-size: 1.25rem;
  font-weight: 400;
  color: var(--text-primary);
}

.meta-waveform {
  display: flex;
  align-items: flex-end;
  gap: 1px;
  height: 18px;
  opacity: 0.25;
}

.wf-bar {
  width: 3px;
  background: var(--accent-gold);
  border-radius: 1px;
  animation: wave-breathe 1.5s ease-in-out infinite;
}

@keyframes wave-breathe {
  0%, 100% { opacity: 0.3; }
  50% { opacity: 0.8; }
}

.player-actions {
  display: flex;
  gap: 10px;
  flex-shrink: 0;
}

/* ---- action buttons ---- */
.action-btn {
  display: inline-flex;
  align-items: center;
  gap: 8px;
  padding: 11px 22px;
  background: transparent;
  border: 1px solid;
  border-radius: var(--radius);
  font-size: 0.84rem;
  font-family: var(--font-body);
  cursor: pointer;
  transition: background var(--transition-smooth), border-color var(--transition-smooth), box-shadow var(--transition-smooth), color var(--transition-smooth);
}

.action-btn--primary {
  color: var(--accent-gold);
  border-color: rgba(212, 168, 83, 0.3);
}

.action-btn--primary:hover:not(:disabled) {
  background: rgba(212, 168, 83, 0.08);
  border-color: var(--accent-gold);
  box-shadow: var(--shadow-gold);
}

.action-btn--secondary {
  color: var(--accent-gold);
  border-color: rgba(212, 168, 83, 0.25);
}

.action-btn--secondary:hover:not(:disabled) {
  background: rgba(212, 168, 83, 0.06);
  border-color: var(--accent-gold);
  box-shadow: var(--shadow-gold);
}

.action-btn--secondary.is-open {
  background: rgba(212, 168, 83, 0.08);
  border-color: var(--accent-gold);
  box-shadow: var(--shadow-gold);
}

.action-btn:disabled {
  opacity: 0.3;
  cursor: not-allowed;
}

.action-btn--primary {
  background: rgba(212, 168, 83, 0.08);
  border-color: var(--accent-gold);
}

.action-btn--primary:hover:not(:disabled) {
  background: rgba(212, 168, 83, 0.14);
}

.action-btn--small {
  padding: 8px 16px;
  font-size: 0.78rem;
}

.action-icon {
  font-size: 0.8rem;
}

/* ---- frame result ---- */
.frame-result {
  margin-top: 28px;
  background: var(--bg-elevated);
  border: 1px solid var(--border);
  border-radius: var(--radius);
  overflow: hidden;
}

.frame-strip {
  position: relative;
}

.frame-strip::before,
.frame-strip::after {
  content: "";
  position: absolute;
  left: 0;
  right: 0;
  height: 4px;
  z-index: 2;
  background: repeating-linear-gradient(
    90deg,
    transparent,
    transparent 6px,
    rgba(212, 168, 83, 0.2) 6px,
    rgba(212, 168, 83, 0.2) 8px
  );
}

.frame-strip::before { top: 0; }
.frame-strip::after { bottom: 0; }

.frame-strip img {
  width: 100%;
  display: block;
}

.frame-meta {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 16px 20px;
  border-top: 1px solid var(--border);
}

.frame-label {
  display: flex;
  align-items: center;
  gap: 8px;
  font-family: var(--font-display);
  font-size: 1rem;
}

.frame-dot {
  color: var(--accent-gold);
  font-size: 0.5rem;
}

.frame-right {
  display: flex;
  align-items: center;
  gap: 16px;
}

.frame-time {
  font-family: var(--font-mono);
  font-size: 0.8rem;
  color: var(--accent-gold);
}

.frame-dismiss {
  padding: 5px 14px;
  background: transparent;
  color: var(--text-muted);
  border: 1px solid var(--border);
  border-radius: var(--radius);
  font-size: 0.75rem;
  font-family: var(--font-body);
  cursor: pointer;
  transition: color var(--transition-smooth), border-color var(--transition-smooth);
}

.frame-dismiss:hover {
  color: var(--accent-gold);
  border-color: rgba(212, 168, 83, 0.25);
}

/* ── 批量截帧面板 ── */
.batch-panel {
  margin-top: 28px;
  background: var(--bg-elevated);
  border: 1px solid var(--border);
  border-radius: var(--radius);
  overflow: hidden;
}

.batch-settings {
  padding: 24px;
}

.batch-header {
  margin-bottom: 20px;
}

.batch-title {
  font-family: var(--font-display);
  font-size: 1.15rem;
  display: block;
  margin-bottom: 4px;
}

.batch-desc {
  font-size: 0.8rem;
  color: var(--text-muted);
}

.batch-controls {
  display: flex;
  flex-wrap: wrap;
  align-items: flex-end;
  gap: 16px;
}

/* input row */
.batch-input-row {
  display: flex;
  gap: 12px;
}

.input-label {
  font-size: 0.75rem;
  color: var(--text-muted);
  text-transform: uppercase;
  letter-spacing: 0.06em;
  display: flex;
  flex-direction: column;
  gap: 6px;
}

.batch-input {
  width: 100px;
  padding: 9px 12px;
  background: var(--bg-card);
  border: 1px solid var(--border);
  border-radius: var(--radius);
  color: var(--text-primary);
  font-family: var(--font-mono);
  font-size: 0.9rem;
  transition: border-color 0.2s, box-shadow 0.2s;
}

.batch-input:focus {
  outline: none;
  border-color: var(--accent-gold);
  box-shadow: 0 0 8px rgba(212, 168, 83, 0.12);
}

.batch-input--small {
  width: 80px;
}

/* indeterminate progress */
.batch-progress-bar {
  padding: 0 24px 20px;
}

.progress-hint {
  display: block;
  font-size: 0.78rem;
  color: var(--text-muted);
  margin-bottom: 10px;
}

.progress-track {
  height: 3px;
  background: rgba(255, 255, 255, 0.05);
  border-radius: 2px;
  overflow: hidden;
}

.progress-fill {
  height: 100%;
  background: linear-gradient(90deg, var(--accent-gold), var(--accent-gold), var(--accent-rosegold));
  border-radius: 2px;
  transition: width 0.3s ease;
}

.progress-fill--indeterminate {
  width: 40%;
  animation: progress-scan 1.6s ease-in-out infinite;
}

@keyframes progress-scan {
  0% { transform: translateX(-100%); }
  100% { transform: translateX(350%); }
}

/* ── 结果区 ── */
.batch-results {
  border-top: 1px solid var(--border);
}

.selection-bar {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 14px 24px;
  background: rgba(0, 0, 0, 0.2);
  border-bottom: 1px solid var(--border);
  position: sticky;
  top: 0;
  z-index: 10;
  gap: 16px;
  flex-wrap: wrap;
}

.selection-info {
  display: flex;
  align-items: baseline;
  gap: 16px;
}

.selection-count {
  font-size: 0.82rem;
  color: var(--text-secondary);
}

.selection-picked {
  font-size: 0.82rem;
  color: var(--accent-gold);
}

.count-num {
  font-family: var(--font-mono);
  font-weight: 500;
  color: var(--accent-gold);
}

.selection-actions {
  display: flex;
  align-items: center;
  gap: 10px;
}

.sel-btn {
  padding: 6px 14px;
  background: transparent;
  color: var(--text-muted);
  border: 1px solid var(--border);
  border-radius: var(--radius);
  font-size: 0.75rem;
  font-family: var(--font-body);
  cursor: pointer;
  transition: color 0.2s, border-color 0.2s;
}

.sel-btn:hover {
  color: var(--accent-gold);
  border-color: rgba(212, 168, 83, 0.2);
}

/* ── 帧网格 ── */
.frame-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(170px, 1fr));
  gap: 12px;
  padding: 20px 24px;
}

.frame-cell {
  cursor: pointer;
  border-radius: var(--radius);
  overflow: hidden;
  border: 2px solid transparent;
  transition: border-color 0.25s, box-shadow 0.25s, transform 0.25s;
  background: var(--bg-card);
}

.frame-cell:hover {
  border-color: rgba(212, 168, 83, 0.25);
  transform: translateY(-2px);
  box-shadow: var(--shadow-gold);
}

.frame-cell.selected {
  border-color: var(--accent-gold);
  box-shadow: var(--shadow-gold);
}

.cell-thumb {
  position: relative;
  aspect-ratio: 16 / 9;
  background: var(--bg-deep);
  overflow: hidden;
}

.cell-thumb img {
  width: 100%;
  height: 100%;
  object-fit: cover;
  transition: transform 0.35s ease, filter 0.35s ease;
}

.frame-cell:hover .cell-thumb img {
  transform: scale(1.03);
  filter: brightness(1.08);
}

.cell-overlay {
  position: absolute;
  inset: 0;
  background: radial-gradient(ellipse at center, transparent 40%, rgba(0,0,0,0.4));
  opacity: 0;
  transition: opacity 0.25s;
  pointer-events: none;
}

.frame-cell:hover .cell-overlay { opacity: 1; }

.cell-check {
  position: absolute;
  top: 8px;
  right: 8px;
  width: 22px;
  height: 22px;
  border-radius: 3px;
  border: 2px solid rgba(255, 255, 255, 0.2);
  background: rgba(15, 15, 15, 0.6);
  display: flex;
  align-items: center;
  justify-content: center;
  transition: background 0.2s, border-color 0.2s, box-shadow 0.2s;
}

.frame-cell.selected .cell-check {
  background: var(--accent-gold);
  border-color: var(--accent-gold);
  box-shadow: 0 0 8px rgba(212, 168, 83, 0.4);
}

.check-mark {
  font-size: 0.7rem;
  color: #fff;
  font-weight: 700;
  line-height: 1;
}

.cell-time {
  display: block;
  padding: 8px 10px;
  font-family: var(--font-mono);
  font-size: 0.72rem;
  color: var(--text-muted);
  text-align: center;
  border-top: 1px solid var(--border);
}

.frame-cell.selected .cell-time {
  color: var(--accent-gold);
}

/* footer */
.batch-footer {
  padding: 0 24px 20px;
}

/* ── transitions ── */
.slide-down-enter-active,
.slide-down-leave-active { transition: all 0.3s ease; }
.slide-down-enter-from,
.slide-down-leave-to { opacity: 0; transform: translateY(-8px); }

.frame-reveal-enter-active { transition: all 0.4s ease; }
.frame-reveal-leave-active { transition: all 0.2s ease; }
.frame-reveal-enter-from { opacity: 0; transform: translateY(16px); }
.frame-reveal-leave-to { opacity: 0; }

.panel-expand-enter-active { transition: all 0.35s ease; }
.panel-expand-leave-active { transition: all 0.2s ease; }
.panel-expand-enter-from { opacity: 0; transform: translateY(-12px); }
.panel-expand-leave-to { opacity: 0; }

/* ── 帧预览弹窗 ── */
.preview-overlay {
  position: fixed;
  inset: 0;
  z-index: 2000;
  background: rgba(15, 15, 15, 0.92);
  backdrop-filter: blur(12px);
  display: flex;
  align-items: center;
  justify-content: center;
}

.preview-modal {
  width: min(92vw, 1100px);
  background: var(--bg-elevated);
  border: 1px solid rgba(212, 168, 83, 0.15);
  border-radius: var(--radius-lg);
  overflow: hidden;
  box-shadow: 0 0 40px rgba(212, 168, 83, 0.12), 0 0 80px rgba(212, 168, 83, 0.06);
}

.preview-topbar {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 12px 20px;
  background: rgba(212, 168, 83, 0.03);
  border-bottom: 1px solid rgba(212, 168, 83, 0.08);
  gap: 16px;
}

.preview-info {
  display: flex;
  align-items: center;
  gap: 10px;
}

.preview-dot {
  color: var(--accent-gold);
  font-size: 0.45rem;
  animation: logo-pulse 2s ease-in-out infinite;
}

.preview-label {
  font-family: var(--font-display);
  font-size: 1.05rem;
}

.preview-timecode {
  font-family: var(--font-mono);
  font-size: 0.85rem;
  color: var(--accent-gold);
}

.preview-counter {
  font-family: var(--font-mono);
  font-size: 0.75rem;
  color: var(--text-secondary);
}

.preview-hint {
  font-size: 0.78rem;
  color: var(--text-secondary);
  font-family: var(--font-mono);
  letter-spacing: 0.04em;
}

.preview-close {
  width: 38px;
  height: 38px;
  background: transparent;
  border: 1px solid rgba(212, 168, 83, 0.4);
  border-radius: var(--radius);
  color: var(--accent-gold);
  font-size: 1.4rem;
  cursor: pointer;
  display: flex;
  align-items: center;
  justify-content: center;
  transition: background 0.2s, box-shadow 0.2s;
  flex-shrink: 0;
  line-height: 1;
}

.preview-close:hover {
  background: rgba(212, 168, 83, 0.1);
  box-shadow: 0 0 16px rgba(212, 168, 83, 0.3);
}

.preview-stage {
  display: flex;
  align-items: center;
  padding: 20px;
  gap: 16px;
}

.preview-image-wrap {
  flex: 1;
  display: flex;
  align-items: center;
  justify-content: center;
  min-height: 260px;
  background: #000;
  border: 1px solid rgba(212, 168, 83, 0.08);
  border-radius: var(--radius);
  overflow: hidden;
}

.preview-image {
  max-width: 100%;
  max-height: 62vh;
  object-fit: contain;
  display: block;
}

.preview-arrow {
  width: 48px;
  height: 48px;
  background: rgba(212, 168, 83, 0.04);
  border: 1px solid rgba(212, 168, 83, 0.2);
  border-radius: 50%;
  color: var(--accent-gold);
  font-size: 1.9rem;
  cursor: pointer;
  display: flex;
  align-items: center;
  justify-content: center;
  transition: background 0.2s, box-shadow 0.2s, opacity 0.2s;
  flex-shrink: 0;
  line-height: 1;
  padding: 0;
}

.preview-arrow:hover:not(:disabled) {
  background: rgba(212, 168, 83, 0.1);
  box-shadow: 0 0 16px rgba(212, 168, 83, 0.2);
}

.preview-arrow:disabled {
  opacity: 0.2;
  cursor: default;
}

.preview-bottombar {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 10px 20px;
  border-top: 1px solid rgba(212, 168, 83, 0.08);
  gap: 16px;
}

.preview-filename {
  font-family: var(--font-mono);
  font-size: 0.75rem;
  color: var(--text-secondary);
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.preview-download {
  padding: 5px 14px;
  background: transparent;
  border: 1px solid rgba(212, 168, 83, 0.25);
  border-radius: var(--radius);
  color: var(--accent-gold);
  font-size: 0.7rem;
  font-family: var(--font-body);
  cursor: pointer;
  transition: background 0.2s, box-shadow 0.2s;
  flex-shrink: 0;
}

.preview-download:hover {
  background: rgba(212, 168, 83, 0.06);
  box-shadow: 0 0 12px rgba(212, 168, 83, 0.15);
}

/* preview transition */
.preview-fade-enter-active { transition: opacity 0.25s ease; }
.preview-fade-leave-active { transition: opacity 0.15s ease; }
.preview-fade-enter-from,
.preview-fade-leave-to { opacity: 0; }
</style>
