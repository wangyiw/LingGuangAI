# 应用生成服务
import json
from collections.abc import AsyncGenerator
from typing import Dict, Any

from langchain_core.output_parsers import JsonOutputParser

from ..core.prompt import ARCHITECT_PROMPT, GAME_PROMPT, WEB_PROMPT
from ..core.llm import llm
from ..models.request.GenerateRequest import GenerateRequest

# 字典映射的prompt
PROMPT_MAP = {
    'GAME': GAME_PROMPT,
    'WEB_PAGE': WEB_PROMPT,
    'TOOL': WEB_PROMPT,
}

architect_chain = ARCHITECT_PROMPT | llm | JsonOutputParser()


async def generate_stream(request: GenerateRequest) -> AsyncGenerator[dict[str, Any], None]:
    if not request or not request.user_input:
        raise ValueError("request 和 user_input 不能为空")

    # 1) 架构规划：流式输出（作为“思考过程”的一部分）
    architect_text = ""
    architect_chain_stream = ARCHITECT_PROMPT | llm
    async for chunk in architect_chain_stream.astream({"user_input": request.user_input}):
        content = chunk.content if hasattr(chunk, "content") else str(chunk)
        architect_text += content
        yield {"stage": "architect", "type": "chunk", "content": content}

    # 2) 解析架构 JSON（此处需要完整输出）
    plan: Dict[str, Any] = JsonOutputParser().parse(architect_text)
    yield {"stage": "architect", "type": "plan", "content": plan}

    # 3) 选择专家 prompt
    target_prompt = PROMPT_MAP.get(plan.get('type'), WEB_PROMPT)

    # 4) 专家链：流式输出最终代码
    code_chain = target_prompt | llm
    async for chunk in code_chain.astream({
        'user_input': request.user_input,
        'plan': json.dumps(plan, ensure_ascii=False),
    }):
        content = chunk.content if hasattr(chunk, "content") else str(chunk)
        yield {"stage": "expert", "type": "chunk", "content": content}

    yield {"stage": "done", "type": "done", "content": None}

async def generate(request: GenerateRequest) -> str:
    code = ""
    async for evt in generate_stream(request):
        if evt.get("stage") == "expert" and evt.get("type") == "chunk":
            code += str(evt.get("content") or "")
    return code