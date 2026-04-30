"""
加载历史数据
从文件加载历史工单数据到向量数据库
"""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from loguru import logger

from src.config.settings import get_settings
from src.rag.document_loader import DocumentLoader


def load_from_json_file(file_path: str) -> None:
    """
    从 JSON 文件加载历史工单
    
    Args:
        file_path: JSON 文件路径
    """
    logger.info(f"从 {file_path} 加载历史工单...")
    
    settings = get_settings()
    document_loader = DocumentLoader(settings)
    
    loaded = document_loader.load_tickets_from_json(file_path)
    
    logger.info(f"成功加载 {loaded} 条工单")


def load_from_directory(directory: str) -> None:
    """
    从目录加载历史工单
    
    Args:
        directory: 目录路径
    """
    logger.info(f"从目录 {directory} 加载历史工单...")
    
    settings = get_settings()
    document_loader = DocumentLoader(settings)
    
    loaded = document_loader.load_tickets_from_directory(directory)
    
    logger.info(f"成功加载 {loaded} 条工单")


def main() -> None:
    """
    主函数
    """
    import argparse
    
    parser = argparse.ArgumentParser(description="加载历史工单数据")
    parser.add_argument(
        "--file",
        "-f",
        type=str,
        help="JSON 文件路径"
    )
    parser.add_argument(
        "--dir",
        "-d",
        type=str,
        help="目录路径"
    )
    
    args = parser.parse_args()
    
    if args.file:
        load_from_json_file(args.file)
    elif args.dir:
        load_from_directory(args.dir)
    else:
        # 默认加载示例数据目录
        settings = get_settings()
        load_from_directory(str(settings.historical_tickets_path))


if __name__ == "__main__":
    main()
