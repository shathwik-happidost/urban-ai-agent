import os
from typing import Final

from dotenv import load_dotenv

load_dotenv()


class ApplicationConfig:
    OPENAI_API_KEY: Final[str] = os.getenv("OPENAI_API_KEY")
    TOKENIZERS_PARALLELISM: Final[str] = "false"


class LLMConfig:
    MODEL_NAME: Final[str] = "gpt-4o"
    TEMPERATURE: Final[float] = 0.1
    MAX_TOKENS: Final[int] = 2000
    TIMEOUT: Final[int] = 60


class FilePathConfig:
    SERVICE_DATA_FILE: Final[str] = "data/service.json"
    BOOKINGS_FILE: Final[str] = "data/bookings.json"
    VECTOR_STORE_DIR: Final[str] = "data/vector_store"


class ServerConfig:
    HOST: Final[str] = "0.0.0.0"
    PORT: Final[int] = 8000
    TITLE: Final[str] = "UrbanBot AI Agent"
    VERSION: Final[str] = "2.0.0"


class LoggingConfig:
    FORMAT: Final[str] = "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
    LEVEL: Final[str] = "INFO"


def initialize_environment() -> None:
    os.environ["OPENAI_API_KEY"] = ApplicationConfig.OPENAI_API_KEY
    os.environ["TOKENIZERS_PARALLELISM"] = ApplicationConfig.TOKENIZERS_PARALLELISM
