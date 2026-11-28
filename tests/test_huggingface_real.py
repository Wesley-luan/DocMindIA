
import torch

from app.ai.embeddings.huggingface import HuggingFaceEmbeddings


def main():
    print("Carregando modelo Hugging Face...")

    provider = HuggingFaceEmbeddings(
        device="cuda"
    )

    texts = [
        "Python é uma linguagem de programação.",
        "FastAPI permite desenvolver APIs com Python.",
        "O Brasil está localizado na América do Sul."
    ]

    embeddings = provider.model.encode(
        texts,
        convert_to_numpy=True,
        normalize_embeddings=True,
        show_progress_bar=True
    )

    print("\nModelo:", provider.model_name)
    print("Dispositivo:", provider.device)
    print("Quantidade de vetores:", len(embeddings))
    print("Dimensões:", embeddings.shape)
    print("GPU:", torch.cuda.get_device_name(0))

    print("\nPrimeiros valores do vetor:")
    print(embeddings[0][:10])

    print("\nTeste concluído!")


if __name__ == "__main__":
    main()
