import os
from dataclasses import dataclass
from dotenv import load_dotenv

load_dotenv()  # reads .env from project root


@dataclass
class Settings:
    # LLM provider: "openai" or "gemini"
    llm_provider: str = os.getenv("LLM_PROVIDER", "openai")
    llm_model: str = os.getenv("LLM_MODEL", "gpt-4o-mini")
    vision_model: str = os.getenv("VISION_MODEL", os.getenv("LLM_MODEL", "gpt-4o-mini"))
    embedding_model: str = os.getenv("EMBEDDING_MODEL", "BAAI/bge-base-en-v1.5")

    # API keys
    openai_api_key: str = os.getenv("OPENAI_API_KEY", "")
    gemini_api_key: str = (os.getenv("GEMINI_API_KEY")
                           or os.getenv("GOOGLE_API_KEY", ""))

    # Neo4j
    neo4j_uri: str = os.getenv("NEO4J_URI", "bolt://localhost:7687")
    neo4j_user: str = os.getenv("NEO4J_USER", "neo4j")
    neo4j_password: str = os.getenv("NEO4J_PASSWORD", "")


settings = Settings()