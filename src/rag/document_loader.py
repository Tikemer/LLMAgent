"""
文档加载器
用于加载和向量化历史工单数据
"""

import json
from pathlib import Path
from typing import Any, Dict, List, Optional

from langchain.schema import Document
from loguru import logger

from src.config.settings import Settings
from src.models.ticket import HistoricalTicket
from src.rag.vector_store import VectorStore


class DocumentLoader:
    """
    文档加载器
    
    用于加载历史工单数据并存储到向量数据库
    """
    
    def __init__(
        self,
        settings: Optional[Settings] = None,
        vector_store: Optional[VectorStore] = None
    ):
        """
        初始化文档加载器
        
        Args:
            settings: 配置对象
            vector_store: 向量存储实例
        """
        self.settings = settings or Settings()
        self.vector_store = vector_store or VectorStore(self.settings)
    
    def load_tickets_from_json(
        self,
        file_path: str,
        batch_size: int = 100
    ) -> int:
        """
        从 JSON 文件加载工单数据
        
        Args:
            file_path: JSON 文件路径
            batch_size: 批处理大小
            
        Returns:
            加载的工单数量
        """
        logger.info(f"开始从 {file_path} 加载工单数据")
        
        with open(file_path, "r", encoding="utf-8") as f:
            data = json.load(f)
        
        # 支持单个对象或数组
        if isinstance(data, dict):
            data = [data]
        
        tickets = []
        for item in data:
            try:
                ticket = HistoricalTicket(**item)
                tickets.append(ticket)
            except Exception as e:
                logger.warning(f"解析工单失败: {e}")
        
        return self.load_tickets(tickets, batch_size)
    
    def load_tickets_from_directory(
        self,
        directory: str,
        batch_size: int = 100
    ) -> int:
        """
        从目录加载工单数据
        
        Args:
            directory: 目录路径
            batch_size: 批处理大小
            
        Returns:
            加载的工单数量
        """
        dir_path = Path(directory)
        
        if not dir_path.exists():
            logger.warning(f"目录不存在: {directory}")
            return 0
        
        total_loaded = 0
        
        for file_path in dir_path.glob("*.json"):
            try:
                loaded = self.load_tickets_from_json(str(file_path), batch_size)
                total_loaded += loaded
            except Exception as e:
                logger.error(f"加载文件 {file_path} 失败: {e}")
        
        logger.info(f"从目录 {directory} 共加载 {total_loaded} 个工单")
        return total_loaded
    
    def load_tickets(
        self,
        tickets: List[HistoricalTicket],
        batch_size: int = 100
    ) -> int:
        """
        加载工单数据到向量存储
        
        Args:
            tickets: 工单列表
            batch_size: 批处理大小
            
        Returns:
            加载的工单数量
        """
        if not tickets:
            return 0
        
        logger.info(f"开始加载 {len(tickets)} 个工单")
        
        # 分批处理
        total_loaded = 0
        
        for i in range(0, len(tickets), batch_size):
            batch = tickets[i:i + batch_size]
            
            # 转换为文档
            documents = []
            ids = []
            
            for ticket in batch:
                doc_dict = ticket.to_search_document()
                documents.append(Document(**doc_dict))
                ids.append(ticket.ticket_id)
            
            # 添加到向量存储
            try:
                self.vector_store.add_documents(documents, ids=ids)
                total_loaded += len(batch)
                logger.info(f"已加载 {total_loaded}/{len(tickets)} 个工单")
            except Exception as e:
                logger.error(f"批量加载失败: {e}")
        
        # 持久化
        self.vector_store.persist()
        
        logger.info(f"工单加载完成，共 {total_loaded} 个")
        return total_loaded
    
    def load_from_dict_list(
        self,
        data: List[Dict[str, Any]],
        batch_size: int = 100
    ) -> int:
        """
        从字典列表加载工单数据
        
        Args:
            data: 字典列表
            batch_size: 批处理大小
            
        Returns:
            加载的工单数量
        """
        tickets = []
        
        for item in data:
            try:
                ticket = HistoricalTicket(**item)
                tickets.append(ticket)
            except Exception as e:
                logger.warning(f"解析工单失败: {e}")
        
        return self.load_tickets(tickets, batch_size)
    
    def update_ticket(self, ticket: HistoricalTicket) -> None:
        """
        更新单个工单
        
        Args:
            ticket: 工单对象
        """
        doc_dict = ticket.to_search_document()
        document = Document(**doc_dict)
        
        self.vector_store.update_document(ticket.ticket_id, document)
        self.vector_store.persist()
        
        logger.info(f"已更新工单: {ticket.ticket_id}")
    
    def delete_ticket(self, ticket_id: str) -> None:
        """
        删除单个工单
        
        Args:
            ticket_id: 工单 ID
        """
        self.vector_store.delete([ticket_id])
        self.vector_store.persist()
        
        logger.info(f"已删除工单: {ticket_id}")
    
    def clear_all(self) -> None:
        """
        清空所有工单数据
        """
        self.vector_store.clear()
        self.vector_store.persist()
        
        logger.info("已清空所有工单数据")
    
    def get_loaded_count(self) -> int:
        """
        获取已加载的工单数量
        
        Returns:
            工单数量
        """
        return self.vector_store.count()


