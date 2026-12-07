import os
from dataclasses import dataclass
from pathlib import Path
from dotenv import load_dotenv

# Project root = <repo>/ (this file lives in <repo>/src/studygraph/)
ROOT_DIR = PROJECT_ROOT = Path(__file__).resolve().parents[2]
load_dotenv(ROOT_DIR / ".env")

# Overridable so a host can mount persistent storage elsewhere
DATA_DIR = Path(os.getenv("DATA_DIR", ROOT_DIR / "data"))
OUTPUTS_DIR = Path(os.getenv("OUTPUTS_DIR", ROOT_DIR / "outputs"))


@dataclass
class Settings:
    # LLM provider
    llm_provider: str = os.getenv("LLM_PROVIDER", "openai")
    llm_model: str = os.getenv("LLM_MODEL", "gpt-4o-mini")
    vision_model: str = os.getenv("VISION_MODEL", os.getenv("LLM_MODEL", "gpt-4o-mini"))
    embedding_model: str = os.getenv("EMBEDDING_MODEL", "amazon.titan-embed-text-v2:0")

    # API keys
    openai_api_key: str = os.getenv("OPENAI_API_KEY", "")
    gemini_api_key: str = os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY", "")

    # LadybugDB (graph store)
    ladybug_db_path: Path = Path(
        os.getenv("LADYBUG_DB_PATH", str(ROOT_DIR / "knowledge_graph.lbdb")))

    # Subject registry (JSON list) and the document the pipeline uses when none is given
    subjects_file: Path = Path(os.getenv("SUBJECTS_FILE", str(ROOT_DIR / "config" / "subjects.json")))
    default_doc_id: str = os.getenv("DOC_ID", "Data_Science")

    # Folder holding the single-file UI; the API serves its index.html at "/"
    frontend_dir: Path = Path(os.getenv("FRONTEND_DIR", str(ROOT_DIR / "frontend")))

    # Comma-separated browser origins allowed to call the API
    cors_origins: tuple = tuple(
        o.strip() for o in os.getenv(
            "CORS_ORIGINS",
            "http://localhost:5173,http://127.0.0.1:5173,http://localhost:4173,http://127.0.0.1:4173",
        ).split(",") if o.strip())


settings = Settings()
