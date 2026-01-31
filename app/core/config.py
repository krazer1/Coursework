from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    # ==== Подключение к базе данных ====
    database_url: str

    # ==== JWT ====
    secret_key: str
    algorithm: str = "HS256"
    access_token_expire_minutes: int = 60

    # ==== Медиа ====
    MEDIA_ROOT: str = "media"
    PRODUCTS_MEDIA_DIR: str = "media/products"

    class Config:
        env_file = ".env"


settings = Settings()