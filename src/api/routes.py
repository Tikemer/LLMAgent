"""
API 路由
定义所有的 API 端点
"""

from datetime import datetime
from typing import Dict

from fastapi import APIRouter, Depends, HTTPException, status
from loguru import logger

from src import __version__
from src.agent.orchestrator import AgentOrchestrator
from src.api.dependencies import (
    get_agent,
    get_document_loader,
    get_llm_client,
    get_retriever,
    get_settings_cached,
    get_vector_store,
)
from src.api.schemas import (
    AddTicketRequest,
    AddTicketResponse,
    AnalyzeRequest,
    AnalyzeResponse,
    HealthResponse,
    QuickDiagnosisRequest,
    QuickDiagnosisResponse,
    SearchRequest,
    SearchResponse,
    StatsResponse,
)
from src.config.settings import Settings
from src.llm.openai_client import OpenAIClient
from src.models.ticket import HistoricalTicket, TicketPriority, TicketStatus
from src.rag.document_loader import DocumentLoader
from src.rag.retriever import RAGRetriever
from src.rag.vector_store import VectorStore

# 创建路由器
router = APIRouter()


@router.get(
    "/health",
    response_model=HealthResponse,
    summary="健康检查",
    description="检查服务是否正常运行"
)
async def health_check() -> HealthResponse:
    """
    健康检查端点
    
    Returns:
        健康状态
    """
    return HealthResponse(
        status="healthy",
        version=__version__,
        timestamp=datetime.now(),
        components={
            "api": "ok",
            "llm": "ok",
            "vector_store": "ok",
        }
    )


@router.post(
    "/analyze",
    response_model=AnalyzeResponse,
    summary="日志分析",
    description="分析日志内容，定位问题并提供修复建议"
)
async def analyze_logs(
    request: AnalyzeRequest,
    agent: AgentOrchestrator = Depends(get_agent)
) -> AnalyzeResponse:
    """
    日志分析端点
    
    Args:
        request: 分析请求
        agent: Agent 协调器
        
    Returns:
        分析结果
    """
    logger.info(f"收到日志分析请求，快速模式: {request.quick_mode}")
    
    try:
        if request.quick_mode:
            # 快速分析
            result = agent.quick_analyze(request.log_content)
            
            return AnalyzeResponse(
                success=True,
                severity=result.get("diagnosis", {}).get("severity"),
                category=result.get("diagnosis", {}).get("category"),
                possible_causes=[result.get("diagnosis", {}).get("quick_fix", "")],
                confidence_score=0.5,
            )
        else:
            # 完整分析
            result = agent.analyze(request.log_content)
            
            return AnalyzeResponse(
                success=True,
                error_type=result.error_type,
                error_level=result.error_level,
                affected_module=result.affected_module,
                severity=result.severity.value,
                category=result.category.value,
                possible_causes=result.possible_causes,
                similar_cases=[
                    {
                        "ticket_id": case.ticket_id,
                        "title": case.title,
                        "similarity_score": case.similarity_score,
                        "solution": case.solution,
                    }
                    for case in result.similar_cases
                ],
                investigation_steps=[
                    {
                        "step": step.step_number,
                        "description": step.description,
                    }
                    for step in result.investigation_steps
                ],
                fix_suggestions=[
                    {
                        "priority": sug.priority,
                        "description": sug.description,
                    }
                    for sug in result.fix_suggestions
                ],
                confidence_score=result.confidence_score,
                analysis_time_ms=result.analysis_time_ms,
                tokens_used=result.tokens_used,
            )
            
    except Exception as e:
        logger.error(f"日志分析失败: {e}")
        return AnalyzeResponse(
            success=False,
            error=str(e)
        )


@router.post(
    "/quick-diagnosis",
    response_model=QuickDiagnosisResponse,
    summary="快速诊断",
    description="快速诊断日志问题"
)
async def quick_diagnosis(
    request: QuickDiagnosisRequest,
    agent: AgentOrchestrator = Depends(get_agent)
) -> QuickDiagnosisResponse:
    """
    快速诊断端点
    
    Args:
        request: 诊断请求
        agent: Agent 协调器
        
    Returns:
        诊断结果
    """
    logger.info("收到快速诊断请求")
    
    try:
        result = agent.quick_analyze(request.log_content)
        
        return QuickDiagnosisResponse(
            success=True,
            severity=result.get("diagnosis", {}).get("severity"),
            category=result.get("diagnosis", {}).get("category"),
            needs_deep_analysis=result.get("diagnosis", {}).get("needs_deep_analysis", False),
            quick_fix=result.get("diagnosis", {}).get("quick_fix"),
            key_info=result.get("key_info"),
        )
        
    except Exception as e:
        logger.error(f"快速诊断失败: {e}")
        return QuickDiagnosisResponse(
            success=False,
        )


