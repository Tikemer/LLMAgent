"""
依赖注入
提供 API 路由的依赖项
"""

from functools import lru_cache
from typing import Generator

from src.agent.orchestrator import AgentOrchestrator
from src.config.settings import Settings, get_settings
from src.llm.openai_client import OpenAIClient
from src.rag.document_loader import DocumentLoader
from src.rag.retriever import RAGRetriever
from src.rag.vector_store import VectorStore


@lru_cache()
def get_settings_cached() -> Settings:
    """
    获取缓存的配置对象
    
    Returns:
        Settings 实例
    """
    return get_settings()


def get_agent() -> AgentOrchestrator:
    """
    获取 Agent 协调器实例
    
    Returns:
        AgentOrchestrator 实例
    """
    settings = get_settings_cached()
    return AgentOrchestrator(settings)


def get_llm_client() -> OpenAIClient:
    """
    获取 LLM 客户端实例
    
    Returns:
        OpenAIClient 实例
    """
    settings = get_settings_cached()
    return OpenAIClient(settings)


def get_vector_store() -> VectorStore:
    """
    获取向量存储实例
    
    Returns:
        VectorStore 实例
    """
    settings = get_settings_cached()
    return VectorStore(settings)


def get_retriever() -> RAGRetriever:
    """
    获取检索器实例
    
    Returns:
        RAGRetriever 实例
    """
    settings = get_settings_cached()
    return RAGRetriever(settings)


def get_document_loader() -> DocumentLoader:
    """
    获取文档加载器实例
    
    Returns:
        DocumentLoader 实例
    """
    settings = get_settings_cached()
    return DocumentLoader(settings)
