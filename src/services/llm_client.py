from typing import Dict, Optional, Tuple

import asyncio

from openai import AsyncOpenAI
import google.generativeai as genai

from src.config import settings
from src.services.utils import count_tokens, exponential_backoff_retry


class LLMClient:
    def __init__(self, api_key: Optional[str] = None, model: Optional[str] = None):
        self.provider = settings.LLM_PROVIDER.lower()
        self.model = model or settings.LLM_MODEL

        # OpenAI client (optional)
        self.openai_api_key = settings.OPENAI_API_KEY
        self.openai_client = AsyncOpenAI(api_key=self.openai_api_key) if self.openai_api_key else None

        # Gemini config (sync lib)
        self.gemini_api_key = settings.GEMINI_API_KEY
        if self.gemini_api_key:
            genai.configure(api_key=self.gemini_api_key)

    @exponential_backoff_retry(max_retries=settings.MAX_RETRIES)
    async def chat(self, system_prompt: str, user_prompt: str) -> Tuple[str, Dict[str, int]]:
        if self.provider == "gemini":
            return await self._chat_gemini(system_prompt, user_prompt)
        return await self._chat_openai(system_prompt, user_prompt)

    async def _chat_gemini(self, system_prompt: str, user_prompt: str) -> Tuple[str, Dict[str, int]]:
        if not self.gemini_api_key:
            mock_text = "{\"status\": \"mock\", \"message\": \"Gemini not configured\"}"
            completion_tokens = count_tokens(mock_text, model=self.model)
            prompt_tokens = count_tokens(system_prompt + "\n" + user_prompt, model=self.model)
            return mock_text, {
                "prompt_tokens": prompt_tokens,
                "completion_tokens": completion_tokens,
                "total_tokens": prompt_tokens + completion_tokens,
            }

        def _call_sync():
            model = genai.GenerativeModel(model_name=self.model, system_instruction=system_prompt)
            return model.generate_content(
                user_prompt,
                generation_config={
                    "temperature": 0.2,
                    "response_mime_type": "application/json",
                    "candidate_count": 1,
                    "max_output_tokens": 512,
                },
            )

        response = await asyncio.to_thread(_call_sync)
        text = response.text or ""
        usage = getattr(response, "usage_metadata", None)
        if usage:
            usage_dict = {
                "prompt_tokens": int(getattr(usage, "prompt_token_count", 0)),
                "completion_tokens": int(getattr(usage, "candidates_token_count", 0)),
                "total_tokens": int(getattr(usage, "total_token_count", 0)),
            }
        else:
            # Fallback estimate
            prompt_tokens = count_tokens(system_prompt + "\n" + user_prompt, model=self.model)
            completion_tokens = count_tokens(text, model=self.model)
            usage_dict = {
                "prompt_tokens": prompt_tokens,
                "completion_tokens": completion_tokens,
                "total_tokens": prompt_tokens + completion_tokens,
            }
        return text, usage_dict

    async def _chat_openai(self, system_prompt: str, user_prompt: str) -> Tuple[str, Dict[str, int]]:
        prompt_tokens = count_tokens(system_prompt + "\n" + user_prompt, model=self.model)
        if not self.openai_client:
            mock_text = "{\"status\": \"mock\", \"message\": \"OpenAI not configured\"}"
            completion_tokens = count_tokens(mock_text, model=self.model)
            return mock_text, {
                "prompt_tokens": prompt_tokens,
                "completion_tokens": completion_tokens,
                "total_tokens": prompt_tokens + completion_tokens,
            }

        response = await self.openai_client.chat.completions.create(
            model=self.model,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            temperature=0.2,
        )
        content = response.choices[0].message.content or ""
        completion_tokens = response.usage.completion_tokens if response.usage else count_tokens(content, model=self.model)
        prompt_tokens = response.usage.prompt_tokens if response.usage else prompt_tokens
        return content, {
            "prompt_tokens": int(prompt_tokens),
            "completion_tokens": int(completion_tokens),
            "total_tokens": int(prompt_tokens) + int(completion_tokens),
        }


llm_client = LLMClient()
