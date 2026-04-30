"""
日志条目数据模型
定义日志解析后的数据结构
"""

from datetime import datetime
from enum import Enum
from typing import Dict, List, Optional

from pydantic import BaseModel, Field, field_validator


class LogLevel(str, Enum):
    """
    日志级别枚举
    """
    DEBUG = "DEBUG"
    INFO = "INFO"
    WARN = "WARN"
    WARNING = "WARNING"
    ERROR = "ERROR"
    FATAL = "FATAL"
    CRITICAL = "CRITICAL"
    UNKNOWN = "UNKNOWN"
    
    @classmethod
    def from_string(cls, level_str: str) -> "LogLevel":
        """
        从字符串解析日志级别
        
        Args:
            level_str: 日志级别字符串
            
        Returns:
            LogLevel 枚举值
        """
        level_map = {
            "debug": cls.DEBUG,
            "info": cls.INFO,
            "warn": cls.WARN,
            "warning": cls.WARNING,
            "error": cls.ERROR,
            "fatal": cls.FATAL,
            "critical": cls.CRITICAL,
        }
        return level_map.get(level_str.lower(), cls.UNKNOWN)


class LogEntry(BaseModel):
    """
    日志条目数据模型
    
    表示解析后的单条日志记录
    """
    
    timestamp: datetime = Field(
        ...,
        description="日志时间戳"
    )
    level: LogLevel = Field(
        ...,
        description="日志级别"
    )
    module: str = Field(
        ...,
        description="日志来源模块或服务"
    )
    message: str = Field(
        ...,
        description="日志消息内容"
    )
    stack_trace: Optional[str] = Field(
        default=None,
        description="堆栈跟踪信息"
    )
    raw_log: str = Field(
        ...,
        description="原始日志内容"
    )
    
    # 扩展字段
    error_type: Optional[str] = Field(
        default=None,
        description="错误类型分类"
    )
    thread_id: Optional[str] = Field(
        default=None,
        description="线程 ID"
    )
    request_id: Optional[str] = Field(
        default=None,
        description="请求 ID"
    )
    user_id: Optional[str] = Field(
        default=None,
        description="用户 ID"
    )
    extra: Dict[str, str] = Field(
        default_factory=dict,
        description="额外元数据"
    )
    
    @field_validator("level", mode="before")
    @classmethod
    def parse_level(cls, v: str) -> LogLevel:
        """
        解析日志级别
        
        Args:
            v: 日志级别字符串
            
        Returns:
            LogLevel 枚举值
        """
        if isinstance(v, LogLevel):
            return v
        return LogLevel.from_string(str(v))
    
    @property
    def is_error(self) -> bool:
        """
        判断是否为错误日志
        
        Returns:
            是否为错误级别及以上
        """
        error_levels = {
            LogLevel.ERROR,
            LogLevel.FATAL,
            LogLevel.CRITICAL
        }
        return self.level in error_levels
    
    @property
    def is_warning(self) -> bool:
        """
        判断是否为警告日志
        
        Returns:
            是否为警告级别
        """
        return self.level in {LogLevel.WARN, LogLevel.WARNING}
    
    def to_search_text(self) -> str:
        """
        生成用于检索的文本
        
        Returns:
            检索文本
        """
        parts = [
            f"[{self.level.value}]",
            self.module,
            self.message,
        ]
        if self.stack_trace:
            parts.append(self.stack_trace)
        return " ".join(parts)


class ParsedLogResult(BaseModel):
    """
    日志解析结果模型
    
    表示一批日志的解析结果
    """
    
    entries: List[LogEntry] = Field(
        default_factory=list,
        description="解析后的日志条目列表"
    )
    error_entries: List[str] = Field(
        default_factory=list,
        description="解析失败的原始日志"
    )
    total_count: int = Field(
        default=0,
        description="总日志条数"
    )
    error_count: int = Field(
        default=0,
        description="错误日志条数"
    )
    warning_count: int = Field(
        default=0,
        description="警告日志条数"
    )
    parse_time_ms: float = Field(
        default=0.0,
        description="解析耗时（毫秒）"
    )
    
    def add_entry(self, entry: LogEntry) -> None:
        """
        添加日志条目
        
        Args:
            entry: 日志条目
        """
        self.entries.append(entry)
        self.total_count += 1
        if entry.is_error:
            self.error_count += 1
        elif entry.is_warning:
            self.warning_count += 1
    
    def add_error(self, raw_log: str) -> None:
        """
        添加解析失败的日志
        
        Args:
            raw_log: 原始日志内容
        """
        self.error_entries.append(raw_log)
    
    def get_error_entries(self) -> List[LogEntry]:
        """
        获取所有错误日志
        
        Returns:
            错误日志列表
        """
        return [entry for entry in self.entries if entry.is_error]
    
    def get_entries_by_level(self, level: LogLevel) -> List[LogEntry]:
        """
        获取指定级别的日志
        
        Args:
            level: 日志级别
            
        Returns:
            指定级别的日志列表
        """
        return [entry for entry in self.entries if entry.level == level]
    
    def get_entries_by_module(self, module: str) -> List[LogEntry]:
        """
        获取指定模块的日志
        
        Args:
            module: 模块名称
            
        Returns:
            指定模块的日志列表
        """
        return [entry for entry in self.entries if entry.module == module]
