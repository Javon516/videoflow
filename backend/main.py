from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from routes import videos, ads

app = FastAPI(title="VideoFlow")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(videos.router)
app.include_router(ads.router)


@app.get("/api/health")
def health():
    return {"status": "ok"}
