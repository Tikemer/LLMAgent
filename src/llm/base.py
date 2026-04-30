"""
LLM 基类
定义 LLM 客户端的接口规范
"""

from abc import ABC, abstractmethod
from typing import Any, Dict, List, Optional


class BaseLLM(ABC):
    """
    LLM 客户端抽象基类
    
    所有 LLM 客户端必须继承此类并实现相关方法
    """
    
    @abstractmethod
    def generate(
        self,
        prompt: str,
        max_tokens: Optional[int] = None,
        temperature: float = 0.7,
        **kwargs
    ) -> str:
        """
        生成文本
        
        Args:
            prompt: 输入提示
            max_tokens: 最大生成 Token 数
            temperature: 温度参数
            **kwargs: 其他参数
            
        Returns:
            生成的文本
        """
        pass
    
    @abstractmethod
    async def agenerate(
        self,
        prompt: str,
        max_tokens: Optional[int] = None,
        temperature: float = 0.7,
        **kwargs
    ) -> str:
        """
        异步生成文本
        
        Args:
            prompt: 输入提示
            max_tokens: 最大生成 Token 数
            temperature: 温度参数
            **kwargs: 其他参数
            
        Returns:
            生成的文本
        """
        pass
    
    @abstractmethod
    def chat(
        self,
        messages: List[Dict[str, str]],
        max_tokens: Optional[int] = None,
        temperature: float = 0.7,
        **kwargs
    ) -> str:
        """
        对话生成
        
        Args:
            messages: 消息列表
            max_tokens: 最大生成 Token 数
            temperature: 温度参数
            **kwargs: 其他参数
            
        Returns:
            生成的文本
        """
        pass
    
    @abstractmethod
    async def achat(
        self,
        messages: List[Dict[str, str]],
        max_tokens: Optional[int] = None,
        temperature: float = 0.7,
        **kwargs
    ) -> str:
        """
        异步对话生成
        
        Args:
            messages: 消息列表
            max_tokens: 最大生成 Token 数
            temperature: 温度参数
            **kwargs: 其他参数
            
        Returns:
            生成的文本
        """
        pass
    
    @abstractmethod
    def count_tokens(self, text: str) -> int:
        """
        计算 Token 数量
        
        Args:
            text: 文本内容
            
        Returns:
            Token 数量
        """
        pass
    
    @property
    @abstractmethod
    def model_name(self) -> str:
        """
        获取模型名称
        
        Returns:
            模型名称
        """
        pass
    
    @property
    @abstractmethod
    def max_context_length(self) -> int:
        """
        获取最大上下文长度
        
        Returns:
            最大上下文长度
        """
        pass
