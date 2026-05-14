from pydantic_settings import BaseSettings, SettingsConfigDict


class DatabaseSettings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="APP_", case_sensitive=False)

    db_host: str = "db"
    db_port: int = 5432
    db_name: str = "base_crud"
    db_user: str = "postgres"
    db_password: str = "postgres"

    @property
    def sqlalchemy_url(self) -> str:
        return (
            f"postgresql+psycopg://{self.db_user}:{self.db_password}"
            f"@{self.db_host}:{self.db_port}/{self.db_name}"
        )


def get_database_settings() -> DatabaseSettings:
    return DatabaseSettings()
