"""
配置管理模块
使用 pydantic-settings 管理应用配置
"""

from functools import lru_cache
from pathlib import Path
from typing import Optional

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """
    应用配置类
    
    从环境变量和 .env 文件加载配置
    """
    
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )
    
    # 应用配置
    app_name: str = Field(default="log-analysis-agent", description="应用名称")
    app_env: str = Field(default="development", description="运行环境")
    debug: bool = Field(default=False, description="调试模式")
    log_level: str = Field(default="INFO", description="日志级别")
    
    # API 服务配置
    api_host: str = Field(default="0.0.0.0", description="API 服务主机")
    api_port: int = Field(default=8000, description="API 服务端口")
    api_workers: int = Field(default=1, description="API 工作进程数")
    
    # OpenAI 配置
    openai_api_key: str = Field(default="", description="OpenAI API Key")
    openai_api_base: str = Field(
        default="https://api.openai.com/v1",
        description="OpenAI API 基础 URL"
    )
    openai_model: str = Field(
        default="gpt-4-turbo-preview",
        description="OpenAI 模型名称"
    )
    openai_embedding_model: str = Field(
        default="text-embedding-3-small",
        description="OpenAI 嵌入模型名称"
    )
    
    # Azure OpenAI 配置（可选）
    azure_openai_api_key: Optional[str] = Field(
        default=None,
        description="Azure OpenAI API Key"
    )
    azure_openai_endpoint: Optional[str] = Field(
        default=None,
        description="Azure OpenAI 端点"
    )
    azure_openai_deployment_name: Optional[str] = Field(
        default=None,
        description="Azure OpenAI 部署名称"
    )
    azure_openai_api_version: str = Field(
        default="2024-02-01",
        description="Azure OpenAI API 版本"
    )
    
    # 向量数据库配置
    vector_db_type: str = Field(default="chromadb", description="向量数据库类型")
    vector_db_path: Path = Field(
        default=Path("./data/chroma_db"),
        description="向量数据库路径"
    )
    vector_db_collection: str = Field(
        default="tickets",
        description="向量数据库集合名称"
    )
    
    # 嵌入模型配置
    embedding_model_name: str = Field(
        default="sentence-transformers/all-MiniLM-L6-v2",
        description="嵌入模型名称"
    )
    embedding_device: str = Field(default="cpu", description="嵌入模型设备")
    
    # Redis 配置
    redis_url: str = Field(
        default="redis://localhost:6379/0",
        description="Redis 连接 URL"
    )
    redis_enabled: bool = Field(default=False, description="是否启用 Redis")
    
    # Token 限制配置
    max_tokens_per_request: int = Field(
        default=4000,
        description="单次请求最大 Token 数"
    )
    max_tokens_per_day: int = Field(
        default=1000000,
        description="每日最大 Token 数"
    )
    token_cache_ttl: int = Field(
        default=3600,
        description="Token 缓存 TTL（秒）"
    )
    
    # RAG 检索配置
    retrieval_top_k: int = Field(default=5, description="检索返回结果数量")
    retrieval_min_score: float = Field(
        default=0.7,
        description="检索最小相似度阈值"
    )
    retrieval_max_context_length: int = Field(
        default=3000,
        description="检索最大上下文长度"
    )
    
    # Agent 配置
    agent_max_iterations: int = Field(
        default=10,
        description="Agent 最大迭代次数"
    )
    agent_timeout_seconds: int = Field(
        default=300,
        description="Agent 超时时间（秒）"
    )
    
    # 监控配置
    prometheus_enabled: bool = Field(
        default=True,
        description="是否启用 Prometheus"
    )
    prometheus_port: int = Field(
        default=9090,
        description="Prometheus 端口"
    )
    
    # 数据路径配置
    sample_logs_path: Path = Field(
        default=Path("./data/sample_logs"),
        description="示例日志路径"
    )
    historical_tickets_path: Path = Field(
        default=Path("./data/historical_tickets"),
        description="历史工单路径"
    )
    
    @field_validator("log_level")
    @classmethod
    def validate_log_level(cls, v: str) -> str:
        """
        验证日志级别
        
        Args:
            v: 日志级别字符串
            
        Returns:
            验证后的日志级别
            
        Raises:
            ValueError: 日志级别无效
        """
        valid_levels = ["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"]
        if v.upper() not in valid_levels:
            raise ValueError(f"无效的日志级别: {v}")
        return v.upper()
    
    @property
    def is_production(self) -> bool:
        """
        判断是否为生产环境
        
        Returns:
            是否为生产环境
        """
        return self.app_env.lower() == "production"
    
    @property
    def is_development(self) -> bool:
        """
        判断是否为开发环境
        
        Returns:
            是否为开发环境
        """
        return self.app_env.lower() == "development"
    
    def ensure_directories(self) -> None:
        """
        确保必要的目录存在
        """
        self.vector_db_path.mkdir(parents=True, exist_ok=True)
        self.sample_logs_path.mkdir(parents=True, exist_ok=True)
        self.historical_tickets_path.mkdir(parents=True, exist_ok=True)


@lru_cache()
def get_settings() -> Settings:
    """
    获取配置单例
    
    Returns:
        Settings 实例
    """
    settings = Settings()
    settings.ensure_directories()
    return settings