def create_sample_tickets() -> List[Dict[str, Any]]:
    """
    创建示例工单数据
    
    Returns:
        示例工单列表
    """
    from datetime import datetime, timedelta
    
    now = datetime.now()
    
    return [
        {
            "ticket_id": "TICKET-001",
            "title": "数据库连接超时错误",
            "description": "应用在高峰期出现数据库连接超时，导致部分请求失败",
            "error_type": "DatabaseError",
            "affected_module": "order-service",
            "category": "database",
            "status": "resolved",
            "priority": "P1",
            "occurred_at": (now - timedelta(days=30)).isoformat(),
            "resolved_at": (now - timedelta(days=30, hours=2)).isoformat(),
            "root_cause": "数据库连接池配置过小，高峰期连接数不足",
            "solution": "增加数据库连接池大小从 20 到 50，并添加连接超时监控",
            "resolution_steps": [
                "检查数据库连接池配置",
                "分析高峰期连接使用情况",
                "调整连接池参数",
                "添加监控告警"
            ],
            "related_logs": "ERROR: Connection timeout after 30000ms",
            "tags": ["database", "timeout", "connection-pool"]
        },
        {
            "ticket_id": "TICKET-002",
            "title": "内存溢出导致服务崩溃",
            "description": "用户服务在处理大量数据时发生 OOM，导致服务重启",
            "error_type": "OutOfMemoryError",
            "affected_module": "user-service",
            "category": "application",
            "status": "resolved",
            "priority": "P0",
            "occurred_at": (now - timedelta(days=15)).isoformat(),
            "resolved_at": (now - timedelta(days=15, hours=4)).isoformat(),
            "root_cause": "批量查询用户数据时未分页，一次性加载过多数据",
            "solution": "实现分页查询，限制单次查询数据量，添加内存监控",
            "resolution_steps": [
                "分析内存使用情况",
                "定位内存泄漏点",
                "实现分页查询",
                "添加内存限制"
            ],
            "related_logs": "java.lang.OutOfMemoryError: Java heap space",
            "tags": ["memory", "oom", "performance"]
        },
        {
            "ticket_id": "TICKET-003",
            "title": "Redis 连接异常",
            "description": "缓存服务连接 Redis 时出现连接拒绝错误",
            "error_type": "RedisConnectionError",
            "affected_module": "cache-service",
            "category": "network",
            "status": "resolved",
            "priority": "P1",
            "occurred_at": (now - timedelta(days=7)).isoformat(),
            "resolved_at": (now - timedelta(days=7, hours=1)).isoformat(),
            "root_cause": "Redis 服务达到最大连接数限制",
            "solution": "增加 Redis 最大连接数配置，优化连接使用",
            "resolution_steps": [
                "检查 Redis 连接数",
                "分析连接来源",
                "调整 Redis 配置",
                "优化连接池"
            ],
            "related_logs": "ERR max number of clients reached",
            "tags": ["redis", "connection", "cache"]
        },
        {
            "ticket_id": "TICKET-004",
            "title": "API 响应超时",
            "description": "支付接口响应时间超过阈值，导致订单创建失败",
            "error_type": "TimeoutError",
            "affected_module": "payment-service",
            "category": "performance",
            "status": "resolved",
            "priority": "P1",
            "occurred_at": (now - timedelta(days=5)).isoformat(),
            "resolved_at": (now - timedelta(days=5, hours=3)).isoformat(),
            "root_cause": "第三方支付网关响应慢，未设置合理的超时时间",
            "solution": "优化超时配置，添加熔断机制，实现降级策略",
            "resolution_steps": [
                "分析接口响应时间",
                "调整超时配置",
                "实现熔断器",
                "添加降级逻辑"
            ],
            "related_logs": "ERROR: Request timeout after 60000ms",
            "tags": ["timeout", "api", "payment"]
        },
        {
            "ticket_id": "TICKET-005",
            "title": "磁盘空间不足告警",
            "description": "日志服务器磁盘使用率达到 90%，触发告警",
            "error_type": "DiskSpaceWarning",
            "affected_module": "log-server",
            "category": "system",
            "status": "resolved",
            "priority": "P2",
            "occurred_at": (now - timedelta(days=3)).isoformat(),
            "resolved_at": (now - timedelta(days=3, hours=1)).isoformat(),
            "root_cause": "日志文件未设置自动清理策略，历史日志堆积",
            "solution": "配置日志轮转和自动清理策略，扩展磁盘空间",
            "resolution_steps": [
                "检查磁盘使用情况",
                "清理历史日志",
                "配置日志轮转",
                "添加磁盘监控"
            ],
            "related_logs": "WARNING: Disk usage 90%",
            "tags": ["disk", "storage", "log"]
        }
    ]
