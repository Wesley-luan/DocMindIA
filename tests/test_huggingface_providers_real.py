
import asyncio
import torch

from app.ai.providers.huggingface import HuggingFaceLLM


async def main():
    print("Carregando Hugging Face LLM...")

    llm = HuggingFaceLLM()

    print(f"Modelo: {llm.model_name}")
    print(f"Dispositivo: {llm.device}")

    if torch.cuda.is_available():
        print(f"GPU: {torch.cuda.get_device_name(0)}")

    response = await llm.generate(
        system_prompt=(
            "Você é o DocMind AI, um assistente especializado "
            "em análise de documentos. Responda em português."
        ),
        user_prompt="Explique resumidamente o que é RAG.",
        context=[
            "RAG significa Retrieval-Augmented Generation. "
            "É uma arquitetura que combina recuperação de "
            "informações com modelos de linguagem para gerar "
            "respostas fundamentadas em documentos."
        ]
    )

    print("\nResposta do modelo:")
    print(response)

    print("\nTeste real concluído!")


if __name__ == "__main__":
    asyncio.run(main())
