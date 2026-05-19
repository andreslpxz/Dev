from pydantic import BaseModel
from typing import List, Optional, Dict

class UserRequest(BaseModel):
    prompt: str

class AgentState(BaseModel):
    task_id: Optional[str]
    status: str
    thought: Optional[str]
    tool_call: Optional[str]
    observation: Optional[str]
