import logging

from langchain_openai import ChatOpenAI

from config import LLMConfig

logger = logging.getLogger(__name__)


class LLMService:
    def __init__(self):
        self._llm = None
        self._initialize_llm()

    def _initialize_llm(self) -> None:
        try:
            self._llm = ChatOpenAI(model=LLMConfig.MODEL_NAME, temperature=LLMConfig.TEMPERATURE,
                max_tokens=LLMConfig.MAX_TOKENS, timeout=LLMConfig.TIMEOUT)
            logger.info(f"LLM initialized with model: {LLMConfig.MODEL_NAME}")
        except Exception as error:
            logger.error(f"Failed to initialize LLM: {error}")
            raise

    @property
    def llm(self) -> ChatOpenAI:
        return self._llm
