from typing import Any

from pydantic import BaseModel

class GenerateRequest(BaseModel):
    # 用户输入
    user_input: str
    # 客户端标识
    chat_id: str
    # options
    options: dict[str, Any]

class Options(BaseModel):
    # TODO: 定义options字段,应用生成的描述
    pass