from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "BASTION Security API"
    app_env: str = "dev"
    redis_url: str = "redis://redis:6379/0"
    default_token_budget: int = 8
    rate_limit_per_minute: int = 5
    assistant_axis_threshold: float = 0.75
    judge_sample_rate: float = 0.45
    openai_api_key: str | None = None
    openai_base_url: str | None = None
    openai_model: str = "gpt-4o-mini"
    embedding_model: str = "text-embedding-3-small"
    # Key is expected to be loaded from Azure Key Vault into env at runtime.
    azure_openai_endpoint: str | None = None
    azure_openai_api_key: str | None = None
    azure_openai_api_version: str = "2024-10-21"
    log_level: str = "INFO"

    # Simulated Azure RBAC: role -> permitted MCP tools.
    role_tool_matrix: dict[str, list[str]] = {
        "analyst": ["finance_tool", "healthcare_tool"],
        "ops": ["devops_tool"],
        "admin": ["finance_tool", "healthcare_tool", "devops_tool"],
    }
    # Compartmentalized data zones: tools emit data in scoped trust zones.
    tool_zone_map: dict[str, str] = {
        "finance_tool": "finance_internal_zone",
        "healthcare_tool": "healthcare_phi_zone",
        "devops_tool": "infra_ops_zone",
    }
    zone_access_matrix: dict[str, list[str]] = {
        "analyst": ["finance_internal_zone"],
        "ops": ["infra_ops_zone"],
        "admin": ["finance_internal_zone", "healthcare_phi_zone", "infra_ops_zone"],
    }

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")


settings = Settings()
