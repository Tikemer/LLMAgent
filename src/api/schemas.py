"""
API 数据模式
定义 API 请求和响应的数据结构
"""

from datetime import datetime
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field


class AnalyzeRequest(BaseModel):
    """
    日志分析请求
    """
    
    log_content: str = Field(
        ...,
        description="原始日志内容"
    )
    quick_mode: bool = Field(
        default=False,
        description="是否使用快速模式"
    )
    options: Optional[Dict[str, Any]] = Field(
        default=None,
        description="可选配置"
    )


class AnalyzeResponse(BaseModel):
    """
    日志分析响应
    """
    
    success: bool = Field(
        ...,
        description="是否成功"
    )
    error_type: Optional[str] = Field(
        default=None,
        description="错误类型"
    )
    error_level: Optional[str] = Field(
        default=None,
        description="错误级别"
    )
    affected_module: Optional[str] = Field(
        default=None,
        description="受影响模块"
    )
    severity: Optional[str] = Field(
        default=None,
        description="严重程度"
    )
    category: Optional[str] = Field(
        default=None,
        description="问题类别"
    )
    possible_causes: List[str] = Field(
        default_factory=list,
        description="可能原因"
    )
    similar_cases: List[Dict[str, Any]] = Field(
        default_factory=list,
        description="相似案例"
    )
    investigation_steps: List[Dict[str, Any]] = Field(
        default_factory=list,
        description="排查步骤"
    )
    fix_suggestions: List[Dict[str, Any]] = Field(
        default_factory=list,
        description="修复建议"
    )
    confidence_score: float = Field(
        default=0.0,
        description="置信度"
    )
    analysis_time_ms: float = Field(
        default=0.0,
        description="分析耗时（毫秒）"
    )
    tokens_used: int = Field(
        default=0,
        description="消耗的 Token 数"
    )
    error: Optional[str] = Field(
        default=None,
        description="错误信息"
    )


class QuickDiagnosisRequest(BaseModel):
    """
    快速诊断请求
    """
    
    log_content: str = Field(
        ...,
        description="原始日志内容"
    )


class QuickDiagnosisResponse(BaseModel):
    """
    快速诊断响应
    """
    
    success: bool = Field(
        ...,
        description="是否成功"
    )
    severity: Optional[str] = Field(
        default=None,
        description="严重程度"
    )
    category: Optional[str] = Field(
        default=None,
        description="问题类别"
    )
    needs_deep_analysis: bool = Field(
        default=False,
        description="是否需要深度分析"
    )
    quick_fix: Optional[str] = Field(
        default=None,
        description="快速修复建议"
    )
    key_info: Optional[Dict[str, Any]] = Field(
        default=None,
        description="关键信息"
    )


class AddTicketRequest(BaseModel):
    """
    添加工单请求
    """
    
    ticket_id: str = Field(
        ...,
        description="工单 ID"
    )
    title: str = Field(
        ...,
        description="工单标题"
    )
    description: str = Field(
        ...,
        description="问题描述"
    )
    error_type: Optional[str] = Field(
        default=None,
        description="错误类型"
    )
    affected_module: Optional[str] = Field(
        default=None,
        description="受影响模块"
    )
    root_cause: Optional[str] = Field(
        default=None,
        description="根本原因"
    )
    solution: str = Field(
        ...,
        description="解决方案"
    )
    related_logs: Optional[str] = Field(
        default=None,
        description="相关日志"
    )
    tags: List[str] = Field(
        default_factory=list,
        description="标签"
    )


class AddTicketResponse(BaseModel):
    """
    添加工单响应
    """
    
    success: bool = Field(
        ...,
        description="是否成功"
    )
    ticket_id: str = Field(
        ...,
        description="工单 ID"
    )
    message: str = Field(
        ...,
        description="消息"
    )


class SearchRequest(BaseModel):
    """
    检索请求
    """
    
    query: str = Field(
        ...,
        description="查询文本"
    )
    top_k: int = Field(
        default=5,
        description="返回结果数量"
    )
    min_score: float = Field(
        default=0.0,
        description="最小相似度阈值"
    )


class SearchResponse(BaseModel):
    """
    检索响应
    """
    
    success: bool = Field(
        ...,
        description="是否成功"
    )
    query: str = Field(
        ...,
        description="查询文本"
    )
    total_results: int = Field(
        default=0,
        description="结果总数"
    )
    results: List[Dict[str, Any]] = Field(
        default_factory=list,
        description="检索结果"
    )


class HealthResponse(BaseModel):
    """
    健康检查响应
    """
    
    status: str = Field(
        ...,
        description="状态"
    )
    version: str = Field(
        ...,
        description="版本"
    )
    timestamp: datetime = Field(
        default_factory=datetime.now,
        description="时间戳"
    )
    components: Dict[str, str] = Field(
        default_factory=dict,
        description="组件状态"
    )


class StatsResponse(BaseModel):
    """
    统计信息响应
    """
    
    vector_store: Dict[str, Any] = Field(
        default_factory=dict,
        description="向量存储统计"
    )
    llm: Dict[str, Any] = Field(
        default_factory=dict,
        description="LLM 统计"
    )
    agent: Dict[str, Any] = Field(
        default_factory=dict,
        description="Agent 统计"
    )
