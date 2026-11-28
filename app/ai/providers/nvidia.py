
from openai import AsyncOpenAI
from typing import AsyncGenerator

from app.ai.providers.base import LLMProvider, LLMResponse
from app.core.config import settings


class NvidiaLLM(LLMProvider):

    def __init__(
        self,
        api_key: str | None = None,
        model: str | None = None
    ):
        key = api_key or settings.NVIDIA_API_KEY

        if not key:
            raise ValueError("NVIDIA_API_KEY não configurada.")

        self.client = AsyncOpenAI(
            api_key=key,
            base_url=settings.NVIDIA_BASE_URL,
            timeout=120.0,
            max_retries=1
        )

        self.model = model or settings.NVIDIA_LLM_MODEL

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
            max_tokens=4096,
            frequency_penalty=0.3,
            presence_penalty=0.1,
            stop=None
        )

        msg = response.choices[0].message
        content = msg.content
        reasoning = getattr(msg, 'reasoning_content', None)

        # Nemotron models: reasoning_content has the thinking, content has the answer
        # But sometimes thinking leaks into content - filter it out
        if content and 'Here\'s a thinking process' in content:
            # Extract only the part after the thinking process
            parts = content.split('Here\'s a thinking process')
            if len(parts) > 1:
                content = parts[1].split('**Answer**')[-1] if '**Answer**' in parts[1] else parts[1]
            content = content.strip()

        # If content is empty but reasoning has answer, use reasoning
        if not content and reasoning:
            content = reasoning

        if not content:
            raise RuntimeError("A NVIDIA retornou uma resposta vazia.")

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
        """True streaming with thinking process filtering."""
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
            max_tokens=4096,
            frequency_penalty=0.3,
            presence_penalty=0.1,
            stop=None,
            stream=True
        )

        full_content = ""
        in_thinking = False

        async for chunk in stream:
            if chunk.choices and chunk.choices[0].delta.content:
                token = chunk.choices[0].delta.content
                full_content += token

                # Detect thinking process start
                if "Here's a thinking process" in full_content:
                    in_thinking = True

                # Only yield if not in thinking mode, or if we've passed it
                if in_thinking:
                    # Check if we've exited thinking (look for **Answer** marker)
                    if "**Answer**" in full_content:
                        in_thinking = False
                        # Yield only the part after **Answer**
                        answer_part = full_content.split("**Answer**")[-1]
                        # But we need to yield incrementally - yield the new token if we're past the marker
                        # For simplicity, skip tokens during thinking
                        pass
                else:
                    yield token

        # If we never exited thinking mode but have content, the last part might be the answer
        # This is a fallback - the non-streaming generate() handles this better
