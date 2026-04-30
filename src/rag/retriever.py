"""
RAG 检索器
提供相似案例检索功能
"""

from datetime import datetime
from typing import Any, Dict, List, Optional

from langchain.schema import Document
from pydantic import BaseModel
from loguru import logger

from src.config.settings import Settings
from src.rag.embeddings import EmbeddingModel
from src.rag.vector_store import VectorStore


class SearchResult(BaseModel):
    """
    检索结果模型
    """
    
    ticket_id: str
    title: str
    description: str
    solution: str
    similarity_score: float
    root_cause: Optional[str] = None
    affected_module: Optional[str] = None
    error_type: Optional[str] = None
    occurred_at: Optional[datetime] = None
    resolved_at: Optional[datetime] = None
    resolution_time_minutes: Optional[int] = None
    tags: List[str] = []
    
    class Config:
        json_encoders = {
            datetime: lambda v: v.isoformat() if v else None
        }


class RAGRetriever:
    """
    RAG 检索器
    
    提供相似案例检索功能，支持向量检索和混合检索
    """
    
    def __init__(
        self,
        settings: Optional[Settings] = None,
        vector_store: Optional[VectorStore] = None,
        embedding_model: Optional[EmbeddingModel] = None
    ):
        """
        初始化检索器
        
        Args:
            settings: 配置对象
            vector_store: 向量存储实例
            embedding_model: 嵌入模型实例
        """
        self.settings = settings or Settings()
        self.vector_store = vector_store or VectorStore(self.settings, embedding_model)
    
    def search_similar(
        self,
        query: str,
        top_k: int = 5,
        min_score: float = 0.0,
        filter: Optional[Dict[str, Any]] = None
    ) -> List[SearchResult]:
        """
        检索相似案例
        
        Args:
            query: 查询文本
            top_k: 返回结果数量
            min_score: 最小相似度阈值
            filter: 过滤条件
            
        Returns:
            相似案例列表
        """
        logger.info(f"开始检索相似案例，查询: {query[:100]}...")
        
        # 执行相似度搜索
        results = self.vector_store.similarity_search_with_score(
            query=query,
            k=top_k * 2,  # 多检索一些，用于过滤
            filter=filter
        )
        
        # 转换为 SearchResult 并过滤
        search_results = []
        for doc, score in results:
            # Chroma 返回的是距离，需要转换为相似度
            similarity = 1 - score  # 假设使用余弦距离
            
            if similarity < min_score:
                continue
            
            result = self._document_to_search_result(doc, similarity)
            search_results.append(result)
        
        # 按相似度排序并限制数量
        search_results.sort(key=lambda x: x.similarity_score, reverse=True)
        search_results = search_results[:top_k]
        
        logger.info(f"检索完成，找到 {len(search_results)} 个相似案例")
        return search_results
    
    def search_by_error_type(
        self,
        error_type: str,
        top_k: int = 5
    ) -> List[SearchResult]:
        """
        按错误类型检索
        
        Args:
            error_type: 错误类型
            top_k: 返回结果数量
            
        Returns:
            相似案例列表
        """
        return self.search_similar(
            query=f"错误类型: {error_type}",
            top_k=top_k,
            filter={"error_type": error_type}
        )
    
    def search_by_module(
        self,
        module: str,
        top_k: int = 5
    ) -> List[SearchResult]:
        """
        按模块检索
        
        Args:
            module: 模块名称
            top_k: 返回结果数量
            
        Returns:
            相似案例列表
        """
        return self.search_similar(
            query=f"模块: {module}",
            top_k=top_k,
            filter={"affected_module": module}
        )
    
    def hybrid_search(
        self,
        query: str,
        keywords: List[str],
        top_k: int = 5,
        keyword_weight: float = 0.3
    ) -> List[SearchResult]:
        """
        混合检索（向量 + 关键词）
        
        Args:
            query: 查询文本
            keywords: 关键词列表
            top_k: 返回结果数量
            keyword_weight: 关键词权重
            
        Returns:
            相似案例列表
        """
        # 向量检索
        vector_results = self.search_similar(query, top_k=top_k * 2)
        
        # 关键词匹配评分
        for result in vector_results:
            keyword_score = self._calculate_keyword_score(
                result.description + " " + result.solution,
                keywords
            )
            # 混合评分
            result.similarity_score = (
                (1 - keyword_weight) * result.similarity_score +
                keyword_weight * keyword_score
            )
        
        # 重新排序
        vector_results.sort(key=lambda x: x.similarity_score, reverse=True)
        return vector_results[:top_k]
    
    def multi_query_search(
        self,
        queries: List[str],
        top_k: int = 5
    ) -> List[SearchResult]:
        """
        多查询检索
        
        对多个查询分别检索，合并结果并去重
        
        Args:
            queries: 查询列表
            top_k: 返回结果数量
            
        Returns:
            相似案例列表
        """
        all_results: Dict[str, SearchResult] = {}
        
        for query in queries:
            results = self.search_similar(query, top_k=top_k)
            
            for result in results:
                if result.ticket_id in all_results:
                    # 保留更高的相似度
                    if result.similarity_score > all_results[result.ticket_id].similarity_score:
                        all_results[result.ticket_id] = result
                else:
                    all_results[result.ticket_id] = result
        
        # 排序并返回
        sorted_results = sorted(
            all_results.values(),
            key=lambda x: x.similarity_score,
            reverse=True
        )
        
        return sorted_results[:top_k]
    
    def _document_to_search_result(
        self,
        doc: Document,
        similarity: float
    ) -> SearchResult:
        """
        将文档转换为检索结果
        
        Args:
            doc: 文档对象
            similarity: 相似度分数
            
        Returns:
            检索结果
        """
        metadata = doc.metadata or {}
        
        return SearchResult(
            ticket_id=metadata.get("ticket_id", ""),
            title=metadata.get("title", ""),
            description=doc.page_content,
            solution=metadata.get("solution", ""),
            similarity_score=similarity,
            root_cause=metadata.get("root_cause"),
            affected_module=metadata.get("affected_module"),
            error_type=metadata.get("error_type"),
            occurred_at=self._parse_datetime(metadata.get("occurred_at")),
            resolved_at=self._parse_datetime(metadata.get("resolved_at")),
            resolution_time_minutes=metadata.get("resolution_time_minutes"),
            tags=metadata.get("tags", []),
        )
    
    def _parse_datetime(self, dt_str: Optional[str]) -> Optional[datetime]:
        """
        解析日期时间字符串
        
        Args:
            dt_str: 日期时间字符串
            
        Returns:
            datetime 对象
        """
        if not dt_str:
            return None
        
        try:
            return datetime.fromisoformat(dt_str.replace("Z", "+00:00"))
        except ValueError:
            return None
    
    def _calculate_keyword_score(
        self,
        text: str,
        keywords: List[str]
    ) -> float:
        """
        计算关键词匹配分数
        
        Args:
            text: 文本
            keywords: 关键词列表
            
        Returns:
            匹配分数（0-1）
        """
        if not keywords:
            return 0.0
        
        text_lower = text.lower()
        matches = sum(1 for kw in keywords if kw.lower() in text_lower)
        
        return matches / len(keywords)
    
    def get_stats(self) -> Dict[str, Any]:
        """
        获取检索器统计信息
        
        Returns:
            统计信息字典
        """
        return {
            "vector_store": self.vector_store.get_collection_stats(),
            "embedding_dimension": self.vector_store.embedding_model.dimension,
        }
