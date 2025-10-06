import json
import logging
from datetime import datetime, timedelta
from typing import Optional

from langchain_core.output_parsers import StrOutputParser
from langchain_core.prompts import ChatPromptTemplate
from langchain_openai import ChatOpenAI

logger = logging.getLogger(__name__)


class DateExtractor:
    def __init__(self, llm: ChatOpenAI):
        self._llm = llm

    async def extract_date(self, user_message: str) -> Optional[str]:
        try:
            today = datetime.now().strftime("%d-%m-%Y")
            tomorrow = (datetime.now() + timedelta(days=1)).strftime("%d-%m-%Y")

            date_prompt = self._create_date_prompt()
            chain = date_prompt | self._llm | StrOutputParser()

            llm_response = chain.invoke({"message": user_message, "today": today, "tomorrow": tomorrow})

            extraction_result = self._parse_date_response(llm_response)

            if extraction_result and extraction_result.get("date_found") and extraction_result.get(
                    "date_confidence") != "low":
                logger.info(f"Extracted date: {extraction_result['date_found']}")
                return extraction_result["date_found"]

            return None

        except Exception as error:
            logger.error(f"Date extraction failed: {error}")
            return None

    def _create_date_prompt(self) -> ChatPromptTemplate:
        return ChatPromptTemplate.from_template("""
Extract date information from this message.

MESSAGE: {message}

TASK: Find specific date mentions and convert to DD-MM-YYYY format.

TODAY: {today}
TOMORROW: {tomorrow}

RESPONSE FORMAT (JSON only):
{{
    "date_found": "DD-MM-YYYY or null",
    "date_confidence": "high/medium/low"
}}
""")

    def _parse_date_response(self, response: str) -> Optional[dict]:
        try:
            cleaned_response = response.strip()
            # Remove ```json at the start and ``` at the end if present
            if cleaned_response.startswith('```json'):
                cleaned_response = cleaned_response[len('```json'):].strip()
            if cleaned_response.endswith('```'):
                cleaned_response = cleaned_response[:-3].strip()
            return json.loads(cleaned_response)
        except json.JSONDecodeError:
            return None
