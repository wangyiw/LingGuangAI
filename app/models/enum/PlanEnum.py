# 任务执行状态枚举
from enum import Enum
class PlanEnum(Enum):
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"