"""
OpenAI 客户端封装
提供 OpenAI API 的调用接口
"""

import time
from typing import Any, Dict, List, Optional

from openai import OpenAI, AsyncOpenAI
from openai import RateLimitError, APIError, APIConnectionError
from loguru import logger

from src.config.settings import Settings
from src.llm.base import BaseLLM
from src.llm.token_counter import TokenCounter


class OpenAIClient(BaseLLM):
    """
    OpenAI 客户端封装类
    
    提供 OpenAI API 的调用接口，支持同步和异步调用
    """
    
    # 模型上下文长度映射
    MODEL_CONTEXT_LENGTHS = {
        "gpt-4": 8192,
        "gpt-4-32k": 32768,
        "gpt-4-turbo-preview": 128000,
        "gpt-4-turbo": 128000,
        "gpt-4o": 128000,
        "gpt-4o-mini": 128000,
        "gpt-3.5-turbo": 16385,
        "gpt-3.5-turbo-16k": 16385,
    }
    
    def __init__(self, settings: Optional[Settings] = None):
        """
        初始化 OpenAI 客户端
        
        Args:
            settings: 配置对象
        """
        self.settings = settings or Settings()
        self.token_counter = TokenCounter(self.settings.openai_model)
        
        # 初始化客户端
        self._client = OpenAI(
            api_key=self.settings.openai_api_key,
            base_url=self.settings.openai_api_base,
        )
        
        self._async_client = AsyncOpenAI(
            api_key=self.settings.openai_api_key,
            base_url=self.settings.openai_api_base,
        )
        
        # 统计信息
        self._total_tokens_used = 0
        self._request_count = 0
    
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
        return self.chat(
            messages=[{"role": "user", "content": prompt}],
            max_tokens=max_tokens,
            temperature=temperature,
            **kwargs
        )
    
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
        return await self.achat(
            messages=[{"role": "user", "content": prompt}],
            max_tokens=max_tokens,
            temperature=temperature,
            **kwargs
        )
    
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
        max_tokens = max_tokens or self.settings.max_tokens_per_request
        
        try:
            response = self._client.chat.completions.create(
                model=self.settings.openai_model,
                messages=messages,
                max_tokens=max_tokens,
                temperature=temperature,
                **kwargs
            )
            
            # 更新统计
            self._update_stats(response.usage)
            
            return response.choices[0].message.content
            
        except RateLimitError as e:
            logger.error(f"API 限流: {e}")
            raise
        except APIConnectionError as e:
            logger.error(f"API 连接错误: {e}")
            raise
        except APIError as e:
            logger.error(f"API 错误: {e}")
            raise
    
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
        max_tokens = max_tokens or self.settings.max_tokens_per_request
        
        try:
            response = await self._async_client.chat.completions.create(
                model=self.settings.openai_model,
                messages=messages,
                max_tokens=max_tokens,
                temperature=temperature,
                **kwargs
            )
            
            # 更新统计
            self._update_stats(response.usage)
            
            return response.choices[0].message.content
            
        except RateLimitError as e:
            logger.error(f"API 限流: {e}")
            raise
        except APIConnectionError as e:
            logger.error(f"API 连接错误: {e}")
            raise
        except APIError as e:
            logger.error(f"API 错误: {e}")
            raise
    
    def generate_with_retry(
        self,
        prompt: str,
        max_retries: int = 3,
        retry_delay: float = 1.0,
        **kwargs
    ) -> str:
        """
        带重试的生成
        
        Args:
            prompt: 输入提示
            max_retries: 最大重试次数
            retry_delay: 重试延迟（秒）
            **kwargs: 其他参数
            
        Returns:
            生成的文本
        """
        last_error = None
        
        for attempt in range(max_retries):
            try:
                return self.generate(prompt, **kwargs)
            except (RateLimitError, APIConnectionError) as e:
                last_error = e
                if attempt < max_retries - 1:
                    wait_time = retry_delay * (2 ** attempt)
                    logger.warning(f"请求失败，{wait_time}秒后重试（{attempt + 1}/{max_retries}）")
                    time.sleep(wait_time)
        
        raise last_error
    
    async def agenerate_with_retry(
        self,
        prompt: str,
        max_retries: int = 3,
        retry_delay: float = 1.0,
        **kwargs
    ) -> str:
        """
        带重试的异步生成
        
        Args:
            prompt: 输入提示
            max_retries: 最大重试次数
            retry_delay: 重试延迟（秒）
            **kwargs: 其他参数
            
        Returns:
            生成的文本
        """
        import asyncio
        
        last_error = None
        
        for attempt in range(max_retries):
            try:
                return await self.agenerate(prompt, **kwargs)
            except (RateLimitError, APIConnectionError) as e:
                last_error = e
                if attempt < max_retries - 1:
                    wait_time = retry_delay * (2 ** attempt)
                    logger.warning(f"请求失败，{wait_time}秒后重试（{attempt + 1}/{max_retries}）")
                    await asyncio.sleep(wait_time)
        
        raise last_error
    
    def count_tokens(self, text: str) -> int:
        """
        计算 Token 数量
        
        Args:
            text: 文本内容
            
        Returns:
            Token 数量
        """
        return self.token_counter.count(text)
    
    def count_messages_tokens(self, messages: List[Dict[str, str]]) -> int:
        """
        计算消息列表的 Token 数量
        
        Args:
            messages: 消息列表
            
        Returns:
            Token 数量
        """
        return self.token_counter.count_messages(messages)
    
    def _update_stats(self, usage: Any) -> None:
        """
        更新统计信息
        
        Args:
            usage: 使用量信息
        """
        self._total_tokens_used += usage.total_tokens
        self._request_count += 1
        
        logger.debug(
            f"Token 使用: {usage.total_tokens} "
            f"(提示: {usage.prompt_tokens}, 生成: {usage.completion_tokens})"
        )
    
    @property
    def model_name(self) -> str:
        """
        获取模型名称
        
        Returns:
            模型名称
        """
        return self.settings.openai_model
    
    @property
    def max_context_length(self) -> int:
        """
        获取最大上下文长度
        
        Returns:
            最大上下文长度
        """
        model = self.settings.openai_model
        
        # 精确匹配
        if model in self.MODEL_CONTEXT_LENGTHS:
            return self.MODEL_CONTEXT_LENGTHS[model]
        
        # 前缀匹配
        for model_prefix, length in self.MODEL_CONTEXT_LENGTHS.items():
            if model.startswith(model_prefix):
                return length
        
        # 默认值
        return 4096
    
    def get_stats(self) -> Dict[str, Any]:
        """
        获取统计信息
        
        Returns:
            统计信息字典
        """
        return {
            "model": self.model_name,
            "total_tokens_used": self._total_tokens_used,
            "request_count": self._request_count,
            "avg_tokens_per_request": (
                self._total_tokens_used / self._request_count
                if self._request_count > 0 else 0
            ),
        }
    
    def reset_stats(self) -> None:
        """
        重置统计信息
        """
        self._total_tokens_used = 0
        self._request_count = 0
        logger.info("统计信息已重置")
