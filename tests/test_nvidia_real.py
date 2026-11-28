
import asyncio
from openai import APIStatusError

from app.ai.providers.nvidia import NvidiaLLM


async def main():
    provider = NvidiaLLM()

    try:
        response = await provider.generate(
            system_prompt="Você é um assistente de IA.",
            user_prompt="Explique o que é RAG em português.",
            context=[]
        )

        print("\nResposta NVIDIA:\n")
        print(response)

    except APIStatusError as error:
        print("\nErro na API NVIDIA")
        print("Status:", error.status_code)
        print("Detalhes:", error.response.text)


if __name__ == "__main__":
    asyncio.run(main())
