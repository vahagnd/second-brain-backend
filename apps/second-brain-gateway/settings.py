from pydantic import SecretStr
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


class AuthSettings(BaseSettings):
    """Settings for auth tokens."""

    model_config = SettingsConfigDict(env_prefix="AUTH_", case_sensitive=False)

    token_expire_days: int = 30


class PaginationSettings(BaseSettings):
    """Settings for pagination."""

    model_config = SettingsConfigDict(env_prefix="PAGINATION_", case_sensitive=False)

    limit: int = 10


class AdminBootstrapSettings(BaseSettings):
    """Credentials for the initial admin created by the seed script."""

    model_config = SettingsConfigDict(env_prefix="ADMIN_", case_sensitive=False)

    username: str | None = None
    password: SecretStr | None = None


app_settings = AppSettings()
similarity_search_settings = SimilaritySearchSettings()
auth_settings = AuthSettings()
pagination_settings = PaginationSettings()
admin_bootstrap_settings = AdminBootstrapSettings()
