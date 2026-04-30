"""
日志解析工具
Agent 用于解析日志的工具
"""

import json
import time
from typing import Any, Dict, List, Optional

from loguru import logger

from src.models.log_entry import LogEntry, ParsedLogResult
from src.parser.log_analyzer import LogAnalyzer


class LogParseTool:
    """
    日志解析工具
    
    用于解析原始日志内容并提取关键信息
    """
    
    def __init__(self):
        """
        初始化日志解析工具
        """
        self.analyzer = LogAnalyzer()
    
    def run(self, log_content: str) -> Dict[str, Any]:
        """
        执行日志解析
        
        Args:
            log_content: 原始日志内容
            
        Returns:
            解析结果字典
        """
        logger.info("开始解析日志")
        start_time = time.time()
        
        try:
            # 解析日志
            result = self.analyzer.analyze(log_content)
            
            # 提取错误日志
            error_entries = result.get_error_entries()
            
            # 构建返回结果
            output = {
                "success": True,
                "total_logs": result.total_count,
                "error_count": result.error_count,
                "warning_count": result.warning_count,
                "parse_time_ms": result.parse_time_ms,
                "errors": [
                    self._format_entry(entry) for entry in error_entries[:10]  # 最多返回 10 条错误
                ],
                "summary": self._generate_summary(result),
            }
            
            elapsed = (time.time() - start_time) * 1000
            logger.info(f"日志解析完成，耗时 {elapsed:.2f}ms")
            
            return output
            
        except Exception as e:
            logger.error(f"日志解析失败: {e}")
            return {
                "success": False,
                "error": str(e),
            }
    
    def _format_entry(self, entry: LogEntry) -> Dict[str, Any]:
        """
        格式化日志条目
        
        Args:
            entry: 日志条目
            
        Returns:
            格式化后的字典
        """
        return {
            "timestamp": entry.timestamp.isoformat(),
            "level": entry.level.value,
            "module": entry.module,
            "message": entry.message,
            "error_type": entry.error_type,
            "has_stack_trace": entry.stack_trace is not None,
        }
    
    def _generate_summary(self, result: ParsedLogResult) -> Dict[str, Any]:
        """
        生成日志摘要
        
        Args:
            result: 解析结果
            
        Returns:
            摘要字典
        """
        # 统计模块分布
        modules: Dict[str, int] = {}
        error_types: Dict[str, int] = {}
        
        for entry in result.entries:
            modules[entry.module] = modules.get(entry.module, 0) + 1
            
            if entry.is_error and entry.error_type:
                error_types[entry.error_type] = error_types.get(entry.error_type, 0) + 1
        
        return {
            "modules": modules,
            "error_types": error_types,
            "parse_errors": len(result.error_entries),
        }
    
    def extract_key_info(self, log_content: str) -> Dict[str, Any]:
        """
        提取关键信息
        
        从日志中提取错误类型、模块、消息等关键信息
        
        Args:
            log_content: 原始日志内容
            
        Returns:
            关键信息字典
        """
        result = self.analyzer.analyze(log_content)
        
        if not result.entries:
            return {
                "success": False,
                "error": "无法解析日志内容"
            }
        
        # 获取第一个错误日志
        error_entries = result.get_error_entries()
        
        if not error_entries:
            # 如果没有错误，获取第一条日志
            first_entry = result.entries[0]
            return {
                "success": True,
                "has_error": False,
                "level": first_entry.level.value,
                "module": first_entry.module,
                "message": first_entry.message,
            }
        
        # 提取错误信息
        error = error_entries[0]
        
        return {
            "success": True,
            "has_error": True,
            "error_type": error.error_type,
            "level": error.level.value,
            "module": error.module,
            "message": error.message,
            "stack_trace": error.stack_trace,
            "timestamp": error.timestamp.isoformat(),
        }
