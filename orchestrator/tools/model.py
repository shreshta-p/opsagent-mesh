import os
import json
import time
from typing import Dict, Any
from openai import OpenAI
from anthropic import Anthropic
from .tracing import ToolSpan

class ModelAdapter:
    def __init__(self):
        self.backend = os.getenv("MODEL_BACKEND", "openai")
        self.openai_model = os.getenv("OPENAI_MODEL", "gpt-4o")
        self.anthropic_model = os.getenv("ANTHROPIC_MODEL", "claude-3-5-sonnet-20241022")
        
        if self.backend == "openai":
            self.openai_client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))
        elif self.backend == "anthropic":
            self.anthropic_client = Anthropic(api_key=os.getenv("ANTHROPIC_API_KEY"))
    
    def call_json(self, system_prompt: str, inputs: Dict[str, Any], max_tokens: int = 1200) -> Dict[str, Any]:
        with ToolSpan("model_call", backend=self.backend, max_tokens=max_tokens) as span:
            user_content = json.dumps(inputs, indent=2)
            
            for attempt in range(3):
                try:
                    if self.backend == "openai":
                        response = self._call_openai(system_prompt, user_content, max_tokens)
                    elif self.backend == "anthropic":
                        response = self._call_anthropic(system_prompt, user_content, max_tokens)
                    else:
                        raise ValueError(f"Unknown backend: {self.backend}")
                    
                    # Parse JSON response
                    try:
                        result = json.loads(response)
                        span.set_attribute("model.attempt", attempt + 1)
                        return result
                    except json.JSONDecodeError as e:
                        # Retry with repair prompt
                        if attempt < 2:
                            repair_prompt = f"The following response is not valid JSON. Return valid JSON for the request:\n\n{response}\n\nReturn ONLY valid JSON:"
                            if self.backend == "openai":
                                response = self._call_openai(repair_prompt, "", max_tokens)
                            else:
                                response = self._call_anthropic(repair_prompt, "", max_tokens)
                            continue
                        else:
                            raise e
                            
                except Exception as e:
                    if attempt == 2:
                        raise e
                    time.sleep(2 ** attempt)
    
    def _call_openai(self, system_prompt: str, user_content: str, max_tokens: int) -> str:
        response = self.openai_client.chat.completions.create(
            model=self.openai_model,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_content}
            ],
            max_tokens=max_tokens,
            timeout=20,
            response_format={"type": "json_object"}
        )
        return response.choices[0].message.content
    
    def _call_anthropic(self, system_prompt: str, user_content: str, max_tokens: int) -> str:
        response = self.anthropic_client.messages.create(
            model=self.anthropic_model,
            system=system_prompt,
            messages=[
                {"role": "user", "content": user_content}
            ],
            max_tokens=max_tokens,
            timeout=20
        )
        return response.content[0].text

# Global instance
model = ModelAdapter()