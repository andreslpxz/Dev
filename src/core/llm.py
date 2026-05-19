from abc import ABC, abstractmethod
from typing import List, Dict, Any, Optional
from openai import OpenAI

class BaseLLM(ABC):
    @abstractmethod
    def complete(self, messages: List[Dict[str, Any]], stream: bool = False) -> str:
        pass

class LightningLLM(BaseLLM):
    def __init__(self, api_key: str, base_url: str = "https://lightning.ai/api/v1/", model: str = "lightning-ai/gemma-4-31B-it"):
        self.client = OpenAI(api_key=api_key, base_url=base_url)
        self.model = model

    def complete(self, messages: List[Dict[str, Any]], stream: bool = False) -> str:
        # Format messages according to Lightning AI snippet if necessary
        formatted_messages = []
        for msg in messages:
            content = msg["content"]
            if isinstance(content, str):
                content = [{"type": "text", "text": content}]
            formatted_messages.append({
                "role": msg["role"],
                "content": content
            })

        completion = self.client.chat.completions.create(
            model=self.model,
            messages=formatted_messages,
            stream=stream
        )
        if stream:
            return completion
        return completion.choices[0].message.content
