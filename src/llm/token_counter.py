"""
Token 计数器
用于计算文本的 Token 数量
"""

from typing import Dict, List, Optional

import tiktoken
from loguru import logger


class TokenCounter:
    """
    Token 计数器
    
    使用 tiktoken 计算文本的 Token 数量
    """
    
    # 模型到编码器的映射
    MODEL_ENCODING_MAP = {
        "gpt-4": "cl100k_base",
        "gpt-4-32k": "cl100k_base",
        "gpt-4-turbo": "cl100k_base",
        "gpt-4-turbo-preview": "cl100k_base",
        "gpt-4o": "cl100k_base",
        "gpt-4o-mini": "cl100k_base",
        "gpt-3.5-turbo": "cl100k_base",
        "gpt-3.5-turbo-16k": "cl100k_base",
        "text-embedding-ada-002": "cl100k_base",
        "text-embedding-3-small": "cl100k_base",
        "text-embedding-3-large": "cl100k_base",
    }
    
    def __init__(self, model: str = "gpt-4-turbo-preview"):
        """
        初始化 Token 计数器
        
        Args:
            model: 模型名称
        """
        self.model = model
        self._encoding = self._get_encoding(model)
    
    def _get_encoding(self, model: str):
        """
        获取编码器
        
        Args:
            model: 模型名称
            
        Returns:
            tiktoken 编码器
        """
        encoding_name = self.MODEL_ENCODING_MAP.get(model, "cl100k_base")
        
        try:
            return tiktoken.get_encoding(encoding_name)
        except Exception as e:
            logger.warning(f"获取编码器失败: {e}，使用默认编码器")
            return tiktoken.get_encoding("cl100k_base")
    
    def count(self, text: str) -> int:
        """
        计算文本的 Token 数量
        
        Args:
            text: 文本内容
            
        Returns:
            Token 数量
        """
        if not text:
            return 0
        
        return len(self._encoding.encode(text))
    
    def count_messages(self, messages: List[Dict[str, str]]) -> int:
        """
        计算消息列表的 Token 数量
        
        参考 OpenAI 的计算方式：
        https://cookbook.openai.com/examples/how_to_count_tokens_with_tiktoken
        
        Args:
            messages: 消息列表
            
        Returns:
            Token 数量
        """
        if not messages:
            return 0
        
        # 每条消息的额外 Token 数
        tokens_per_message = 3  # role, content, separator
        tokens_per_name = 1     # name 字段
        
        total_tokens = 0
        
        for message in messages:
            total_tokens += tokens_per_message
            
            for key, value in message.items():
                total_tokens += self.count(str(value))
                
                if key == "name":
                    total_tokens += tokens_per_name
        
        # 消息列表的额外 Token
        total_tokens += 3  # assistant priming
        
        return total_tokens
    
    def truncate_text(
        self,
        text: str,
        max_tokens: int,
        suffix: str = "..."
    ) -> str:
        """
        截断文本到指定 Token 数量
        
        Args:
            text: 原始文本
            max_tokens: 最大 Token 数
            suffix: 截断后缀
            
        Returns:
            截断后的文本
        """
        if not text:
            return text
        
        tokens = self._encoding.encode(text)
        
        if len(tokens) <= max_tokens:
            return text
        
        # 截断 Token 并解码
        truncated_tokens = tokens[:max_tokens - len(suffix)]
        truncated_text = self._encoding.decode(truncated_tokens)
        
        return truncated_text + suffix
    
    def split_text_by_tokens(
        self,
        text: str,
        max_tokens: int,
        overlap: int = 0
    ) -> List[str]:
        """
        按 Token 数量分割文本
        
        Args:
            text: 原始文本
            max_tokens: 每段最大 Token 数
            overlap: 重叠 Token 数
            
        Returns:
            分割后的文本列表
        """
        if not text:
            return []
        
        tokens = self._encoding.encode(text)
        
        if len(tokens) <= max_tokens:
            return [text]
        
        chunks = []
        start = 0
        
        while start < len(tokens):
            end = min(start + max_tokens, len(tokens))
            chunk_tokens = tokens[start:end]
            chunk_text = self._encoding.decode(chunk_tokens)
            chunks.append(chunk_text)
            
            # 移动到下一个块，考虑重叠
            start = end - overlap if overlap > 0 else end
        
        return chunks
    
    def estimate_cost(
        self,
        input_tokens: int,
        output_tokens: int,
        model: Optional[str] = None
    ) -> float:
        """
        估算成本（美元）
        
        Args:
            input_tokens: 输入 Token 数
            output_tokens: 输出 Token 数
            model: 模型名称
            
        Returns:
            预估成本（美元）
        """
        # 价格表（每 1K Token，美元）
        # 更新时间：2024-01
        pricing = {
            "gpt-4": {"input": 0.03, "output": 0.06},
            "gpt-4-32k": {"input": 0.06, "output": 0.12},
            "gpt-4-turbo": {"input": 0.01, "output": 0.03},
            "gpt-4-turbo-preview": {"input": 0.01, "output": 0.03},
            "gpt-4o": {"input": 0.005, "output": 0.015},
            "gpt-4o-mini": {"input": 0.00015, "output": 0.0006},
            "gpt-3.5-turbo": {"input": 0.0005, "output": 0.0015},
        }
        
        model = model or self.model
        
        # 查找价格
        model_pricing = None
        for model_name, price in pricing.items():
            if model.startswith(model_name):
                model_pricing = price
                break
        
        if not model_pricing:
            # 默认使用 GPT-4 Turbo 价格
            model_pricing = {"input": 0.01, "output": 0.03}
        
        # 计算成本
        input_cost = (input_tokens / 1000) * model_pricing["input"]
        output_cost = (output_tokens / 1000) * model_pricing["output"]
        
        return input_cost + output_cost
    
    def get_token_budget(
        self,
        total_budget: int,
        messages: List[Dict[str, str]],
        reserved_for_output: int = 1000
    ) -> int:
        """
        计算可用于内容的 Token 预算
        
        Args:
            total_budget: 总 Token 预算
            messages: 消息列表
            reserved_for_output: 为输出预留的 Token 数
            
        Returns:
            可用的 Token 预算
        """
        # 计算消息占用的 Token
        message_tokens = self.count_messages(messages)
        
        # 计算可用预算
        available = total_budget - message_tokens - reserved_for_output
        
        return max(0, available)
