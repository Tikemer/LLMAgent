"""
Prompt 模板模块
定义日志分析 Agent 使用的各种 Prompt 模板
"""

from string import Template
from typing import Dict, Any


class PromptTemplates:
    """
    Prompt 模板管理类
    
    提供日志分析各个阶段的 Prompt 模板
    """
    
    # 日志解析 Prompt
    LOG_PARSE_TEMPLATE = Template(
        """你是一个专业的日志分析专家。请分析以下日志内容，提取关键信息。

日志内容：
$log_content

请提取以下信息并以 JSON 格式返回：
1. error_type: 错误类型（如：DatabaseError, NetworkError, ApplicationError 等）
2. error_level: 错误级别（ERROR, WARN, FATAL, CRITICAL）
3. affected_module: 受影响的模块或服务名称
4. error_message: 核心错误信息（简洁概括）
5. stack_trace: 关键堆栈信息（如果有）
6. timestamp: 错误发生时间
7. context: 错误上下文信息（相关的前后日志）

请只返回 JSON 格式，不要包含其他说明文字。"""
    )
    
    # 相似案例检索增强 Prompt
    RETRIEVE_ENHANCE_TEMPLATE = Template(
        """请根据以下错误信息，生成用于检索相似历史案例的查询语句。

错误信息：
- 错误类型: $error_type
- 受影响模块: $affected_module
- 错误消息: $error_message
- 堆栈信息: $stack_trace

请生成 2-3 个不同角度的检索查询，用于在历史工单库中查找相似案例。
每个查询应该关注不同的维度（如：错误类型、模块、错误模式等）。

以 JSON 数组格式返回查询列表。"""
    )
    
    # 原因推理 Prompt
    REASONING_TEMPLATE = Template(
        """你是一个资深的故障排查专家。基于以下信息，请分析故障原因并提供排查建议。

## 当前错误信息
- 错误类型: $error_type
- 错误级别: $error_level
- 受影响模块: $affected_module
- 错误消息: $error_message
- 堆栈信息: $stack_trace

## 相似历史案例
$similar_cases

## 分析要求
请提供以下分析结果：

1. **问题定位**：根据错误信息和相似案例，定位最可能的问题原因
2. **排查路径**：提供逐步排查的具体步骤（3-5 步）
3. **修复建议**：基于历史案例和专业知识，给出修复建议
4. **风险评估**：评估问题的严重程度和影响范围
5. **置信度**：对分析结果的置信度评分（0-1）

请以结构化的 JSON 格式返回分析结果。"""
    )
    
    # 快速诊断 Prompt（简化版，用于初步判断）
    QUICK_DIAGNOSIS_TEMPLATE = Template(
        """快速分析以下错误日志，判断问题严重程度和类型。

日志：$log_summary

请返回：
1. severity: 严重程度（critical/high/medium/low）
2. category: 问题类别（database/network/application/system）
3. needs_deep_analysis: 是否需要深度分析（true/false）
4. quick_fix: 快速修复建议（一句话）

只返回 JSON 格式。"""
    )
    
    # 报告生成 Prompt
    REPORT_GENERATION_TEMPLATE = Template(
        """请生成一份专业的故障分析报告。

## 分析结果
$analysis_result

## 报告要求
1. 使用专业的技术语言
2. 结构清晰，层次分明
3. 包含问题概述、原因分析、排查步骤、修复建议
4. 附上相关历史案例参考

请生成 Markdown 格式的报告。"""
    )
    
    # 上下文压缩 Prompt
    CONTEXT_COMPRESSION_TEMPLATE = Template(
        """请压缩以下日志内容，保留关键信息，去除冗余内容。

原始日志：
$original_log

要求：
1. 保留错误类型、错误消息、关键堆栈
2. 保留时间戳和模块信息
3. 去除重复的日志行
4. 压缩后长度不超过 $max_length 字符

请返回压缩后的日志内容。"""
    )
    
    @classmethod
    def format_log_parse(cls, log_content: str) -> str:
        """
        格式化日志解析 Prompt
        
        Args:
            log_content: 日志内容
            
        Returns:
            格式化后的 Prompt
        """
        return cls.LOG_PARSE_TEMPLATE.substitute(log_content=log_content)
    
    @classmethod
    def format_retrieve_enhance(
        cls,
        error_type: str,
        affected_module: str,
        error_message: str,
        stack_trace: str
    ) -> str:
        """
        格式化检索增强 Prompt
        
        Args:
            error_type: 错误类型
            affected_module: 受影响模块
            error_message: 错误消息
            stack_trace: 堆栈信息
            
        Returns:
            格式化后的 Prompt
        """
        return cls.RETRIEVE_ENHANCE_TEMPLATE.substitute(
            error_type=error_type,
            affected_module=affected_module,
            error_message=error_message,
            stack_trace=stack_trace or "无"
        )
    
    @classmethod
    def format_reasoning(
        cls,
        error_type: str,
        error_level: str,
        affected_module: str,
        error_message: str,
        stack_trace: str,
        similar_cases: str
    ) -> str:
        """
        格式化原因推理 Prompt
        
        Args:
            error_type: 错误类型
            error_level: 错误级别
            affected_module: 受影响模块
            error_message: 错误消息
            stack_trace: 堆栈信息
            similar_cases: 相似案例
            
        Returns:
            格式化后的 Prompt
        """
        return cls.REASONING_TEMPLATE.substitute(
            error_type=error_type,
            error_level=error_level,
            affected_module=affected_module,
            error_message=error_message,
            stack_trace=stack_trace or "无",
            similar_cases=similar_cases
        )
    
    @classmethod
    def format_quick_diagnosis(cls, log_summary: str) -> str:
        """
        格式化快速诊断 Prompt
        
        Args:
            log_summary: 日志摘要
            
        Returns:
            格式化后的 Prompt
        """
        return cls.QUICK_DIAGNOSIS_TEMPLATE.substitute(log_summary=log_summary)
    
    @classmethod
    def format_report_generation(cls, analysis_result: Dict[str, Any]) -> str:
        """
        格式化报告生成 Prompt
        
        Args:
            analysis_result: 分析结果
            
        Returns:
            格式化后的 Prompt
        """
        import json
        return cls.REPORT_GENERATION_TEMPLATE.substitute(
            analysis_result=json.dumps(analysis_result, ensure_ascii=False, indent=2)
        )
    
    @classmethod
    def format_context_compression(
        cls,
        original_log: str,
        max_length: int = 2000
    ) -> str:
        """
        格式化上下文压缩 Prompt
        
        Args:
            original_log: 原始日志
            max_length: 最大长度
            
        Returns:
            格式化后的 Prompt
        """
        return cls.CONTEXT_COMPRESSION_TEMPLATE.substitute(
            original_log=original_log,
            max_length=max_length
        )
