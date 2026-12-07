"""
Provider-agnostic LLM clients. Switch between OpenAI (GPT) and Gemini via
LLM_PROVIDER in .env. Structured output (a validated Pydantic object) works the
same way for both, so the rest of the codebase needs no changes.
"""
import base64
from pathlib import Path
import os
from studygraph.config import settings

class LLMClient:
    """Text-only structured generation. .complete(prompt, schema) -> pydantic instance."""

    def __init__(self):
        self.provider = settings.llm_provider
        self.model = settings.llm_model
        if self.provider == "openai":
            from openai import OpenAI
            if not settings.openai_api_key:
                raise RuntimeError("OPENAI_API_KEY missing in .env")
            self.client = OpenAI(api_key=settings.openai_api_key)
        elif self.provider == "gemini":
            from google import genai
            if not settings.gemini_api_key:
                raise RuntimeError("GEMINI_API_KEY missing in .env")
            self.client = genai.Client(api_key=settings.gemini_api_key)
        else:
            raise NotImplementedError(f"LLM provider '{self.provider}' not supported")

    def complete(self, prompt, schema, temperature=0.1):
        if self.provider == "openai":
            resp = self.client.beta.chat.completions.parse(
                model=self.model,
                messages=[{"role": "user", "content": prompt}],
                response_format=schema,
                temperature=temperature,
            )
            return resp.choices[0].message.parsed
        # gemini
        from google.genai import types
        resp = self.client.models.generate_content(
            model=self.model,
            contents=[prompt],
            config=types.GenerateContentConfig(
                response_mime_type="application/json",
                response_schema=schema,
                temperature=temperature,
            ),
        )
        return resp.parsed


class VisionClient:
    """Image + structured output (used only by the optional figure stage, m3b)."""

    def __init__(self):
        self.provider = settings.llm_provider
        self.model = settings.vision_model
        if self.provider == "openai":
            from openai import OpenAI
            self.client = OpenAI(api_key=settings.openai_api_key)
        elif self.provider == "gemini":
            from google import genai
            self.client = genai.Client(api_key=settings.gemini_api_key)
        else:
            raise NotImplementedError(f"Vision provider '{self.provider}' not supported")

    def describe(self, image_path, prompt, schema):
        data = Path(image_path).read_bytes()
        ext = Path(image_path).suffix.lstrip(".").lower()
        mime = f"image/{'jpeg' if ext in ('jpg', 'jpeg') else ext}"
        if self.provider == "openai":
            b64 = base64.b64encode(data).decode()
            resp = self.client.beta.chat.completions.parse(
                model=self.model,
                messages=[{"role": "user", "content": [
                    {"type": "text", "text": prompt},
                    {"type": "image_url", "image_url": {"url": f"data:{mime};base64,{b64}"}},
                ]}],
                response_format=schema,
                temperature=0.1,
            )
            return resp.choices[0].message.parsed
        # gemini
        from google.genai import types
        resp = self.client.models.generate_content(
            model=self.model,
            contents=[types.Part.from_bytes(data=data, mime_type=mime), prompt],
            config=types.GenerateContentConfig(
                response_mime_type="application/json",
                response_schema=schema,
                temperature=0.1,
            ),
        )
        return resp.parsed


class EmbeddingModel:
    """Amazon Titan V2 embeddings through AWS Bedrock."""

    def __init__(self):
        import numpy as np
        from langchain_aws import BedrockEmbeddings

        self.model_name = os.getenv(
            "BEDROCK_EMBED_MODEL",
            "amazon.titan-embed-text-v2:0"
        )

        self.model = BedrockEmbeddings(
            model_id=self.model_name,
            region_name=(
                os.getenv("BEDROCK_REGION")
                or os.getenv("AWS_REGION", "ap-south-1")
            ),
            model_kwargs={
                "dimensions": 1024,
                "normalize": True
            }
        )

    def encode(self, texts, is_query=False):
        import numpy as np

        if isinstance(texts, str):
            texts = [texts]

        if not texts:
            return np.empty((0, 1024), dtype=np.float32)

        if is_query:
            embeddings = [
                self.model.embed_query(text)
                for text in texts
            ]
        else:
            embeddings = self.model.embed_documents(texts)

        return np.asarray(embeddings, dtype=np.float32)
