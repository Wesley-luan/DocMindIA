
import asyncio
from typing import AsyncGenerator

import torch
from transformers import AutoModelForCausalLM, AutoTokenizer, TextIteratorStreamer
from threading import Thread

from app.ai.providers.base import LLMProvider, LLMResponse
from app.core.config import settings


class HuggingFaceLLM(LLMProvider):

    def __init__(
        self,
        model_name: str | None = None,
        device: str | None = None
    ):
        self.model_name = model_name or settings.HF_LLM_MODEL

        self.device = device or (
            "cuda" if torch.cuda.is_available() else "cpu"
        )

        self.tokenizer = AutoTokenizer.from_pretrained(
            self.model_name
        )

        self.model = AutoModelForCausalLM.from_pretrained(
            self.model_name,
            dtype=(
                torch.float16 if self.device == "cuda"
                else torch.float32
            )
        )

        self.model.to(self.device)
        self.model.eval()

    def _get_model_name(self) -> str:
        return self.model_name

    async def generate(
        self,
        system_prompt: str,
        user_prompt: str,
        context: list[str],
        history: list[dict] | None = None
    ) -> LLMResponse:

        return await asyncio.to_thread(
            self._generate_sync,
            system_prompt,
            user_prompt,
            context,
            history
        )

    def _generate_sync(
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

        if history:
            for message in history:
                role = message.get("role")
                content = message.get("content")
                if role in ("user", "assistant") and content:
                    messages.append({"role": role, "content": content})

        user_content = self._build_user_prompt(user_prompt, context)
        messages.append({"role": "user", "content": user_content})

        prompt = self.tokenizer.apply_chat_template(
            messages,
            tokenize=False,
            add_generation_prompt=True
        )

        inputs = self.tokenizer(
            prompt,
            return_tensors="pt"
        ).to(self.device)

        with torch.inference_mode():
            outputs = self.model.generate(
                **inputs,
                max_new_tokens=2048,
                do_sample=True,
                temperature=0.1,
                top_p=0.9,
                repetition_penalty=1.1,
                pad_token_id=self.tokenizer.eos_token_id
            )

        generated_tokens = outputs[
            0, inputs["input_ids"].shape[1]:
        ]

        # Handle 0-d tensor case (no tokens generated)
        if generated_tokens.ndim == 0:
            generated_tokens = generated_tokens.unsqueeze(0) if generated_tokens.numel() > 0 else torch.tensor([], dtype=torch.long, device=self.device)

        response = self.tokenizer.decode(
            generated_tokens,
            skip_special_tokens=True
        )

        if not response.strip():
            raise RuntimeError(
                "O Hugging Face retornou uma resposta vazia."
            )

        # Estima tokens usados
        tokens_used = generated_tokens.size(-1) if generated_tokens.ndim > 0 else 0

        return LLMResponse(
            content=response.strip(),
            model=self.model_name,
            tokens_used=tokens_used,
            finish_reason="stop"
        )

    async def generate_stream(
        self,
        system_prompt: str,
        user_prompt: str,
        context: list[str],
        history: list[dict] | None = None
    ) -> AsyncGenerator[str, None]:
        """True token-by-token streaming using transformers TextIteratorStreamer."""

        def _generate_stream_sync():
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

            prompt = self.tokenizer.apply_chat_template(
                messages,
                tokenize=False,
                add_generation_prompt=True
            )

            inputs = self.tokenizer(prompt, return_tensors="pt").to(self.device)

            streamer = TextIteratorStreamer(
                self.tokenizer,
                skip_prompt=True,
                skip_special_tokens=True
            )

            generation_kwargs = dict(
                **inputs,
                max_new_tokens=2048,
                do_sample=True,
                temperature=0.1,
                top_p=0.9,
                repetition_penalty=1.1,
                pad_token_id=self.tokenizer.eos_token_id,
                streamer=streamer
            )

            thread = Thread(target=self.model.generate, kwargs=generation_kwargs)
            thread.start()

            for token in streamer:
                yield token

            thread.join()

        # Run sync generator in thread pool
        loop = asyncio.get_event_loop()
        queue: asyncio.Queue = asyncio.Queue()

        def producer():
            try:
                for token in _generate_stream_sync():
                    loop.call_soon_threadsafe(queue.put_nowait, token)
            finally:
                loop.call_soon_threadsafe(queue.put_nowait, None)

        await loop.run_in_executor(None, producer)

        while True:
            token = await queue.get()
            if token is None:
                break
            yield token
