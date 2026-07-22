from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    project_name: str = "MSO Backend"
    database_url: str = "sqlite:///./mso.db"
    secret_key: str = "change-me-later"
    algorithm: str = "HS256"
    access_token_expire_minutes: int = 60
    initial_admin_email: str = "admin@mso.local"
    initial_admin_password: str = "admin12345"
    initial_admin_name: str = "CMS Admin"
    cors_origins: str = "http://127.0.0.1:3000,http://localhost:3000,http://127.0.0.1:5173,http://localhost:5173"
    vk_access_token: str | None = None
    vk_api_version: str = "5.199"

    @property
    def cors_origin_list(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
    )


settings = Settings()
