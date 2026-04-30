"""
初始化向量数据库
加载示例历史工单数据
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from loguru import logger

from src.config.settings import get_settings
from src.rag.document_loader import DocumentLoader, create_sample_tickets


def main() -> None:
    """
    初始化向量数据库
    """
    logger.info("开始初始化向量数据库...")
    
    # 加载配置
    settings = get_settings()
    
    # 创建文档加载器
    document_loader = DocumentLoader(settings)
    
    # 检查现有数据
    current_count = document_loader.get_loaded_count()
    logger.info(f"当前向量数据库中有 {current_count} 条记录")
    
    # 加载示例数据
    logger.info("加载示例历史工单数据...")
    sample_tickets = create_sample_tickets()
    
    loaded = document_loader.load_from_dict_list(sample_tickets)
    
    logger.info(f"成功加载 {loaded} 条示例工单")
    logger.info(f"向量数据库现有 {document_loader.get_loaded_count()} 条记录")
    
    # 测试检索
    logger.info("测试检索功能...")
    from src.rag.retriever import RAGRetriever
    
    retriever = RAGRetriever(settings)
    results = retriever.search_similar("数据库连接超时", top_k=3)
    
    logger.info(f"测试检索完成，找到 {len(results)} 条相似案例")
    for result in results:
        logger.info(f"  - {result.title} (相似度: {result.similarity_score:.2f})")
    
    logger.info("向量数据库初始化完成！")


if __name__ == "__main__":
    main()
