# VideoFlow - 视频截帧工作站

基于 Vue 3 + FastAPI 的视频管理工具，支持上传、播放、广告插片、批量截帧与打包下载。

## 功能决策记录

### 视频库

- **删除视频**：卡片右上角悬停出现 X 按钮，点击后展开内联确认条（"确认删除？[确认][取消]"），不使用浏览器弹窗。确认后直接删除视频文件、缩略图及已提取帧。
- **时长标签位置**：视频时长显示在卡片**左上角**。

### 广告插片

- **倒计时**：使用广告视频的**真实时长**倒计时，不再硬编码 5 秒。后端 `ad_service.py` 通过 OpenCV 读取广告视频 duration 并返回到 `/api/ads`。
- **广告静音**：广告视频 `muted` 自动播放，主视频通过"先静音启动再取消静音"绕过浏览器 autoplay 限制。

### 批量截帧

- **帧文件命名**：`image_01.jpg`、`image_02.jpg`... 从 01 开始递增。
- **帧列表展示**：每帧下方显示 `第1张 · 0:05.0`（序号 + 时间码）。
- **选择与打包**：支持全选/取消全选、逐帧勾选，选中后下载 ZIP。勾选框因 `.cell-overlay` 遮挡问题已修复（添加 `pointer-events: none`）。
- **最大帧数**：默认 500 帧上限，可在面板中调整。

### 播放器

- **音量控制**：使用浏览器原生 `controls`，保留横放音量滑块。
- **HUD 元素**：四角金色装饰线、顶部时码和 REC 指示灯。

## 项目结构

```
videoflow/
├── backend/
│   ├── main.py              # FastAPI 入口
│   ├── config.py            # 路径与格式配置
│   ├── routes/
│   │   ├── videos.py        # 视频上传/删除/流/截帧/ZIP
│   │   └── ads.py           # 广告列表/流
│   └── services/
│       ├── video_service.py # 视频业务逻辑
│       └── ad_service.py    # 广告业务逻辑
├── frontend/
│   ├── index.html
│   ├── vite.config.js
│   └── src/
│       ├── main.js          # Vue Router 入口
│       ├── App.vue          # 全局布局/主题
│       ├── api/index.js     # API 封装
│       └── components/
│           ├── VideoList.vue   # 视频库页
│           └── VideoPlayer.vue # 播放器页
└── data/
    ├── videos/              # 视频文件存储
    │   ├── .thumbnails/     # 缩略图缓存
    │   └── .frames/         # 提取的帧
    └── ads/                 # 广告视频
```

## API 端点

| 方法     | 路径                                        | 说明             |
| -------- | ------------------------------------------- | ---------------- |
| `GET`    | `/api/videos`                               | 视频列表         |
| `POST`   | `/api/videos/upload`                        | 上传视频         |
| `DELETE` | `/api/videos/{id}`                          | 删除视频         |
| `GET`    | `/api/videos/{id}/stream`                   | 视频流           |
| `GET`    | `/api/videos/{id}/frame?t=`                 | 单帧截取         |
| `GET`    | `/api/videos/{id}/thumbnail`                | 缩略图           |
| `POST`   | `/api/videos/{id}/frames/extract`           | 批量截帧         |
| `GET`    | `/api/videos/{id}/frames`                   | 帧列表           |
| `GET`    | `/api/videos/{id}/frames/{filename}`        | 单帧文件         |
| `POST`   | `/api/videos/{id}/frames/download`          | 打包 ZIP         |
| `DELETE` | `/api/videos/{id}/frames`                   | 清除帧           |
| `GET`    | `/api/ads`                                  | 广告列表（含时长）|
| `GET`    | `/api/ads/{id}/stream`                      | 广告视频流       |

## 环境要求

- **Python** >= 3.10
- **Node.js** >= 18
- **npm** >= 9

## 安装与启动

### 1. 克隆项目

```bash
git clone <your-repo-url>
cd videoflow
```

### 2. 后端

```bash
cd backend

# 创建虚拟环境（推荐）
python -m venv venv

# 激活虚拟环境
# Windows:
venv\Scripts\activate
# macOS / Linux:
source venv/bin/activate

# 安装依赖
pip install -r requirements.txt

# 启动服务（默认 http://localhost:8000）
uvicorn main:app --reload
```

依赖说明：
| 包 | 用途 |
|---|---|
| `fastapi` | Web 框架 |
| `uvicorn` | ASGI 服务器 |
| `python-multipart` | 处理文件上传 |
| `opencv-python` | 视频解码与帧提取 |

### 3. 前端

```bash
cd frontend

# 安装依赖
npm install

# 启动开发服务器（默认 http://localhost:5173）
npm run dev
```

Vite 开发服务器会自动代理 `/api` 请求到后端 `http://localhost:8000`。

### 4. 准备数据

在 `data/` 目录下放入视频和广告文件：

```
data/
├── videos/        # 主视频（.mp4 / .avi / .mkv / .mov / .webm）
└── ads/           # 广告视频（同样格式，可选）
```

首次启动会自动创建 `data/videos/.thumbnails/` 和 `data/videos/.frames/` 缓存目录。

## 构建部署

```bash
# 构建前端静态文件
cd frontend
npm run build    # 输出到 frontend/dist/

# 生产环境启动后端（可直接托管 dist）
cd backend
uvicorn main:app --host 0.0.0.0 --port 8000
```

## 设计主题

暗色霓虹金风格（`--bg-deep: #050510`），金色/琥珀色为主色调，搭配 DM Serif Display + Noto Sans SC 字体，扫描线 + 噪声纹理叠加。
