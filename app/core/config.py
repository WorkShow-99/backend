from pydantic_settings import BaseSettings, SettingsConfigDict


# class Settings(BaseSettings):
#     app_env: str = "development"

#     database_url: str
#     redis_url: str

#     jwt_secret_key: str
#     jwt_algorithm: str = "HS256"

#     access_token_expire_minutes: int = 15
#     refresh_token_expire_days: int = 7

#     model_config = SettingsConfigDict(
#         env_file=".env",
#         env_file_encoding="utf-8",
#         extra="ignore",
#     )



class Settings(BaseSettings):
    app_env: str = "development"

    database_url: str


    jwt_secret_key: str
    jwt_algorithm: str = "HS256"

    access_token_expire_minutes: int = 15
    refresh_token_expire_days: int = 7
    redis_url: str = "redis://localhost:6379/0"

    allowed_origins: list[str] = ["http://localhost:5173"]

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

settings = Settings()




