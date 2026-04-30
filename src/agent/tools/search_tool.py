"""
案例检索工具
Agent 用于检索相似历史案例的工具
"""

import time
from typing import Any, Dict, List, Optional

from loguru import logger

from src.config.settings import Settings
from src.rag.retriever import RAGRetriever, SearchResult


class SearchTool:
    """
    案例检索工具
    
    用于检索相似的历史故障案例
    """
    
    def __init__(self, settings: Optional[Settings] = None):
        """
        初始化检索工具
        
        Args:
            settings: 配置对象
        """
        self.settings = settings or Settings()
        self.retriever = RAGRetriever(self.settings)
    
    def run(
        self,
        query: str,
        top_k: int = 5,
        min_score: float = 0.0
    ) -> Dict[str, Any]:
        """
        执行相似案例检索
        
        Args:
            query: 查询文本
            top_k: 返回结果数量
            min_score: 最小相似度阈值
            
        Returns:
            检索结果字典
        """
        logger.info(f"开始检索相似案例: {query[:100]}...")
        start_time = time.time()
        
        try:
            # 执行检索
            results = self.retriever.search_similar(
                query=query,
                top_k=top_k,
                min_score=min_score
            )
            
            # 格式化结果
            output = {
                "success": True,
                "query": query,
                "total_results": len(results),
                "search_time_ms": (time.time() - start_time) * 1000,
                "results": [
                    self._format_result(result) for result in results
                ],
            }
            
            logger.info(f"检索完成，找到 {len(results)} 个相似案例")
            return output
            
        except Exception as e:
            logger.error(f"检索失败: {e}")
            return {
                "success": False,
                "error": str(e),
            }
    
    def search_by_error(
        self,
        error_type: str,
        module: Optional[str] = None,
        top_k: int = 5
    ) -> Dict[str, Any]:
        """
        按错误类型检索
        
        Args:
            error_type: 错误类型
            module: 模块名称（可选）
            top_k: 返回结果数量
            
        Returns:
            检索结果字典
        """
        query = f"错误类型: {error_type}"
        
        if module:
            query += f" 模块: {module}"
        
        return self.run(query, top_k=top_k)
    
    def search_by_keywords(
        self,
        keywords: List[str],
        top_k: int = 5
    ) -> Dict[str, Any]:
        """
        按关键词检索
        
        Args:
            keywords: 关键词列表
            top_k: 返回结果数量
            
        Returns:
            检索结果字典
        """
        query = " ".join(keywords)
        return self.run(query, top_k=top_k)
    
    def multi_query_search(
        self,
        queries: List[str],
        top_k: int = 5
    ) -> Dict[str, Any]:
        """
        多查询检索
        
        Args:
            queries: 查询列表
            top_k: 返回结果数量
            
        Returns:
            检索结果字典
        """
        logger.info(f"开始多查询检索，查询数: {len(queries)}")
        start_time = time.time()
        
        try:
            results = self.retriever.multi_query_search(queries, top_k=top_k)
            
            output = {
                "success": True,
                "queries": queries,
                "total_results": len(results),
                "search_time_ms": (time.time() - start_time) * 1000,
                "results": [
                    self._format_result(result) for result in results
                ],
            }
            
            return output
            
        except Exception as e:
            logger.error(f"多查询检索失败: {e}")
            return {
                "success": False,
                "error": str(e),
            }
    
    def _format_result(self, result: SearchResult) -> Dict[str, Any]:
        """
        格式化检索结果
        
        Args:
            result: 检索结果
            
        Returns:
            格式化后的字典
        """
        return {
            "ticket_id": result.ticket_id,
            "title": result.title,
            "description": result.description[:500],  # 限制长度
            "solution": result.solution,
            "similarity_score": round(result.similarity_score, 3),
            "root_cause": result.root_cause,
            "affected_module": result.affected_module,
            "error_type": result.error_type,
            "tags": result.tags,
        }
    
    def get_stats(self) -> Dict[str, Any]:
        """
        获取检索器统计信息
        
        Returns:
            统计信息字典
        """
        return self.retriever.get_stats()
