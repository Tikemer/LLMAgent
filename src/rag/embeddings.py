"""
嵌入模型封装
提供文本向量化的统一接口
"""

from typing import List, Optional

from langchain_community.embeddings import HuggingFaceEmbeddings
from langchain_openai import OpenAIEmbeddings
from pydantic import BaseModel

from src.config.settings import Settings


class EmbeddingModel:
    """
    嵌入模型封装类
    
    提供统一的文本向量化接口，支持多种嵌入模型
    """
    
    def __init__(self, settings: Optional[Settings] = None):
        """
        初始化嵌入模型
        
        Args:
            settings: 配置对象
        """
        self.settings = settings or Settings()
        self._model = self._init_model()
    
    def _init_model(self):
        """
        初始化嵌入模型
        
        Returns:
            嵌入模型实例
        """
        # 优先使用 OpenAI 嵌入模型
        if self.settings.openai_api_key:
            return OpenAIEmbeddings(
                openai_api_key=self.settings.openai_api_key,
                model=self.settings.openai_embedding_model,
            )
        
        # 使用本地 HuggingFace 模型
        return HuggingFaceEmbeddings(
            model_name=self.settings.embedding_model_name,
            model_kwargs={"device": self.settings.embedding_device},
            encode_kwargs={"normalize_embeddings": True},
        )
    
    def embed_query(self, text: str) -> List[float]:
        """
        将查询文本转换为向量
        
        Args:
            text: 查询文本
            
        Returns:
            向量表示
        """
        return self._model.embed_query(text)
    
    def embed_documents(self, texts: List[str]) -> List[List[float]]:
        """
        将多个文档转换为向量
        
        Args:
            texts: 文档文本列表
            
        Returns:
            向量列表
        """
        return self._model.embed_documents(texts)
    
    async def aembed_query(self, text: str) -> List[float]:
        """
        异步将查询文本转换为向量
        
        Args:
            text: 查询文本
            
        Returns:
            向量表示
        """
        return await self._model.aembed_query(text)
    
    async def aembed_documents(self, texts: List[str]) -> List[List[float]]:
        """
        异步将多个文档转换为向量
        
        Args:
            texts: 文档文本列表
            
        Returns:
            向量列表
        """
        return await self._model.aembed_documents(texts)
    
    @property
    def dimension(self) -> int:
        """
        获取向量维度
        
        Returns:
            向量维度
        """
        # 常见模型的维度
        dimension_map = {
            "text-embedding-3-small": 1536,
            "text-embedding-3-large": 3072,
            "text-embedding-ada-002": 1536,
            "sentence-transformers/all-MiniLM-L6-v2": 384,
            "sentence-transformers/all-mpnet-base-v2": 768,
        }
        
        model_name = (
            self.settings.openai_embedding_model
            if self.settings.openai_api_key
            else self.settings.embedding_model_name
        )
        
        return dimension_map.get(model_name, 1536)


class EmbeddingResult(BaseModel):
    """
    嵌入结果模型
    """
    
    text: str
    embedding: List[float]
    model: str
    dimension: int
