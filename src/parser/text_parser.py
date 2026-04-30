"""
文本格式日志解析器
解析非结构化的文本日志
"""

import re
import time
from datetime import datetime
from typing import Dict, List, Optional, Pattern

from src.models.log_entry import LogEntry, LogLevel, ParsedLogResult
from src.parser.base_parser import BaseParser


class TextParser(BaseParser):
    """
    文本格式日志解析器
    
    支持解析常见的文本格式日志，如 Log4j、Nginx、Apache 等格式
    """
    
    # 常见日志格式正则表达式
    PATTERNS: Dict[str, Pattern] = {
        # Log4j 默认格式: 2024-01-15 10:30:45,123 INFO  [main] com.example.Service - Message
        "log4j": re.compile(
            r"^(?P<timestamp>\d{4}-\d{2}-\d{2}\s+\d{2}:\d{2}:\d{2}[,.]\d+)?\s*"
            r"(?P<level>DEBUG|INFO|WARN|WARNING|ERROR|FATAL|CRITICAL)\s*"
            r"(?:\[(?P<thread>[^\]]+)\])?\s*"
            r"(?P<module>[^\s]+)\s*[-:]?\s*"
            r"(?P<message>.+)$",
            re.IGNORECASE
        ),
        
        # Nginx 日志格式
        "nginx": re.compile(
            r'^(?P<ip>[\d.]+)\s+-\s+'
            r'(?P<user>[^\s]+)\s+'
            r'\[(?P<timestamp>[^\]]+)\]\s+'
            r'"(?P<method>[A-Z]+)\s+(?P<path>[^\s]+)\s*(?:HTTP/[\d.]+)?"\s+'
            r'(?P<status>\d+)\s+'
            r'(?P<size>\d+).*'
        ),
        
        # Apache 日志格式
        "apache": re.compile(
            r'^\[(?P<timestamp>[^\]]+)\]\s+'
            r'\[(?P<level>\w+)\]\s+'
            r'(?:\[pid\s+(?P<pid>\d+)[^\]]*\])?\s*'
            r'(?P<message>.+)$',
            re.IGNORECASE
        ),
        
        # 通用格式: [LEVEL] timestamp module - message
        "generic": re.compile(
            r"^(?:\[(?P<level>DEBUG|INFO|WARN|WARNING|ERROR|FATAL|CRITICAL)\]\s*)?"
            r"(?:(?P<timestamp>\d{4}-\d{2}-\d{2}[T\s]\d{2}:\d{2}:\d{2}(?:[.,]\d+)?)\s*)?"
            r"(?:\[(?P<thread>[^\]]+)\]\s*)?"
            r"(?P<module>[^\s\[\]]+)?\s*[-:]?\s*"
            r"(?P<message>.+)$",
            re.IGNORECASE
        ),
        
        # Syslog 格式
        "syslog": re.compile(
            r"^(?P<timestamp>\w{3}\s+\d{1,2}\s+\d{2}:\d{2}:\d{2})\s+"
            r"(?P<host>\S+)\s+"
            r"(?P<module>\S+?)(?:\[(?P<pid>\d+)\])?:\s*"
            r"(?P<message>.+)$"
        ),
    }
    
    # 时间戳格式映射
    TIMESTAMP_FORMATS = {
        "log4j": ["%Y-%m-%d %H:%M:%S,%f", "%Y-%m-%d %H:%M:%S.%f"],
        "nginx": ["%d/%b/%Y:%H:%M:%S %z"],
        "apache": ["%a %b %d %H:%M:%S.%f %Y", "%a %b %d %H:%M:%S %Y"],
        "syslog": ["%b %d %H:%M:%S"],
        "generic": ["%Y-%m-%dT%H:%M:%S.%f", "%Y-%m-%d %H:%M:%S", "%Y-%m-%dT%H:%M:%S"],
    }
    
    def __init__(self):
        """
        初始化文本解析器
        """
        self.default_pattern = self.PATTERNS["generic"]
    
    def parse(self, log_content: str) -> ParsedLogResult:
        """
        解析文本格式的日志内容
        
        Args:
            log_content: 原始日志内容
            
        Returns:
            解析结果
        """
        start_time = time.time()
        result = ParsedLogResult()
        
        lines = log_content.strip().split("\n")
        i = 0
        
        while i < len(lines):
            line = lines[i].strip()
            
            if not line:
                i += 1
                continue
            
            # 尝试匹配日志格式
            entry, consumed = self._parse_line_with_context(lines, i)
            
            if entry:
                result.add_entry(entry)
            else:
                result.add_error(line)
            
            i += consumed if consumed > 0 else 1
        
        result.parse_time_ms = (time.time() - start_time) * 1000
        return result
    
    def can_parse(self, log_content: str) -> bool:
        """
        判断是否能解析文本格式
        
        Args:
            log_content: 原始日志内容
            
        Returns:
            是否能解析
        """
        if not log_content.strip():
            return False
        
        # 检查第一行是否能匹配任何格式
        first_line = log_content.strip().split("\n")[0]
        
        for pattern in self.PATTERNS.values():
            if pattern.match(first_line):
                return True
        
        # 文本格式总是可以尝试解析
        return True
    
    def _parse_line_with_context(
        self,
        lines: List[str],
        start_index: int
    ) -> tuple[Optional[LogEntry], int]:
        """
        解析日志行及其上下文（多行堆栈跟踪）
        
        Args:
            lines: 所有日志行
            start_index: 起始索引
            
        Returns:
            (日志条目, 消耗的行数)
        """
        line = lines[start_index]
        
        # 尝试匹配各种格式
        for format_name, pattern in self.PATTERNS.items():
            match = pattern.match(line)
            if match:
                entry = self._create_entry_from_match(match, format_name, line)
                
                # 检查是否有多行堆栈跟踪
                if entry and start_index + 1 < len(lines):
                    stack_lines = self._extract_multiline_stack(lines, start_index + 1)
                    if stack_lines:
                        entry.stack_trace = "\n".join(stack_lines)
                        return entry, 1 + len(stack_lines)
                
                return entry, 1
        
        # 使用默认格式尝试解析
        match = self.default_pattern.match(line)
        if match:
            return self._create_entry_from_match(match, "generic", line), 1
        
        return None, 0
    
    def _create_entry_from_match(
        self,
        match: re.Match,
        format_name: str,
        raw_line: str
    ) -> Optional[LogEntry]:
        """
        从正则匹配结果创建日志条目
        
        Args:
            match: 正则匹配结果
            format_name: 格式名称
            raw_line: 原始行
            
        Returns:
            日志条目
        """
        try:
            groups = match.groupdict()
            
            # 解析时间戳
            timestamp_str = groups.get("timestamp")
            timestamp = self._parse_timestamp(timestamp_str, format_name)
            
            # 解析日志级别
            level_str = groups.get("level", "INFO")
            level = LogLevel.from_string(level_str)
            
            # 解析模块
            module = groups.get("module", "unknown")
            if not module or module == "-":
                module = "unknown"
            
            # 解析消息
            message = groups.get("message", "")
            
            return LogEntry(
                timestamp=timestamp,
                level=level,
                module=module,
                message=message,
                raw_log=raw_line,
            )
        except Exception:
            return None
    
    def _parse_timestamp(
        self,
        timestamp_str: Optional[str],
        format_name: str
    ) -> datetime:
        """
        解析时间戳字符串
        
        Args:
            timestamp_str: 时间戳字符串
            format_name: 格式名称
            
        Returns:
            时间戳
        """
        if not timestamp_str:
            return datetime.now()
        
        formats = self.TIMESTAMP_FORMATS.get(format_name, [])
        
        for fmt in formats:
            try:
                timestamp = datetime.strptime(timestamp_str, fmt)
                
                # 处理 syslog 格式（没有年份）
                if format_name == "syslog":
                    timestamp = timestamp.replace(year=datetime.now().year)
                
                return timestamp
            except ValueError:
                continue
        
        # 尝试 ISO 格式
        try:
            return datetime.fromisoformat(timestamp_str.replace("Z", "+00:00"))
        except ValueError:
            pass
        
        return datetime.now()
    
    def _extract_multiline_stack(
        self,
        lines: List[str],
        start_index: int
    ) -> List[str]:
        """
        提取多行堆栈跟踪
        
        Args:
            lines: 所有日志行
            start_index: 起始索引
            
        Returns:
            堆栈跟踪行列表
        """
        stack_lines = []
        
        # 堆栈跟踪的常见模式
        stack_patterns = [
            r"^\s+at\s+",  # Java 堆栈
            r"^\s+by\s+",  # Python 堆栈
            r"^\s+File\s+",  # Python 堆栈
            r"^\s+...",  # Python 堆栈续行
            r"^\s+Caused by:",  # Java 异常链
            r"^\s+\^",  # 错误指示
            r"^\s+~",  # 错误指示
        ]
        
        for i in range(start_index, min(start_index + 50, len(lines))):
            line = lines[i]
            
            # 检查是否是堆栈跟踪行
            is_stack_line = False
            for pattern in stack_patterns:
                if re.search(pattern, line):
                    is_stack_line = True
                    break
            
            # 检查是否是新的日志行
            if not is_stack_line:
                for fmt_pattern in self.PATTERNS.values():
                    if fmt_pattern.match(line):
                        return stack_lines
            
            if is_stack_line:
                stack_lines.append(line)
        
        return stack_lines
