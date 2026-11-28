
from google import genai
from google.genai import types

from app.ai.providers.base import LLMProvider, LLMResponse
from app.core.config import settings
from typing import AsyncGenerator


class GeminiLLM(LLMProvider):

    def __init__(
        self,
        api_key: str | None = None,
        model: str | None = None
    ):
        key = api_key or settings.GEMINI_API_KEY

        if not key:
            raise ValueError("GEMINI_API_KEY não configurada.")

        self.client = genai.Client(api_key=key)
        self.model = model or settings.GEMINI_LLM_MODEL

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

        contents = []

        # Histórico
        if history:
            for message in history:
                role = message.get("role")
                content = message.get("content")
                if role not in ("user", "assistant") or not content:
                    continue
                contents.append(
                    types.Content(
                        role="user" if role == "user" else "model",
                        parts=[types.Part.from_text(text=content)]
                    )
                )

        # Contexto + pergunta
        user_content = self._build_user_prompt(user_prompt, context)
        contents.append(
            types.Content(
                role="user",
                parts=[types.Part.from_text(text=user_content)]
            )
        )

        # Config com parâmetros anti-alucinação
        config = types.GenerateContentConfig(
            system_instruction=sys_prompt,
            temperature=0.01,
            top_p=0.5,
            top_k=10,
            max_output_tokens=2048,
            candidate_count=1,
            safety_settings=[
                types.SafetySetting(
                    category=types.HarmCategory.HARM_CATEGORY_DANGEROUS_CONTENT,
                    threshold=types.HarmBlockThreshold.BLOCK_MEDIUM_AND_ABOVE
                )
            ]
        )

        response = await self.client.aio.models.generate_content(
            model=self.model,
            contents=contents,
            config=config
        )

        if not response.text:
            raise RuntimeError("O Gemini retornou uma resposta vazia.")

        tokens_used = None
        finish_reason = None
        if response.usage_metadata:
            tokens_used = response.usage_metadata.total_token_count
        if response.candidates:
            finish_reason = response.candidates[0].finish_reason.name

        return LLMResponse(
            content=response.text.strip(),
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
        """True token-by-token streaming using Google GenAI."""
        sys_prompt = system_prompt or self.DEFAULT_SYSTEM_PROMPT

        contents = []
        if history:
            for message in history:
                role = message.get("role")
                content = message.get("content")
                if role not in ("user", "assistant") or not content:
                    continue
                contents.append(
                    types.Content(
                        role="user" if role == "user" else "model",
                        parts=[types.Part.from_text(text=content)]
                    )
                )

        user_content = self._build_user_prompt(user_prompt, context)
        contents.append(
            types.Content(
                role="user",
                parts=[types.Part.from_text(text=user_content)]
            )
        )

        config = types.GenerateContentConfig(
            system_instruction=sys_prompt,
            temperature=0.01,
            top_p=0.5,
            top_k=10,
            max_output_tokens=2048,
            candidate_count=1,
            safety_settings=[
                types.SafetySetting(
                    category=types.HarmCategory.HARM_CATEGORY_DANGEROUS_CONTENT,
                    threshold=types.HarmBlockThreshold.BLOCK_MEDIUM_AND_ABOVE
                )
            ]
        )

        stream = await self.client.aio.models.generate_content_stream(
            model=self.model,
            contents=contents,
            config=config
        )
        async for chunk in stream:
            if chunk.text:
                yield chunk.text
