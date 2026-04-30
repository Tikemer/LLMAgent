"""
分析推理工具
Agent 用于分析故障原因的工具
"""

import json
import time
from typing import Any, Dict, List, Optional

from loguru import logger

from src.config.prompts import PromptTemplates
from src.config.settings import Settings
from src.llm.openai_client import OpenAIClient
from src.models.analysis_result import (
    AnalysisResult,
    FixSuggestion,
    InvestigationStep,
    ProblemCategory,
    Severity,
    SimilarCase,
)


class AnalysisTool:
    """
    分析推理工具
    
    用于分析故障原因并生成排查建议
    """
    
    def __init__(self, settings: Optional[Settings] = None):
        """
        初始化分析工具
        
        Args:
            settings: 配置对象
        """
        self.settings = settings or Settings()
        self.llm = OpenAIClient(self.settings)
    
    def run(
        self,
        error_info: Dict[str, Any],
        similar_cases: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """
        执行故障分析
        
        Args:
            error_info: 错误信息字典
            similar_cases: 相似案例列表
            
        Returns:
            分析结果字典
        """
        logger.info("开始故障分析推理")
        start_time = time.time()
        
        try:
            # 构建 Prompt
            prompt = self._build_reasoning_prompt(error_info, similar_cases)
            
            # 调用 LLM
            response = self.llm.generate_with_retry(
                prompt,
                max_tokens=self.settings.max_tokens_per_request,
                temperature=0.3  # 使用较低温度以获得更确定的分析
            )
            
            # 解析结果
            result = self._parse_response(response)
            
            # 添加元数据
            result["analysis_time_ms"] = (time.time() - start_time) * 1000
            result["tokens_used"] = self.llm.count_tokens(prompt) + self.llm.count_tokens(response)
            
            logger.info(f"故障分析完成，耗时 {result['analysis_time_ms']:.2f}ms")
            
            return {
                "success": True,
                "result": result,
            }
            
        except Exception as e:
            logger.error(f"故障分析失败: {e}")
            return {
                "success": False,
                "error": str(e),
            }
    
    def quick_diagnosis(self, log_summary: str) -> Dict[str, Any]:
        """
        快速诊断
        
        对日志进行快速初步判断
        
        Args:
            log_summary: 日志摘要
            
        Returns:
            快速诊断结果
        """
        logger.info("执行快速诊断")
        
        try:
            prompt = PromptTemplates.format_quick_diagnosis(log_summary)
            
            response = self.llm.generate_with_retry(
                prompt,
                max_tokens=500,
                temperature=0.3
            )
            
            result = self._parse_json_response(response)
            
            return {
                "success": True,
                "diagnosis": result,
            }
            
        except Exception as e:
            logger.error(f"快速诊断失败: {e}")
            return {
                "success": False,
                "error": str(e),
            }
    
    def generate_report(
        self,
        analysis_result: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        生成分析报告
        
        Args:
            analysis_result: 分析结果
            
        Returns:
            报告生成结果
        """
        logger.info("生成分析报告")
        
        try:
            prompt = PromptTemplates.format_report_generation(analysis_result)
            
            response = self.llm.generate_with_retry(
                prompt,
                max_tokens=2000,
                temperature=0.5
            )
            
            return {
                "success": True,
                "report": response,
            }
            
        except Exception as e:
            logger.error(f"报告生成失败: {e}")
            return {
                "success": False,
                "error": str(e),
            }
    
    def _build_reasoning_prompt(
        self,
        error_info: Dict[str, Any],
        similar_cases: List[Dict[str, Any]]
    ) -> str:
        """
        构建推理 Prompt
        
        Args:
            error_info: 错误信息
            similar_cases: 相似案例
            
        Returns:
            Prompt 字符串
        """
        # 格式化相似案例
        cases_text = ""
        for i, case in enumerate(similar_cases[:3], 1):  # 最多使用 3 个案例
            cases_text += f"""
### 案例 {i}: {case.get('title', '未知')}
- 工单ID: {case.get('ticket_id', '')}
- 相似度: {case.get('similarity_score', 0):.2f}
- 问题描述: {case.get('description', '')[:300]}
- 根本原因: {case.get('root_cause', '未知')}
- 解决方案: {case.get('solution', '未知')}
"""
        
        # 构建 Prompt
        return PromptTemplates.format_reasoning(
            error_type=error_info.get("error_type", "未知"),
            error_level=error_info.get("level", "ERROR"),
            affected_module=error_info.get("module", "未知"),
            error_message=error_info.get("message", ""),
            stack_trace=error_info.get("stack_trace", ""),
            similar_cases=cases_text or "无相似历史案例"
        )
    
    def _parse_response(self, response: str) -> Dict[str, Any]:
        """
        解析 LLM 响应
        
        Args:
            response: LLM 响应文本
            
        Returns:
            解析后的结果字典
        """
        # 尝试解析 JSON
        result = self._parse_json_response(response)
        
        if result:
            return result
        
        # 如果无法解析 JSON，返回原始响应
        return {
            "raw_response": response,
            "parse_error": "无法解析为 JSON 格式"
        }
    
    def _parse_json_response(self, response: str) -> Optional[Dict[str, Any]]:
        """
        解析 JSON 响应
        
        Args:
            response: 响应文本
            
        Returns:
            解析后的字典，失败返回 None
        """
        # 尝试提取 JSON
        try:
            # 直接解析
            return json.loads(response)
        except json.JSONDecodeError:
            pass
        
        # 尝试提取 JSON 块
        import re
        
        json_pattern = r"```(?:json)?\s*([\s\S]*?)\s*```"
        matches = re.findall(json_pattern, response)
        
        for match in matches:
            try:
                return json.loads(match)
            except json.JSONDecodeError:
                continue
        
        # 尝试查找 JSON 对象
        json_obj_pattern = r"\{[\s\S]*\}"
        matches = re.findall(json_obj_pattern, response)
        
        for match in matches:
            try:
                return json.loads(match)
            except json.JSONDecodeError:
                continue
        
        return None
    
    def compress_context(
        self,
        log_content: str,
        max_length: int = 2000
    ) -> str:
        """
        压缩日志上下文
        
        Args:
            log_content: 原始日志内容
            max_length: 最大长度
            
        Returns:
            压缩后的日志内容
        """
        if len(log_content) <= max_length:
            return log_content
        
        prompt = PromptTemplates.format_context_compression(
            log_content,
            max_length
        )
        
        try:
            return self.llm.generate_with_retry(
                prompt,
                max_tokens=max_length,
                temperature=0.3
            )
        except Exception as e:
            logger.warning(f"上下文压缩失败: {e}")
            # 简单截断
            return log_content[:max_length] + "..."
