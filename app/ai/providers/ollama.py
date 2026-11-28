
import httpx
import json

from app.ai.providers.base import LLMProvider, LLMResponse
from app.core.config import settings


class OllamaLLM(LLMProvider):

    def __init__(self):
        self.base_url = settings.OLLAMA_BASE_URL.rstrip("/")
        self.model = settings.OLLAMA_LLM_MODEL

    def _get_model_name(self) -> str:
        return self.model

    async def generate(
        self,
        system_prompt: str,
        user_prompt: str,
        context: list[str],
        history: list[dict] | None = None
    ) -> LLMResponse:

        # Usa prompt padrão se não fornecido
        sys_prompt = system_prompt or self.DEFAULT_SYSTEM_PROMPT

        messages = [
            {"role": "system", "content": sys_prompt}
        ]

        # Adiciona histórico
        for message in history or []:
            role = message.get("role")
            content = message.get("content")
            if role in ("user", "assistant") and content:
                messages.append({"role": role, "content": content})

        # Constrói prompt do usuário com contexto
        user_content = self._build_user_prompt(user_prompt, context)
        messages.append({"role": "user", "content": user_content})

        # Ajusta num_ctx baseado no tamanho do contexto
        context_tokens = sum(len(c.split()) for c in context)
        num_ctx = max(8192, context_tokens * 2 + 4096)

        payload = {
            "model": self.model,
            "messages": messages,
            "stream": False,
            "think": False,
            "options": {
                "temperature": 0.1,           # Mais determinístico
                "top_p": 0.9,                 # Nucleus sampling
                "repeat_penalty": 1.1,        # Penaliza repetição
                "num_predict": 2048,          # Mais tokens de saída
                "num_ctx": num_ctx,           # Contexto dinâmico
                "stop": ["</s>", "<|eot_id|>"] # Stop tokens
            }
        }

        async with httpx.AsyncClient(timeout=300.0) as client:
            response = await client.post(
                f"{self.base_url}/api/chat",
                json=payload
            )
            response.raise_for_status()
            result = response.json()

        content = result["message"]["content"].strip()

        # Extrai métricas se disponíveis
        tokens_used = None
        if "eval_count" in result:
            tokens_used = result["eval_count"]

        return LLMResponse(
            content=content,
            model=self.model,
            tokens_used=tokens_used,
            finish_reason="stop"
        )
