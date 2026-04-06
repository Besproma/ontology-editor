from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


_ENV_FILE = Path(__file__).resolve().parents[2] / ".env"


class Settings(BaseSettings):
    PROJECT_NAME: str = "Ontology Modeler"
    API_V1_STR: str = "/api/v1"
    
    # Postgres
    POSTGRES_SERVER: str = "localhost"
    POSTGRES_USER: str = "postgres"
    POSTGRES_PASSWORD: str = "postgres"
    POSTGRES_DB: str = "ontology_db"
    POSTGRES_PORT: str = "5432"
    
    @property
    def SQLALCHEMY_DATABASE_URI(self) -> str:
        return f"postgresql://{self.POSTGRES_USER}:{self.POSTGRES_PASSWORD}@{self.POSTGRES_SERVER}:{self.POSTGRES_PORT}/{self.POSTGRES_DB}"
        
    # Neo4j
    NEO4J_URI: str = "bolt://localhost:7687"
    NEO4J_USER: str = "neo4j"
    NEO4J_PASSWORD: str = "password"
    NEO4J_DATABASE: str = "neo4j"

    # Graphiti memory
    GRAPHITI_MEMORY_ENABLED: bool = True
    GRAPHITI_MEMORY_MAX_RESULTS: int = 5
    GRAPHITI_MEMORY_INIT_INDICES: bool = True
    GRAPHITI_MEMORY_EPISODE_PREFIX: str = "agent-thread"
    GRAPHITI_MEMORY_SOURCE_DESCRIPTION: str = "ontology-editor-agent-memory"
    GRAPHITI_API_KEY: str = ""
    GRAPHITI_BASE_URL: str = ""
    GRAPHITI_LLM_MODEL_NAME: str = "gpt-5.4"
    GRAPHITI_LLM_SMALL_MODEL_NAME: str = "gpt-5.4-nano"
    GRAPHITI_LLM_TEMPERATURE: float = 1.0
    GRAPHITI_LLM_MAX_TOKENS: int = 128000
    GRAPHITI_EMBEDDING_MODEL_NAME: str = "text-embedding-3-small"
    GRAPHITI_RERANKER_MODEL_NAME: str = "gpt-5.4"
    GRAPHITI_OPERATION_TIMEOUT_SECONDS: int = 30
    GRAPHITI_ERROR_COOLDOWN_SECONDS: int = 120

    # Agent API runtime guardrails
    AGENT_CHAT_TIMEOUT_SECONDS: int = 30
    AGENT_CONTEXT_TIMEOUT_SECONDS: int = 12
    AGENT_EXECUTOR_MAX_WORKERS: int = 8

    # Agent LLM runtime config (OpenAI-compatible gateway only)
    AGENT_LLM_API_KEY: str = ""
    AGENT_LLM_MODEL_NAME: str = "gpt-5.4"
    AGENT_LLM_BASE_URL: str = ""
    AGENT_LLM_USE_RESPONSES_API: bool = True
    AGENT_LLM_TEMPERATURE: float = 0.0
    AGENT_LLM_TIMEOUT_SECONDS: int = 60

    model_config = SettingsConfigDict(
        env_file=str(_ENV_FILE),
        env_file_encoding="utf-8",
        extra="ignore",
    )

settings = Settings()
