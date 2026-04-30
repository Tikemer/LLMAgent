"""
历史工单数据模型
定义历史故障工单的数据结构
"""

from datetime import datetime
from enum import Enum
from typing import List, Optional

from pydantic import BaseModel, Field


class TicketStatus(str, Enum):
    """
    工单状态枚举
    """
    OPEN = "open"
    IN_PROGRESS = "in_progress"
    RESOLVED = "resolved"
    CLOSED = "closed"
    REOPENED = "reopened"


class TicketPriority(str, Enum):
    """
    工单优先级枚举
    """
    P0 = "P0"  # 紧急
    P1 = "P1"  # 高
    P2 = "P2"  # 中
    P3 = "P3"  # 低


class HistoricalTicket(BaseModel):
    """
    历史工单数据模型
    
    表示历史故障工单记录
    """
    
    # 基本信息
    ticket_id: str = Field(
        ...,
        description="工单唯一标识"
    )
    title: str = Field(
        ...,
        description="工单标题"
    )
    description: str = Field(
        ...,
        description="问题描述"
    )
    
    # 分类信息
    error_type: Optional[str] = Field(
        default=None,
        description="错误类型"
    )
    affected_module: Optional[str] = Field(
        default=None,
        description="受影响模块"
    )
    category: Optional[str] = Field(
        default=None,
        description="问题类别"
    )
    
    # 状态和优先级
    status: TicketStatus = Field(
        default=TicketStatus.OPEN,
        description="工单状态"
    )
    priority: TicketPriority = Field(
        default=TicketPriority.P2,
        description="优先级"
    )
    
    # 时间信息
    occurred_at: datetime = Field(
        ...,
        description="故障发生时间"
    )
    reported_at: datetime = Field(
        default_factory=datetime.now,
        description="报告时间"
    )
    resolved_at: Optional[datetime] = Field(
        default=None,
        description="解决时间"
    )
    
    # 解决信息
    root_cause: Optional[str] = Field(
        default=None,
        description="根本原因"
    )
    solution: str = Field(
        ...,
        description="解决方案"
    )
    resolution_steps: List[str] = Field(
        default_factory=list,
        description="解决步骤"
    )
    
    # 相关信息
    related_logs: Optional[str] = Field(
        default=None,
        description="相关日志片段"
    )
    stack_trace: Optional[str] = Field(
        default=None,
        description="堆栈信息"
    )
    tags: List[str] = Field(
        default_factory=list,
        description="标签"
    )
    
    # 统计信息
    resolution_time_minutes: Optional[int] = Field(
        default=None,
        description="解决耗时（分钟）"
    )
    occurrence_count: int = Field(
        default=1,
        description="发生次数"
    )
    
    # 元数据
    created_by: Optional[str] = Field(
        default=None,
        description="创建人"
    )
    assigned_to: Optional[str] = Field(
        default=None,
        description="指派人"
    )
    metadata: dict = Field(
        default_factory=dict,
        description="额外元数据"
    )
    
    def to_document_text(self) -> str:
        """
        生成用于向量化的文档文本
        
        Returns:
            文档文本
        """
        parts = [
            f"标题: {self.title}",
            f"描述: {self.description}",
        ]
        
        if self.error_type:
            parts.append(f"错误类型: {self.error_type}")
        if self.affected_module:
            parts.append(f"受影响模块: {self.affected_module}")
        if self.root_cause:
            parts.append(f"根本原因: {self.root_cause}")
        if self.solution:
            parts.append(f"解决方案: {self.solution}")
        if self.related_logs:
            parts.append(f"相关日志: {self.related_logs}")
        
        return "\n".join(parts)
    
    def to_search_document(self) -> dict:
        """
        生成用于向量存储的文档
        
        Returns:
            文档字典
        """
        return {
            "page_content": self.to_document_text(),
            "metadata": {
                "ticket_id": self.ticket_id,
                "title": self.title,
                "error_type": self.error_type,
                "affected_module": self.affected_module,
                "category": self.category,
                "solution": self.solution,
                "root_cause": self.root_cause,
                "priority": self.priority.value,
                "status": self.status.value,
                "occurred_at": self.occurred_at.isoformat() if self.occurred_at else None,
                "resolved_at": self.resolved_at.isoformat() if self.resolved_at else None,
                "resolution_time_minutes": self.resolution_time_minutes,
                "tags": self.tags,
            }
        }
    
    @property
    def is_resolved(self) -> bool:
        """
        判断是否已解决
        
        Returns:
            是否已解决
        """
        return self.status in {TicketStatus.RESOLVED, TicketStatus.CLOSED}
    
    def calculate_resolution_time(self) -> Optional[int]:
        """
        计算解决耗时
        
        Returns:
            解决耗时（分钟），如果未解决则返回 None
        """
        if not self.resolved_at:
            return None
        
        delta = self.resolved_at - self.occurred_at
        return int(delta.total_seconds() / 60)


class TicketCreate(BaseModel):
    """
    创建工单请求模型
    """
    
    title: str = Field(..., description="工单标题")
    description: str = Field(..., description="问题描述")
    error_type: Optional[str] = Field(default=None, description="错误类型")
    affected_module: Optional[str] = Field(default=None, description="受影响模块")
    related_logs: Optional[str] = Field(default=None, description="相关日志")
    stack_trace: Optional[str] = Field(default=None, description="堆栈信息")
    priority: TicketPriority = Field(default=TicketPriority.P2, description="优先级")
    tags: List[str] = Field(default_factory=list, description="标签")


class TicketUpdate(BaseModel):
    """
    更新工单请求模型
    """
    
    title: Optional[str] = Field(default=None, description="工单标题")
    description: Optional[str] = Field(default=None, description="问题描述")
    status: Optional[TicketStatus] = Field(default=None, description="工单状态")
    root_cause: Optional[str] = Field(default=None, description="根本原因")
    solution: Optional[str] = Field(default=None, description="解决方案")
    resolution_steps: Optional[List[str]] = Field(default=None, description="解决步骤")
    tags: Optional[List[str]] = Field(default=None, description="标签")
