from collections.abc import AsyncGenerator
import json
from typing import Union
import time
import logging
import os
from typing import Optional, List
from openai import OpenAI, AsyncOpenAI
from pydantic import BaseModel
from setting import settings
from .exceptions import (
    ErrorCode, 
    LLMException, 
    NetworkException, 
    TimeoutException, 
    AuthException,
    ParamException
) 

try:
    from langchain_openai import ChatOpenAI
except Exception:  # pragma: no cover
    ChatOpenAI = None

try:
    from dotenv import load_dotenv
except Exception:  # pragma: no cover
    load_dotenv = None

try:
    from langchain_google_genai import ChatGoogleGenerativeAI
except Exception:  # pragma: no cover
    ChatGoogleGenerativeAI = None


logger = logging.getLogger(__name__)


def _load_env_if_needed() -> None:
    if load_dotenv is None:
        return
    # 允许你把 API Key 放在 .env / .env.dev 等文件里（由用户自行决定启动时加载哪一个）
    load_dotenv(override=False)


def _get_gemini_api_key() -> str:
    _load_env_if_needed()

    api_key = (
        (getattr(settings, "GEMINI_API_KEY", None) or "").strip()
        or (getattr(settings, "LLM_API_KEY", None) or "").strip()
        or os.getenv("GOOGLE_API_KEY", "").strip()
        or os.getenv("GEMINI_API_KEY", "").strip()
        or os.getenv("LLM_API_KEY", "").strip()
    )

    if not api_key:
        raise RuntimeError(
            "Gemini API Key 未配置：请在 setting.py 中配置 settings.GEMINI_API_KEY（或 settings.LLM_API_KEY）；也支持环境变量 GOOGLE_API_KEY / GEMINI_API_KEY / LLM_API_KEY"
        )
    return api_key


def _build_langchain_gemini_llm():
    if ChatGoogleGenerativeAI is None:
        raise RuntimeError(
            "缺少依赖 langchain-google-genai：请先安装依赖后再使用 Gemini（见 pyproject.toml）"
        )

    model_name = os.getenv("GEMINI_MODEL", "gemini-1.5-flash")
    temperature = float(os.getenv("GEMINI_TEMPERATURE", "0.2"))

    return ChatGoogleGenerativeAI(
        model=model_name,
        google_api_key=_get_gemini_api_key(),
        temperature=temperature,
    )


def _build_langchain_openai_llm():
    if ChatOpenAI is None:
        raise RuntimeError(
            "缺少依赖 langchain-openai：请先安装依赖后再使用 OpenAI 兼容模型（见 pyproject.toml）"
        )

    base_url = (getattr(settings, "LLM_URL", None) or "").strip()
    api_key = (getattr(settings, "LLM_API_KEY", None) or "").strip()

    if base_url:
        os.environ.setdefault("OPENAI_BASE_URL", base_url)
    if api_key:
        os.environ.setdefault("OPENAI_API_KEY", api_key)

    model_name = os.getenv("LLM_MODEL", os.getenv("OPENAI_MODEL", "qwen-plus"))
    temperature = float(os.getenv("LLM_TEMPERATURE", os.getenv("OPENAI_TEMPERATURE", "0.2")))

    return ChatOpenAI(
        model=model_name,
        temperature=temperature,
        base_url=base_url or None,
        api_key=api_key or None,
    )


# 给 LangChain 链式调用导出的默认 llm（generateService.py 依赖它）
_prefer_openai = bool((getattr(settings, "LLM_URL", None) or "").strip())
if _prefer_openai:
    logger.info(f"[llm.py] 使用 OpenAI 兼容模型（base_url={settings.LLM_URL}）")
    llm = _build_langchain_openai_llm()
else:
    logger.info(f"[llm.py] 使用 Gemini 模型")
    llm = _build_langchain_gemini_llm()

class LLMConf(BaseModel):
    """
    大模型配置 调用LLM 服务
    """
    url: Optional[str] = None
    api_key: Optional[str] = None
    scene_id: Optional[str] = None
    stream_timeout: Optional[int] = None
    post_timeout: Optional[int] = None