@router.post(
    "/tickets",
    response_model=AddTicketResponse,
    summary="添加工单",
    description="添加历史工单到向量数据库"
)
async def add_ticket(
    request: AddTicketRequest,
    document_loader: DocumentLoader = Depends(get_document_loader)
) -> AddTicketResponse:
    """
    添加工单端点
    
    Args:
        request: 添加工单请求
        document_loader: 文档加载器
        
    Returns:
        添加结果
    """
    logger.info(f"收到添加工单请求: {request.ticket_id}")
    
    try:
        # 创建工单对象
        ticket = HistoricalTicket(
            ticket_id=request.ticket_id,
            title=request.title,
            description=request.description,
            error_type=request.error_type,
            affected_module=request.affected_module,
            root_cause=request.root_cause,
            solution=request.solution,
            related_logs=request.related_logs,
            tags=request.tags,
            status=TicketStatus.RESOLVED,
            priority=TicketPriority.P2,
            occurred_at=datetime.now(),
        )
        
        # 加载到向量存储
        loaded = document_loader.load_tickets([ticket])
        
        if loaded > 0:
            return AddTicketResponse(
                success=True,
                ticket_id=request.ticket_id,
                message="工单添加成功"
            )
        else:
            return AddTicketResponse(
                success=False,
                ticket_id=request.ticket_id,
                message="工单添加失败"
            )
            
    except Exception as e:
        logger.error(f"添加工单失败: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e)
        )


@router.post(
    "/search",
    response_model=SearchResponse,
    summary="案例检索",
    description="检索相似的历史案例"
)
async def search_cases(
    request: SearchRequest,
    retriever: RAGRetriever = Depends(get_retriever)
) -> SearchResponse:
    """
    案例检索端点
    
    Args:
        request: 检索请求
        retriever: 检索器
        
    Returns:
        检索结果
    """
    logger.info(f"收到案例检索请求: {request.query[:100]}")
    
    try:
        results = retriever.search_similar(
            query=request.query,
            top_k=request.top_k,
            min_score=request.min_score
        )
        
        return SearchResponse(
            success=True,
            query=request.query,
            total_results=len(results),
            results=[
                {
                    "ticket_id": r.ticket_id,
                    "title": r.title,
                    "description": r.description,
                    "solution": r.solution,
                    "similarity_score": r.similarity_score,
                }
                for r in results
            ]
        )
        
    except Exception as e:
        logger.error(f"案例检索失败: {e}")
        return SearchResponse(
            success=False,
            query=request.query,
        )


@router.get(
    "/stats",
    response_model=StatsResponse,
    summary="统计信息",
    description="获取系统统计信息"
)
async def get_stats(
    vector_store: VectorStore = Depends(get_vector_store),
    llm_client: OpenAIClient = Depends(get_llm_client),
    retriever: RAGRetriever = Depends(get_retriever)
) -> StatsResponse:
    """
    统计信息端点
    
    Args:
        vector_store: 向量存储
        llm_client: LLM 客户端
        retriever: 检索器
        
    Returns:
        统计信息
    """
    return StatsResponse(
        vector_store=vector_store.get_collection_stats(),
        llm=llm_client.get_stats(),
        agent={
            "state": "idle",
        }
    )


@router.delete(
    "/tickets/{ticket_id}",
    summary="删除工单",
    description="从向量数据库删除工单"
)
async def delete_ticket(
    ticket_id: str,
    document_loader: DocumentLoader = Depends(get_document_loader)
) -> Dict[str, str]:
    """
    删除工单端点
    
    Args:
        ticket_id: 工单 ID
        document_loader: 文档加载器
        
    Returns:
        删除结果
    """
    logger.info(f"收到删除工单请求: {ticket_id}")
    
    try:
        document_loader.delete_ticket(ticket_id)
        return {"message": f"工单 {ticket_id} 已删除"}
        
    except Exception as e:
        logger.error(f"删除工单失败: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e)
        )


@router.post(
    "/tickets/batch",
    summary="批量添加工单",
    description="批量添加历史工单"
)
async def batch_add_tickets(
    tickets: list[AddTicketRequest],
    document_loader: DocumentLoader = Depends(get_document_loader)
) -> Dict[str, int]:
    """
    批量添加工单端点
    
    Args:
        tickets: 工单列表
        document_loader: 文档加载器
        
    Returns:
        添加结果
    """
    logger.info(f"收到批量添加工单请求，数量: {len(tickets)}")
    
    try:
        ticket_objects = []
        for t in tickets:
            ticket_objects.append(
                HistoricalTicket(
                    ticket_id=t.ticket_id,
                    title=t.title,
                    description=t.description,
                    error_type=t.error_type,
                    affected_module=t.affected_module,
                    root_cause=t.root_cause,
                    solution=t.solution,
                    related_logs=t.related_logs,
                    tags=t.tags,
                    status=TicketStatus.RESOLVED,
                    priority=TicketPriority.P2,
                    occurred_at=datetime.now(),
                )
            )
        
        loaded = document_loader.load_tickets(ticket_objects)
        
        return {
            "total": len(tickets),
            "loaded": loaded,
        }
        
    except Exception as e:
        logger.error(f"批量添加工单失败: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e)
        )
