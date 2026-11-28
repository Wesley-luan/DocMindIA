
from openai import AsyncOpenAI

from app.ai.providers.base import LLMProvider, LLMResponse
from app.core.config import settings
from typing import AsyncGenerator


class OpenAILLM(LLMProvider):

    def __init__(
        self,
        api_key: str | None = None,
        model: str | None = None
    ):
        key = api_key or settings.OPENAI_API_KEY

        if not key:
            raise ValueError("OPENAI_API_KEY não configurada.")

        self.client = AsyncOpenAI(api_key=key)
        self.model = model or settings.OPENAI_LLM_MODEL

    def _get_model_name(self) -> str:
        return self.model

    async def generate(
        self,
        system_prompt: str,
        user_prompt: str,
        context: list[str],
        history: list[dict] | None = None
    ) -> LLMResponse:

        sys_prompt = system_prompt or self.DEFAULT_SYSTEM_PROMPT

        messages = [
            {"role": "system", "content": sys_prompt}
        ]

        # Histórico
        if history:
            for message in history:
                role = message.get("role")
                content = message.get("content")
                if role in ("user", "assistant") and content:
                    messages.append({"role": role, "content": content})

        # Usuário com contexto
        user_content = self._build_user_prompt(user_prompt, context)
        messages.append({"role": "user", "content": user_content})

        response = await self.client.chat.completions.create(
            model=self.model,
            messages=messages,
            temperature=0.1,
            top_p=0.9,
            max_tokens=2048,
            frequency_penalty=0.5,
            presence_penalty=0.3,
            stop=None
        )

        content = response.choices[0].message.content

        if not content:
            raise RuntimeError("A OpenAI retornou uma resposta vazia.")

        tokens_used = None
        finish_reason = None
        if response.usage:
            tokens_used = response.usage.total_tokens
        finish_reason = response.choices[0].finish_reason

        return LLMResponse(
            content=content.strip(),
            model=self.model,
            tokens_used=tokens_used,
            finish_reason=finish_reason
        )

    async def generate_stream(
        self,
        system_prompt: str,
        user_prompt: str,
        context: list[str],
        history: list[dict] | None = None
    ) -> AsyncGenerator[str, None]:
        """True token-by-token streaming using OpenAI."""
        sys_prompt = system_prompt or self.DEFAULT_SYSTEM_PROMPT

        messages = [{"role": "system", "content": sys_prompt}]

        if history:
            for message in history:
                role = message.get("role")
                content = message.get("content")
                if role in ("user", "assistant") and content:
                    messages.append({"role": role, "content": content})

        user_content = self._build_user_prompt(user_prompt, context)
        messages.append({"role": "user", "content": user_content})

        stream = await self.client.chat.completions.create(
            model=self.model,
            messages=messages,
            temperature=0.1,
            top_p=0.9,
            max_tokens=2048,
            frequency_penalty=0.5,
            presence_penalty=0.3,
            stream=True
        )

        async for chunk in stream:
            if chunk.choices[0].delta.content:
                yield chunk.choices[0].delta.content
