"""
日志解析器基类
定义日志解析器的接口规范
"""

from abc import ABC, abstractmethod
from typing import List

from src.models.log_entry import LogEntry, ParsedLogResult


class BaseParser(ABC):
    """
    日志解析器抽象基类
    
    所有日志解析器必须继承此类并实现相关方法
    """
    
    @abstractmethod
    def parse(self, log_content: str) -> ParsedLogResult:
        """
        解析日志内容
        
        Args:
            log_content: 原始日志内容
            
        Returns:
            解析结果，包含日志条目列表和统计信息
        """
        pass
    
    @abstractmethod
    def can_parse(self, log_content: str) -> bool:
        """
        判断是否能解析该格式的日志
        
        Args:
            log_content: 原始日志内容
            
        Returns:
            是否能解析该格式
        """
        pass
    
    def parse_lines(self, log_lines: List[str]) -> ParsedLogResult:
        """
        解析日志行列表
        
        Args:
            log_lines: 日志行列表
            
        Returns:
            解析结果
        """
        return self.parse("\n".join(log_lines))
    
    @staticmethod
    def detect_format(log_content: str) -> str:
        """
        检测日志格式
        
        Args:
            log_content: 原始日志内容
            
        Returns:
            格式类型（json, text, unknown）
        """
        log_content = log_content.strip()
        
        # 检测 JSON 格式
        if log_content.startswith("{") or log_content.startswith("["):
            try:
                import json
                json.loads(log_content)
                return "json"
            except json.JSONDecodeError:
                pass
        
        # 默认为文本格式
        if log_content:
            return "text"
        
        return "unknown"
