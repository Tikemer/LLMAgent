"""
向量数据库操作封装
提供向量存储和检索的统一接口
"""

from pathlib import Path
from typing import Any, Dict, List, Optional

from chromadb import Collection
from chromadb.config import Settings as ChromaSettings
from langchain_community.vectorstores import Chroma
from langchain.schema import Document
from loguru import logger

from src.config.settings import Settings
from src.rag.embeddings import EmbeddingModel


class VectorStore:
    """
    向量数据库操作封装类
    
    提供向量存储、检索、更新、删除等操作
    """
    
    def __init__(
        self,
        settings: Optional[Settings] = None,
        embedding_model: Optional[EmbeddingModel] = None
    ):
        """
        初始化向量存储
        
        Args:
            settings: 配置对象
            embedding_model: 嵌入模型实例
        """
        self.settings = settings or Settings()
        self.embedding_model = embedding_model or EmbeddingModel(self.settings)
        
        # 确保目录存在
        self.settings.vector_db_path.mkdir(parents=True, exist_ok=True)
        
        # 初始化向量存储
        self._vectorstore = self._init_vectorstore()
        self._collection_name = self.settings.vector_db_collection
    
    def _init_vectorstore(self) -> Chroma:
        """
        初始化 Chroma 向量存储
        
        Returns:
            Chroma 向量存储实例
        """
        return Chroma(
            persist_directory=str(self.settings.vector_db_path),
            embedding_function=self.embedding_model._model,
            collection_name=self.settings.vector_db_collection,
        )
    
    def add_documents(
        self,
        documents: List[Document],
        ids: Optional[List[str]] = None
    ) -> List[str]:
        """
        添加文档到向量存储
        
        Args:
            documents: 文档列表
            ids: 文档 ID 列表（可选）
            
        Returns:
            添加的文档 ID 列表
        """
        try:
            if ids:
                return self._vectorstore.add_documents(documents, ids=ids)
            return self._vectorstore.add_documents(documents)
        except Exception as e:
            logger.error(f"添加文档失败: {e}")
            raise
    
    def add_texts(
        self,
        texts: List[str],
        metadatas: Optional[List[Dict[str, Any]]] = None,
        ids: Optional[List[str]] = None
    ) -> List[str]:
        """
        添加文本到向量存储
        
        Args:
            texts: 文本列表
            metadatas: 元数据列表
            ids: 文档 ID 列表
            
        Returns:
            添加的文档 ID 列表
        """
        try:
            return self._vectorstore.add_texts(
                texts=texts,
                metadatas=metadatas,
                ids=ids
            )
        except Exception as e:
            logger.error(f"添加文本失败: {e}")
            raise
    
    def similarity_search(
        self,
        query: str,
        k: int = 5,
        filter: Optional[Dict[str, Any]] = None
    ) -> List[Document]:
        """
        相似度搜索
        
        Args:
            query: 查询文本
            k: 返回结果数量
            filter: 过滤条件
            
        Returns:
            相似文档列表
        """
        return self._vectorstore.similarity_search(
            query=query,
            k=k,
            filter=filter
        )
    
    def similarity_search_with_score(
        self,
        query: str,
        k: int = 5,
        filter: Optional[Dict[str, Any]] = None
    ) -> List[tuple[Document, float]]:
        """
        带分数的相似度搜索
        
        Args:
            query: 查询文本
            k: 返回结果数量
            filter: 过滤条件
            
        Returns:
            (文档, 分数) 元组列表
        """
        return self._vectorstore.similarity_search_with_score(
            query=query,
            k=k,
            filter=filter
        )
    
    def delete(self, ids: List[str]) -> None:
        """
        删除文档
        
        Args:
            ids: 要删除的文档 ID 列表
        """
        try:
            self._vectorstore._collection.delete(ids=ids)
            logger.info(f"已删除 {len(ids)} 个文档")
        except Exception as e:
            logger.error(f"删除文档失败: {e}")
            raise
    
    def delete_by_metadata(self, key: str, value: str) -> int:
        """
        按元数据删除文档
        
        Args:
            key: 元数据键
            value: 元数据值
            
        Returns:
            删除的文档数量
        """
        try:
            collection = self._vectorstore._collection
            results = collection.get(
                where={key: value}
            )
            
            if results["ids"]:
                collection.delete(ids=results["ids"])
                logger.info(f"已删除 {len(results['ids'])} 个文档")
                return len(results["ids"])
            
            return 0
        except Exception as e:
            logger.error(f"按元数据删除文档失败: {e}")
            raise
    
    def update_document(self, document_id: str, document: Document) -> None:
        """
        更新文档
        
        Args:
            document_id: 文档 ID
            document: 新文档内容
        """
        try:
            # Chroma 不支持直接更新，需要先删除再添加
            self.delete([document_id])
            self.add_documents([document], ids=[document_id])
            logger.info(f"已更新文档: {document_id}")
        except Exception as e:
            logger.error(f"更新文档失败: {e}")
            raise
    
    def get_document(self, document_id: str) -> Optional[Document]:
        """
        获取文档
        
        Args:
            document_id: 文档 ID
            
        Returns:
            文档对象，不存在返回 None
        """
        try:
            collection = self._vectorstore._collection
            results = collection.get(ids=[document_id])
            
            if results["ids"]:
                return Document(
                    page_content=results["documents"][0],
                    metadata=results["metadatas"][0] if results["metadatas"] else {}
                )
            
            return None
        except Exception as e:
            logger.error(f"获取文档失败: {e}")
            return None
    
    def count(self) -> int:
        """
        获取文档数量
        
        Returns:
            文档数量
        """
        return self._vectorstore._collection.count()
    
    def clear(self) -> None:
        """
        清空向量存储
        """
        try:
            collection = self._vectorstore._collection
            results = collection.get()
            
            if results["ids"]:
                collection.delete(ids=results["ids"])
                logger.info(f"已清空向量存储，删除 {len(results['ids'])} 个文档")
        except Exception as e:
            logger.error(f"清空向量存储失败: {e}")
            raise
    
    def persist(self) -> None:
        """
        持久化向量存储
        """
        try:
            self._vectorstore.persist()
            logger.info("向量存储已持久化")
        except Exception as e:
            logger.warning(f"持久化向量存储失败: {e}")
    
    def get_collection_stats(self) -> Dict[str, Any]:
        """
        获取集合统计信息
        
        Returns:
            统计信息字典
        """
        collection = self._vectorstore._collection
        return {
            "name": collection.name,
            "count": collection.count(),
            "metadata": collection.metadata,
        }
