from pydantic_settings import BaseSettings, SettingsConfigDict


class AppSettings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="APP_", case_sensitive=False)

    api_prefix: str = "/api/v1"
    version: str = "v0.0.0"
    allow_origins: list[str] = []


class SimilaritySearchSettings(BaseSettings):
    """Settings for similarity search."""

    model_config = SettingsConfigDict(env_prefix="SIMILARITY_SEARCH_", case_sensitive=False)

    top_k: int = 5
    threshold: float = 0.95


class HybridSearchSettings(BaseSettings):
    """Settings for hybrid (keyword + semantic) search fused with Reciprocal Rank Fusion."""

    model_config = SettingsConfigDict(env_prefix="HYBRID_SEARCH_", case_sensitive=False)

    candidates: int = 50
    rrf_k: int = 60
    keyword_weight: float = 1.0
    semantic_weight: float = 1.0
    min_semantic_chars: int = 4
    semantic_min_score: float = 0.3


class AuthSettings(BaseSettings):
    """Settings for auth tokens."""

    model_config = SettingsConfigDict(env_prefix="AUTH_", case_sensitive=False)

    token_expire_days: int = 30


class PaginationSettings(BaseSettings):
    """Settings for pagination."""

    model_config = SettingsConfigDict(env_prefix="PAGINATION_", case_sensitive=False)

    limit: int = 10


app_settings = AppSettings()
similarity_search_settings = SimilaritySearchSettings()
hybrid_search_settings = HybridSearchSettings()
auth_settings = AuthSettings()
pagination_settings = PaginationSettings()
