"""
Agent 协调器
协调多个工具完成日志分析任务
"""

import asyncio
import time
from datetime import datetime
from enum import Enum
from typing import Any, Dict, List, Optional

from loguru import logger

from src.agent.tools.log_parse_tool import LogParseTool
from src.agent.tools.search_tool import SearchTool
from src.agent.tools.analysis_tool import AnalysisTool
from src.config.settings import Settings
from src.models.analysis_result import (
    AnalysisResult,
    FixSuggestion,
    InvestigationStep,
    ProblemCategory,
    Severity,
    SimilarCase,
)


class AgentState(str, Enum):
    """
    Agent 状态枚举
    """
    IDLE = "idle"
    PARSING = "parsing"
    RETRIEVING = "retrieving"
    REASONING = "reasoning"
    COMPLETED = "completed"
    FAILED = "failed"


class AgentOrchestrator:
    """
    Agent 协调器
    
    协调日志解析、案例检索、原因推理等多个步骤
    """
    
    def __init__(self, settings: Optional[Settings] = None):
        """
        初始化 Agent 协调器
        
        Args:
            settings: 配置对象
        """
        self.settings = settings or Settings()
        
        # 初始化工具
        self.log_parse_tool = LogParseTool()
        self.search_tool = SearchTool(self.settings)
        self.analysis_tool = AnalysisTool(self.settings)
        
        # 状态
        self.state = AgentState.IDLE
        self._last_result: Optional[AnalysisResult] = None
    
    def analyze(self, log_content: str) -> AnalysisResult:
        """
        执行日志分析
        
        Args:
            log_content: 原始日志内容
            
        Returns:
            分析结果
        """
        logger.info("开始执行日志分析")
        start_time = time.time()
        
        try:
            # 步骤 1: 日志解析
            self.state = AgentState.PARSING
            parse_result = self._parse_logs(log_content)
            
            if not parse_result.get("success"):
                raise ValueError("日志解析失败")
            
            error_info = parse_result.get("key_info", {})
            
            # 步骤 2: 相似案例检索
            self.state = AgentState.RETRIEVING
            search_result = self._retrieve_similar_cases(error_info)
            similar_cases = search_result.get("results", [])
            
            # 步骤 3: 原因推理
            self.state = AgentState.REASONING
            analysis_result = self._analyze_error(error_info, similar_cases)
            
            # 构建最终结果
            result = self._build_result(
                error_info=error_info,
                similar_cases=similar_cases,
                analysis_result=analysis_result,
                elapsed_time=(time.time() - start_time) * 1000
            )
            
            self.state = AgentState.COMPLETED
            self._last_result = result
            
            logger.info(f"日志分析完成，总耗时 {result.analysis_time_ms:.2f}ms")
            
            return result
            
        except Exception as e:
            self.state = AgentState.FAILED
            logger.error(f"日志分析失败: {e}")
            
            # 返回错误结果
            return AnalysisResult(
                error_type="AnalysisError",
                error_level="ERROR",
                affected_module="unknown",
                severity=Severity.UNKNOWN,
                category=ProblemCategory.UNKNOWN,
                possible_causes=[f"分析过程出错: {str(e)}"],
                confidence_score=0.0,
                analysis_time_ms=(time.time() - start_time) * 1000,
            )
    
    async def analyze_async(self, log_content: str) -> AnalysisResult:
        """
        异步执行日志分析
        
        Args:
            log_content: 原始日志内容
            
        Returns:
            分析结果
        """
        return await asyncio.to_thread(self.analyze, log_content)
    
    def quick_analyze(self, log_content: str) -> Dict[str, Any]:
        """
        快速分析（仅执行快速诊断）
        
        Args:
            log_content: 原始日志内容
            
        Returns:
            快速分析结果
        """
        logger.info("执行快速分析")
        
        # 提取关键信息
        key_info = self.log_parse_tool.extract_key_info(log_content)
        
        # 快速诊断
        if key_info.get("has_error"):
            diagnosis = self.analysis_tool.quick_diagnosis(
                key_info.get("message", "")
            )
        else:
            diagnosis = {
                "success": True,
                "diagnosis": {
                    "severity": "low",
                    "category": "information",
                    "needs_deep_analysis": False,
                    "quick_fix": "无需处理"
                }
            }
        
        return {
            "key_info": key_info,
            "diagnosis": diagnosis.get("diagnosis", {}),
        }
    
    def _parse_logs(self, log_content: str) -> Dict[str, Any]:
        """
        解析日志
        
        Args:
            log_content: 原始日志内容
            
        Returns:
            解析结果
        """
        logger.info("步骤 1: 解析日志")
        
        # 执行解析
        parse_result = self.log_parse_tool.run(log_content)
        
        # 提取关键信息
        key_info = self.log_parse_tool.extract_key_info(log_content)
        
        return {
            "success": parse_result.get("success", False),
            "parse_result": parse_result,
            "key_info": key_info,
        }
    
    def _retrieve_similar_cases(
        self,
        error_info: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        检索相似案例
        
        Args:
            error_info: 错误信息
            
        Returns:
            检索结果
        """
        logger.info("步骤 2: 检索相似案例")
        
        # 构建查询
        queries = []
        
        if error_info.get("error_type"):
            queries.append(f"错误类型: {error_info['error_type']}")
        
        if error_info.get("module"):
            queries.append(f"模块: {error_info['module']}")
        
        if error_info.get("message"):
            # 使用消息的前 100 个字符
            queries.append(error_info["message"][:100])
        
        if not queries:
            return {"success": False, "results": []}
        
        # 执行多查询检索
        return self.search_tool.multi_query_search(
            queries=queries,
            top_k=self.settings.retrieval_top_k
        )
    
    def _analyze_error(
        self,
        error_info: Dict[str, Any],
        similar_cases: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """
        分析错误原因
        
        Args:
            error_info: 错误信息
            similar_cases: 相似案例
            
        Returns:
            分析结果
        """
        logger.info("步骤 3: 分析错误原因")
        
        return self.analysis_tool.run(error_info, similar_cases)
    
    def _build_result(
        self,
        error_info: Dict[str, Any],
        similar_cases: List[Dict[str, Any]],
        analysis_result: Dict[str, Any],
        elapsed_time: float
    ) -> AnalysisResult:
        """
        构建最终结果
        
        Args:
            error_info: 错误信息
            similar_cases: 相似案例
            analysis_result: 分析结果
            elapsed_time: 耗时
            
        Returns:
            分析结果对象
        """
        result_data = analysis_result.get("result", {})
        
        # 解析严重程度
        severity_str = result_data.get("severity", "unknown").lower()
        severity = Severity(severity_str) if severity_str in [s.value for s in Severity] else Severity.UNKNOWN
        
        # 解析问题类别
        category_str = result_data.get("category", "unknown").lower()
        category = ProblemCategory(category_str) if category_str in [c.value for c in ProblemCategory] else ProblemCategory.UNKNOWN
        
        # 构建相似案例列表
        similar_case_objects = []
        for case in similar_cases[:5]:
            similar_case_objects.append(
                SimilarCase(
                    ticket_id=case.get("ticket_id", ""),
                    title=case.get("title", ""),
                    description=case.get("description", ""),
                    solution=case.get("solution", ""),
                    similarity_score=case.get("similarity_score", 0.0),
                    root_cause=case.get("root_cause"),
                    affected_module=case.get("affected_module"),
                    error_type=case.get("error_type"),
                )
            )
        
        # 构建排查步骤
        investigation_steps = []
        for i, step in enumerate(result_data.get("investigation_steps", []), 1):
            if isinstance(step, dict):
                investigation_steps.append(
                    InvestigationStep(
                        step_number=i,
                        description=step.get("description", str(step)),
                        expected_result=step.get("expected_result"),
                    )
                )
            else:
                investigation_steps.append(
                    InvestigationStep(
                        step_number=i,
                        description=str(step),
                    )
                )
        
        # 构建修复建议
        fix_suggestions = []
        for i, sug in enumerate(result_data.get("fix_suggestions", []), 1):
            if isinstance(sug, dict):
                fix_suggestions.append(
                    FixSuggestion(
                        priority=i,
                        description=sug.get("description", str(sug)),
                        action_type=sug.get("action_type", "unknown"),
                        detailed_steps=sug.get("detailed_steps", []),
                        risk_level=sug.get("risk_level", "low"),
                    )
                )
            else:
                fix_suggestions.append(
                    FixSuggestion(
                        priority=i,
                        description=str(sug),
                        action_type="unknown",
                    )
                )
        
        return AnalysisResult(
            error_type=error_info.get("error_type", "Unknown"),
            error_level=error_info.get("level", "ERROR"),
            affected_module=error_info.get("module", "unknown"),
            severity=severity,
            category=category,
            possible_causes=result_data.get("possible_causes", []),
            similar_cases=similar_case_objects,
            investigation_steps=investigation_steps,
            fix_suggestions=fix_suggestions,
            confidence_score=result_data.get("confidence_score", 0.5),
            analysis_time_ms=elapsed_time,
            tokens_used=analysis_result.get("result", {}).get("tokens_used", 0),
            raw_error_message=error_info.get("message"),
            stack_trace=error_info.get("stack_trace"),
        )
    
    def get_state(self) -> AgentState:
        """
        获取当前状态
        
        Returns:
            当前状态
        """
        return self.state
    
    def get_last_result(self) -> Optional[AnalysisResult]:
        """
        获取最后一次分析结果
        
        Returns:
            分析结果
        """
        return self._last_result
