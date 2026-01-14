# 提供 fastapi接口
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
import uvicorn
from setting import settings, ENV
from app.core.handlers import register_exception_handlers
from app.api.generateApi import router as generate_router
import logging

logger = logging.getLogger(__name__)
# 主应用程序
app = FastAPI(
    title="LingGuang",
    description="LingGuang AI",
    version="0.1.0",
)

register_exception_handlers(app)

app.include_router(generate_router)

# CORS 中间件配置
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
    expose_headers=["X-Request-ID", "X-Process-Time"]
)

@app.get("/health")
def health():
    print("Lingguang AI Health check")
    return {"status": "ok"}

if __name__ == "__main__":
    uvicorn.run(
        "main:app",
        host="localhost",
        port=8125,
        reload=False,  # 开发模式下启用热重载
        log_level="info"
    )