class LLMModel:
    """
    LLM 模型调用类，基于 OpenAI 实现
    """

    def __init__(self, conf: LLMConf):
        """
        初始化 LLM 模型

        Args:
            conf: LLM 配置

        Raises:
            ValueError: 当 api_key 无效且环境变量也未设置时抛出
        """
        self.conf = conf
        # 构建默认 headers
        headers = {"Content-Type": "application/json"}
        # 如果有 scene_id，添加到 headers 中
        if conf.scene_id:
            headers["sceneId"] = conf.scene_id

        # 确保 api_key 有效：优先使用配置中的 api_key，如果为 None 或空字符串则尝试从环境变量获取
        api_key = (conf.api_key or "").strip() or os.getenv("OPENAI_API_KEY", "").strip()


        self.client = AsyncOpenAI(base_url=conf.url, api_key=api_key, timeout=30.0, default_headers=headers)

    async def generate(
        self, prompt: str, model_name: str, stream: bool = False, **kwargs
    ) -> Union[str, AsyncGenerator[str, None]]:
        """
        生成文本

        Args:
            prompt: 提示词
            model_name: 大模型名称
            stream: 是否使用流式输出
            **kwargs: 其他参数

        Returns:
            str 或 AsyncGenerator[str, None]: 生成的文本或文本流

        Raises:
            Exception: 调用失败时抛出
        """
        start_time = time.time()
        logger.info(f"开始调用 LLM 生成接口, 模型: {model_name}, 流式: {stream}, Prompt长度: {len(prompt)}")
        try:
            messages = [{"role": "user", "content": prompt}]

            response = await self.client.chat.completions.create(
                model=model_name, messages=messages, stream=stream, **kwargs
            )

            if stream:

                async def stream_generator():
                    async for chunk in response:
                        if chunk.choices[0].delta.content is not None:
                            yield chunk.choices[0].delta.content

                logger.info(f"LLM 生成接口返回流式响应")
                return stream_generator()
            else:
                elapsed_time = time.time() - start_time
                usage = response.usage
                logger.info(
                    f"LLM 生成成功, 模型: {model_name}, "
                    f"耗时: {elapsed_time:.2f}s, "
                    f"Tokens: 提示词={usage.prompt_tokens}, "
                    f"生成={usage.completion_tokens}, "
                    f"总计={usage.total_tokens}"
                )
                return response.choices[0].message.content
        except Exception as e:
            elapsed_time = time.time() - start_time
            error_msg = f"LLM 生成失败, 模型: {model_name}, 耗时: {elapsed_time:.2f}s, 错误: {str(e)}"
            logger.error(error_msg)
            logger.error(e, error_msg)
            raise

    async def chat(
        self, messages: list[dict[str, str]], model_name: str, stream: bool = False, **kwargs
    ) -> Union[str, AsyncGenerator[str, None]]:
        """
        对话生成

        Args:
            messages: 消息列表，格式为 [{"role": "user", "content": "..."}]
            model_name: 大模型名称
            stream: 是否使用流式输出
            **kwargs: 其他参数

        Returns:
            str 或 AsyncGenerator[str, None]: 生成的回复或回复流

        Raises:
            Exception: 调用失败时抛出
        """
        start_time = time.time()
        logger.info(f"开始调用 LLM 对话接口, 模型: {model_name}, 流式: {stream}, 消息数: {len(messages)}")
        try:
            response = await self.client.chat.completions.create(
                model=model_name, messages=messages, stream=stream, **kwargs
            )

            if stream:

                async def stream_generator():
                    async for chunk in response:
                        if chunk.choices[0].delta.content is not None:
                            yield chunk.choices[0].delta.content

                logger.info(f"LLM 对话接口返回流式响应")
                return stream_generator()
            else:
                elapsed_time = time.time() - start_time
                usage = response.usage
                logger.info(
                    f"LLM 对话成功, 模型: {model_name}, "
                    f"耗时: {elapsed_time:.2f}s, "
                    f"Tokens: 提示词={usage.prompt_tokens}, "
                    f"生成={usage.completion_tokens}, "
                    f"总计={usage.total_tokens}"
                )
                return response.choices[0].message.content

        except Exception as e:
            elapsed_time = time.time() - start_time
            error_msg = f"LLM 对话失败, 模型: {model_name}, 耗时: {elapsed_time:.2f}s, 错误: {str(e)}"
            logger.error(error_msg)
            logger.error(e, error_msg)
            raise

    async def close(self):
        """
        关闭客户端连接
        """
        await self.client.close()



