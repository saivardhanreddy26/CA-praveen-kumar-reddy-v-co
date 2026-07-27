import os

from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    PROJECT_NAME: str = "AI CA Firm"
    VERSION: str = "1.0.0"

    DATABASE_URL: str

    OPENAI_API_KEY: str = ""
    ANTHROPIC_API_KEY: str = ""
    ANTHROPIC_MODEL: str = "claude-sonnet-4-5"

    SECRET_KEY: str = "your-secret-key"

    # Where uploaded client documents are stored. Defaults to <project>/uploads.
    UPLOAD_DIR: str = os.path.join(
        os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))),
        "uploads",
    )

    # Where the RAG knowledge base + its vector index live.
    KNOWLEDGE_BASE_DIR: str = os.path.join(
        os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))),
        "Knowledge_base",
    )

    # Where generated client reports (Schedule FA workbooks, etc.) are written.
    REPORTS_DIR: str = os.path.join(
        os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))),
        "reports",
    )

    class Config:
        env_file = ".env"


settings = Settings()
