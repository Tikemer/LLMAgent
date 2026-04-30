"""
JSON 格式日志解析器
解析 JSON 格式的结构化日志
"""

import json
import re
import time
from datetime import datetime
from typing import Any, Dict, List, Optional

from src.models.log_entry import LogEntry, LogLevel, ParsedLogResult
from src.parser.base_parser import BaseParser


class JSONParser(BaseParser):
    """
    JSON 格式日志解析器
    
    支持解析 JSON 格式的结构化日志，常见于现代应用的日志输出
    """
    
    # 常见的时间戳字段名
    TIMESTAMP_FIELDS = [
        "timestamp", "time", "@timestamp", "datetime", "date",
        "log_time", "event_time", "created_at"
    ]
    
    # 常见的日志级别字段名
    LEVEL_FIELDS = [
        "level", "severity", "log_level", "priority", "lvl"
    ]
    
    # 常见的消息字段名
    MESSAGE_FIELDS = [
        "message", "msg", "log", "content", "text", "error_message"
    ]
    
    # 常见的模块字段名
    MODULE_FIELDS = [
        "module", "logger", "component", "service", "source",
        "class", "name", "service_name"
    ]
    
    # 常见的堆栈字段名
    STACK_TRACE_FIELDS = [
        "stack_trace", "stacktrace", "trace", "exception", "error_stack"
    ]
    
    def __init__(self):
        """
        初始化 JSON 解析器
        """
        self.timestamp_patterns = [
            # ISO 8601 格式
            r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}",
            # 常见格式
            r"\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}",
            # Unix 时间戳
            r"\d{10,13}",
        ]
    
    def parse(self, log_content: str) -> ParsedLogResult:
        """
        解析 JSON 格式的日志内容
        
        Args:
            log_content: 原始日志内容
            
        Returns:
            解析结果
        """
        start_time = time.time()
        result = ParsedLogResult()
        
        # 尝试解析为 JSON 数组
        try:
            data = json.loads(log_content.strip())
            if isinstance(data, list):
                for item in data:
                    entry = self._parse_json_object(item)
                    if entry:
                        result.add_entry(entry)
                    else:
                        result.add_error(json.dumps(item))
            elif isinstance(data, dict):
                entry = self._parse_json_object(data)
                if entry:
                    result.add_entry(entry)
                else:
                    result.add_error(log_content)
        except json.JSONDecodeError:
            # 尝试逐行解析
            for line in log_content.strip().split("\n"):
                line = line.strip()
                if not line:
                    continue
                try:
                    data = json.loads(line)
                    entry = self._parse_json_object(data)
                    if entry:
                        result.add_entry(entry)
                    else:
                        result.add_error(line)
                except json.JSONDecodeError:
                    result.add_error(line)
        
        result.parse_time_ms = (time.time() - start_time) * 1000
        return result
    
    def can_parse(self, log_content: str) -> bool:
        """
        判断是否能解析 JSON 格式
        
        Args:
            log_content: 原始日志内容
            
        Returns:
            是否能解析
        """
        log_content = log_content.strip()
        if not log_content:
            return False
        
        # 检查是否以 JSON 标记开头
        if log_content.startswith("{") or log_content.startswith("["):
            try:
                json.loads(log_content)
                return True
            except json.JSONDecodeError:
                pass
        
        # 检查第一行是否为 JSON
        first_line = log_content.split("\n")[0].strip()
        if first_line.startswith("{"):
            try:
                json.loads(first_line)
                return True
            except json.JSONDecodeError:
                pass
        
        return False
    
    def _parse_json_object(self, data: Dict[str, Any]) -> Optional[LogEntry]:
        """
        解析单个 JSON 对象
        
        Args:
            data: JSON 数据字典
            
        Returns:
            日志条目，解析失败返回 None
        """
        try:
            # 提取时间戳
            timestamp = self._extract_timestamp(data)
            
            # 提取日志级别
            level = self._extract_level(data)
            
            # 提取模块
            module = self._extract_module(data)
            
            # 提取消息
            message = self._extract_message(data)
            
            # 提取堆栈信息
            stack_trace = self._extract_stack_trace(data)
            
            # 提取额外信息
            extra = self._extract_extra(data)
            
            return LogEntry(
                timestamp=timestamp,
                level=level,
                module=module,
                message=message,
                stack_trace=stack_trace,
                raw_log=json.dumps(data, ensure_ascii=False),
                extra=extra,
            )
        except Exception:
            return None
    
    def _extract_timestamp(self, data: Dict[str, Any]) -> datetime:
        """
        提取时间戳
        
        Args:
            data: JSON 数据
            
        Returns:
            时间戳
        """
        for field in self.TIMESTAMP_FIELDS:
            if field in data:
                value = data[field]
                return self._parse_timestamp_value(value)
        
        # 尝试查找包含时间戳的字段
        for key, value in data.items():
            if isinstance(value, str):
                for pattern in self.timestamp_patterns:
                    if re.search(pattern, value):
                        return self._parse_timestamp_value(value)
        
        return datetime.now()
    
    def _parse_timestamp_value(self, value: Any) -> datetime:
        """
        解析时间戳值
        
        Args:
            value: 时间戳值
            
        Returns:
            时间戳
        """
        if isinstance(value, (int, float)):
            # Unix 时间戳
            if value > 1e12:
                # 毫秒时间戳
                return datetime.fromtimestamp(value / 1000)
            else:
                return datetime.fromtimestamp(value)
        
        if isinstance(value, str):
            # 尝试多种格式解析
            formats = [
                "%Y-%m-%dT%H:%M:%S.%fZ",
                "%Y-%m-%dT%H:%M:%SZ",
                "%Y-%m-%dT%H:%M:%S",
                "%Y-%m-%d %H:%M:%S.%f",
                "%Y-%m-%d %H:%M:%S",
            ]
            
            for fmt in formats:
                try:
                    return datetime.strptime(value, fmt)
                except ValueError:
                    continue
            
            # 尝试 ISO 格式
            try:
                return datetime.fromisoformat(value.replace("Z", "+00:00"))
            except ValueError:
                pass
        
        return datetime.now()
    
    def _extract_level(self, data: Dict[str, Any]) -> LogLevel:
        """
        提取日志级别
        
        Args:
            data: JSON 数据
            
        Returns:
            日志级别
        """
        for field in self.LEVEL_FIELDS:
            if field in data:
                return LogLevel.from_string(str(data[field]))
        
        # 检查是否有错误相关字段
        if "error" in data or "exception" in data:
            return LogLevel.ERROR
        
        return LogLevel.INFO
    
    def _extract_module(self, data: Dict[str, Any]) -> str:
        """
        提取模块名称
        
        Args:
            data: JSON 数据
            
        Returns:
            模块名称
        """
        for field in self.MODULE_FIELDS:
            if field in data:
                return str(data[field])
        
        return "unknown"
    
    def _extract_message(self, data: Dict[str, Any]) -> str:
        """
        提取日志消息
        
        Args:
            data: JSON 数据
            
        Returns:
            日志消息
        """
        for field in self.MESSAGE_FIELDS:
            if field in data:
                return str(data[field])
        
        # 如果没有消息字段，尝试使用错误信息
        if "error" in data:
            error = data["error"]
            if isinstance(error, dict):
                return error.get("message", str(error))
            return str(error)
        
        return ""
    
    def _extract_stack_trace(self, data: Dict[str, Any]) -> Optional[str]:
        """
        提取堆栈信息
        
        Args:
            data: JSON 数据
            
        Returns:
            堆栈信息
        """
        for field in self.STACK_TRACE_FIELDS:
            if field in data:
                return str(data[field])
        
        # 检查错误对象中的堆栈
        if "error" in data:
            error = data["error"]
            if isinstance(error, dict) and "stack" in error:
                return str(error["stack"])
        
        return None
    
    def _extract_extra(self, data: Dict[str, Any]) -> Dict[str, str]:
        """
        提取额外信息
        
        Args:
            data: JSON 数据
            
        Returns:
            额外信息字典
        """
        extra = {}
        exclude_fields = set(
            self.TIMESTAMP_FIELDS +
            self.LEVEL_FIELDS +
            self.MESSAGE_FIELDS +
            self.MODULE_FIELDS +
            self.STACK_TRACE_FIELDS
        )
        
        for key, value in data.items():
            if key not in exclude_fields and isinstance(value, (str, int, float, bool)):
                extra[key] = str(value)
        
        return extra
