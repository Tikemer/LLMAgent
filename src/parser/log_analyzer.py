"""
日志分析器
整合多种解析器，提供统一的日志分析接口
"""

import time
from typing import List, Optional, Tuple

from src.config.settings import Settings
from src.models.log_entry import LogEntry, LogLevel, ParsedLogResult
from src.parser.base_parser import BaseParser
from src.parser.json_parser import JSONParser
from src.parser.text_parser import TextParser


class LogAnalyzer:
    """
    日志分析器
    
    整合多种解析器，自动检测日志格式并解析
    """
    
    def __init__(self, settings: Optional[Settings] = None):
        """
        初始化日志分析器
        
        Args:
            settings: 配置对象
        """
        self.settings = settings
        self.parsers: List[BaseParser] = [
            JSONParser(),
            TextParser(),
        ]
    
    def analyze(self, log_content: str) -> ParsedLogResult:
        """
        分析日志内容
        
        自动检测日志格式并选择合适的解析器
        
        Args:
            log_content: 原始日志内容
            
        Returns:
            解析结果
        """
        start_time = time.time()
        
        # 选择解析器
        parser = self._select_parser(log_content)
        
        # 解析日志
        result = parser.parse(log_content)
        
        # 后处理
        self._post_process(result)
        
        result.parse_time_ms = (time.time() - start_time) * 1000
        return result
    
    def analyze_file(self, file_path: str) -> ParsedLogResult:
        """
        分析日志文件
        
        Args:
            file_path: 日志文件路径
            
        Returns:
            解析结果
        """
        with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
            content = f.read()
        
        return self.analyze(content)
    
    def _select_parser(self, log_content: str) -> BaseParser:
        """
        选择合适的解析器
        
        Args:
            log_content: 原始日志内容
            
        Returns:
            解析器实例
        """
        for parser in self.parsers:
            if parser.can_parse(log_content):
                return parser
        
        # 默认使用文本解析器
        return self.parsers[-1]
    
    def _post_process(self, result: ParsedLogResult) -> None:
        """
        后处理解析结果
        
        Args:
            result: 解析结果
        """
        # 对错误日志进行额外处理
        for entry in result.get_error_entries():
            self._enhance_error_entry(entry)
    
    def _enhance_error_entry(self, entry: LogEntry) -> None:
        """
        增强错误日志条目
        
        提取额外的错误信息
        
        Args:
            entry: 日志条目
        """
        if not entry.stack_trace and entry.message:
            # 尝试从消息中提取堆栈信息
            import re
            
            # 检查是否包含异常类型
            exception_match = re.search(
                r"(\w+Exception|\w+Error):\s*(.+)",
                entry.message
            )
            if exception_match:
                entry.error_type = exception_match.group(1)
    
    def extract_errors(
        self,
        log_content: str,
        context_lines: int = 5
    ) -> List[Tuple[LogEntry, List[str]]]:
        """
        提取错误日志及其上下文
        
        Args:
            log_content: 原始日志内容
            context_lines: 上下文行数
            
        Returns:
            (错误条目, 上下文行列表) 的列表
        """
        result = self.analyze(log_content)
        errors_with_context = []
        
        lines = log_content.strip().split("\n")
        
        for entry in result.get_error_entries():
            # 找到错误日志在原始内容中的位置
            for i, line in enumerate(lines):
                if entry.message in line:
                    # 提取上下文
                    start = max(0, i - context_lines)
                    end = min(len(lines), i + context_lines + 1)
                    context = lines[start:end]
                    errors_with_context.append((entry, context))
                    break
        
        return errors_with_context
    
    def get_error_summary(self, log_content: str) -> dict:
        """
        获取错误摘要
        
        Args:
            log_content: 原始日志内容
            
        Returns:
            错误摘要字典
        """
        result = self.analyze(log_content)
        
        # 统计错误类型
        error_types: dict = {}
        modules: dict = {}
        
        for entry in result.get_error_entries():
            # 统计错误类型
            error_type = entry.error_type or "Unknown"
            error_types[error_type] = error_types.get(error_type, 0) + 1
            
            # 统计模块
            modules[entry.module] = modules.get(entry.module, 0) + 1
        
        return {
            "total_logs": result.total_count,
            "error_count": result.error_count,
            "warning_count": result.warning_count,
            "error_types": error_types,
            "affected_modules": modules,
            "parse_errors": len(result.error_entries),
        }
    
    def filter_by_level(
        self,
        log_content: str,
        min_level: LogLevel
    ) -> List[LogEntry]:
        """
        按日志级别过滤
        
        Args:
            log_content: 原始日志内容
            min_level: 最低日志级别
            
        Returns:
            过滤后的日志条目列表
        """
        result = self.analyze(log_content)
        
        level_order = {
            LogLevel.DEBUG: 0,
            LogLevel.INFO: 1,
            LogLevel.WARN: 2,
            LogLevel.WARNING: 2,
            LogLevel.ERROR: 3,
            LogLevel.FATAL: 4,
            LogLevel.CRITICAL: 5,
        }
        
        min_order = level_order.get(min_level, 0)
        
        return [
            entry for entry in result.entries
            if level_order.get(entry.level, 0) >= min_order
        ]
    
    def filter_by_module(
        self,
        log_content: str,
        module: str
    ) -> List[LogEntry]:
        """
        按模块过滤
        
        Args:
            log_content: 原始日志内容
            module: 模块名称
            
        Returns:
            过滤后的日志条目列表
        """
        result = self.analyze(log_content)
        return result.get_entries_by_module(module)
    
    def filter_by_time_range(
        self,
        log_content: str,
        start_time: str,
        end_time: str
    ) -> List[LogEntry]:
        """
        按时间范围过滤
        
        Args:
            log_content: 原始日志内容
            start_time: 开始时间（ISO 格式）
            end_time: 结束时间（ISO 格式）
            
        Returns:
            过滤后的日志条目列表
        """
        from datetime import datetime
        
        result = self.analyze(log_content)
        
        start = datetime.fromisoformat(start_time.replace("Z", "+00:00"))
        end = datetime.fromisoformat(end_time.replace("Z", "+00:00"))
        
        return [
            entry for entry in result.entries
            if start <= entry.timestamp <= end
        ]
