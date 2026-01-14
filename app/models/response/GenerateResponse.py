from pydantic import BaseModel

class Metadata(BaseModel):
    # TODO: 定义metadata字段,生成代码的元数据
    pass

class GenerateResponse(BaseModel):
    # TODO: 定义生成响应字段
    plan: str
    code: str
    metadata: Metadata