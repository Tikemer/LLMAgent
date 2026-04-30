"""
分析结果数据模型
定义日志分析后的输出结构
"""

from datetime import datetime
from enum import Enum
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field


class Severity(str, Enum):
    """
    问题严重程度枚举
    """
    CRITICAL = "critical"
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"
    UNKNOWN = "unknown"


class ProblemCategory(str, Enum):
    """
    问题类别枚举
    """
    DATABASE = "database"
    NETWORK = "network"
    APPLICATION = "application"
    SYSTEM = "system"
    SECURITY = "security"
    PERFORMANCE = "performance"
    CONFIGURATION = "configuration"
    UNKNOWN = "unknown"


class InvestigationStep(BaseModel):
    """
    排查步骤模型
    """
    
    step_number: int = Field(
        ...,
        description="步骤序号"
    )
    description: str = Field(
        ...,
        description="步骤描述"
    )
    expected_result: Optional[str] = Field(
        default=None,
        description="预期结果"
    )
    commands: List[str] = Field(
        default_factory=list,
        description="相关命令"
    )
    estimated_time_minutes: Optional[int] = Field(
        default=None,
        description="预计耗时（分钟）"
    )


class FixSuggestion(BaseModel):
    """
    修复建议模型
    """
    
    priority: int = Field(
        ...,
        description="优先级（1 最高）"
    )
    description: str = Field(
        ...,
        description="修复建议描述"
    )
    action_type: str = Field(
        ...,
        description="操作类型（config_fix, code_fix, restart, scale, etc.）"
    )
    detailed_steps: List[str] = Field(
        default_factory=list,
        description="详细操作步骤"
    )
    risk_level: str = Field(
        default="low",
        description="风险等级（low, medium, high）"
    )
    references: List[str] = Field(
        default_factory=list,
        description="参考链接"
    )


class SimilarCase(BaseModel):
    """
    相似案例模型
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
    solution: str = Field(
        ...,
        description="解决方案"
    )
    similarity_score: float = Field(
        ...,
        description="相似度分数"
    )
    occurred_at: Optional[datetime] = Field(
        default=None,
        description="发生时间"
    )
    resolved_at: Optional[datetime] = Field(
        default=None,
        description="解决时间"
    )


class AnalysisResult(BaseModel):
    """
    分析结果模型
    
    表示完整的日志分析结果
    """
    
    # 基本信息
    error_type: str = Field(
        ...,
        description="错误类型"
    )
    error_level: str = Field(
        ...,
        description="错误级别"
    )
    affected_module: str = Field(
        ...,
        description="受影响的模块"
    )
    
    # 问题分析
    severity: Severity = Field(
        ...,
        description="问题严重程度"
    )
    category: ProblemCategory = Field(
        ...,
        description="问题类别"
    )
    possible_causes: List[str] = Field(
        default_factory=list,
        description="可能的原因列表"
    )
    
    # 相似案例
    similar_cases: List[SimilarCase] = Field(
        default_factory=list,
        description="相似历史案例"
    )
    
    # 排查路径
    investigation_steps: List[InvestigationStep] = Field(
        default_factory=list,
        description="排查步骤"
    )
    
    # 修复建议
    fix_suggestions: List[FixSuggestion] = Field(
        default_factory=list,
        description="修复建议"
    )
    
    # 置信度
    confidence_score: float = Field(
        ...,
        ge=0.0,
        le=1.0,
        description="分析置信度（0-1）"
    )
    
    # 元数据
    analysis_time_ms: float = Field(
        default=0.0,
        description="分析耗时（毫秒）"
    )
    tokens_used: int = Field(
        default=0,
        description="消耗的 Token 数"
    )
    created_at: datetime = Field(
        default_factory=datetime.now,
        description="分析时间"
    )
    
    # 扩展信息
    raw_error_message: Optional[str] = Field(
        default=None,
        description="原始错误消息"
    )
    stack_trace: Optional[str] = Field(
        default=None,
        description="堆栈信息"
    )
    additional_info: Dict[str, Any] = Field(
        default_factory=dict,
        description="额外信息"
    )
    
    @property
    def needs_immediate_attention(self) -> bool:
        """
        判断是否需要立即处理
        
        Returns:
            是否需要立即处理
        """
        return self.severity in {Severity.CRITICAL, Severity.HIGH}
    
    def to_dict(self) -> Dict[str, Any]:
        """
        转换为字典格式
        
        Returns:
            字典格式的分析结果
        """
        return {
            "error_type": self.error_type,
            "error_level": self.error_level,
            "affected_module": self.affected_module,
            "severity": self.severity.value,
            "category": self.category.value,
            "possible_causes": self.possible_causes,
            "similar_cases": [
                {
                    "ticket_id": case.ticket_id,
                    "title": case.title,
                    "similarity_score": case.similarity_score,
                }
                for case in self.similar_cases
            ],
            "investigation_steps": [
                {
                    "step": step.step_number,
                    "description": step.description,
                }
                for step in self.investigation_steps
            ],
            "fix_suggestions": [
                {
                    "priority": sug.priority,
                    "description": sug.description,
                }
                for sug in self.fix_suggestions
            ],
            "confidence_score": self.confidence_score,
            "needs_immediate_attention": self.needs_immediate_attention,
        }


class QuickDiagnosis(BaseModel):
    """
    快速诊断结果模型
    """
    
    severity: Severity = Field(
        ...,
        description="严重程度"
    )
    category: ProblemCategory = Field(
        ...,
        description="问题类别"
    )
    needs_deep_analysis: bool = Field(
        ...,
        description="是否需要深度分析"
    )
    quick_fix: str = Field(
        ...,
        description="快速修复建议"
    )
    confidence: float = Field(
        default=0.5,
        description="置信度"
    )
