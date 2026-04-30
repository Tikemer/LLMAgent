"""
应用入口
FastAPI 应用主程序
"""

import sys
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from loguru import logger

from src import __version__
from src.api.routes import router as api_router
from src.config.settings import get_settings


def setup_logging() -> None:
    """
    配置日志系统
    """
    # 移除默认处理器
    logger.remove()
    
    # 添加控制台处理器
    logger.add(
        sys.stdout,
        format="<green>{time:YYYY-MM-DD HH:mm:ss}</green> | <level>{level: <8}</level> | <cyan>{name}</cyan>:<cyan>{function}</cyan>:<cyan>{line}</cyan> - <level>{message}</level>",
        level="INFO",
        colorize=True,
    )
    
    # 添加文件处理器
    log_path = Path("logs")
    log_path.mkdir(exist_ok=True)
    
    logger.add(
        log_path / "app_{time:YYYY-MM-DD}.log",
        rotation="00:00",
        retention="7 days",
        level="DEBUG",
        encoding="utf-8",
    )


@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    应用生命周期管理
    
    Args:
        app: FastAPI 应用实例
    """
    # 启动时执行
    setup_logging()
    logger.info(f"启动日志分析 Agent 服务，版本: {__version__}")
    
    # 加载配置
    settings = get_settings()
    logger.info(f"运行环境: {settings.app_env}")
    
    # 初始化向量数据库
    from src.rag.document_loader import DocumentLoader, create_sample_tickets
    
    document_loader = DocumentLoader(settings)
    
    # 如果向量数据库为空，加载示例数据
    if document_loader.get_loaded_count() == 0:
        logger.info("向量数据库为空，加载示例数据...")
        sample_tickets = create_sample_tickets()
        document_loader.load_from_dict_list(sample_tickets)
    
    yield
    
    # 关闭时执行
    logger.info("关闭日志分析 Agent 服务")


def create_app() -> FastAPI:
    """
    创建 FastAPI 应用实例
    
    Returns:
        FastAPI 应用实例
    """
    settings = get_settings()
    
    app = FastAPI(
        title="日志分析 Agent API",
        description="基于 LLM 的日志分析 Agent 系统，用于辅助排查线上故障",
        version=__version__,
        docs_url="/docs",
        redoc_url="/redoc",
        lifespan=lifespan,
    )
    
    # 配置 CORS
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    
    # 注册路由
    app.include_router(api_router, prefix="/api/v1")
    
    # 根路径
    @app.get("/")
    async def root():
        return {
            "name": "日志分析 Agent API",
            "version": __version__,
            "docs": "/docs",
        }
    
    return app


# 创建应用实例
app = create_app()


def main() -> None:
    """
    应用主入口
    """
    import uvicorn
    
    settings = get_settings()
    
    uvicorn.run(
        "src.main:app",
        host=settings.api_host,
        port=settings.api_port,
        workers=settings.api_workers,
        reload=settings.is_development,
    )


if __name__ == "__main__":
    main()
