import json
import logging
from typing import Dict

from langchain_core.output_parsers import StrOutputParser
from langchain_core.prompts import ChatPromptTemplate
from langchain_openai import ChatOpenAI

logger = logging.getLogger(__name__)


class BookingDetailsExtractor:
    def __init__(self, llm: ChatOpenAI):
        self._llm = llm

    async def extract_booking_details(self, user_message: str, conversation_history: str) -> Dict:
        try:
            extraction_prompt = self._create_extraction_prompt()
            chain = extraction_prompt | self._llm | StrOutputParser()

            llm_response = chain.invoke({"conversation_history": conversation_history, "message": user_message})
            
            return self._parse_and_validate_details(llm_response)

        except Exception as error:
            logger.error(f"Booking details extraction failed: {error}")
            return {}

    def _create_extraction_prompt(self) -> ChatPromptTemplate:
        return ChatPromptTemplate.from_template("""
Extract booking details from the conversation.

CONVERSATION HISTORY:
{conversation_history}

CURRENT MESSAGE:
{message}

TASK: Extract personal details if user is providing them.

RESPONSE FORMAT (JSON only):
{{
    "customer_name": "name or null",
    "phone": "10-digit phone or null",
    "address": "address or null",
    "city": "city or null",
    "preferred_date": "DD-MM-YYYY or null",
    "preferred_time_slot": "HH:MM-HH:MM or null"
}}
""")

    def _parse_and_validate_details(self, response: str) -> Dict:
        try:
            cleaned_response = response.strip()
            if cleaned_response.startswith("```"):
                cleaned_response = (cleaned_response.replace("```json", "").replace("```", "").strip())

            raw_details = json.loads(cleaned_response)
            validated_details = {}

            if raw_details.get("customer_name") and raw_details["customer_name"] != "null":
                validated_details["customer_name"] = raw_details["customer_name"].strip()

            if raw_details.get("phone") and raw_details["phone"] != "null":
                phone_digits = "".join(filter(str.isdigit, raw_details["phone"]))
                if len(phone_digits) == 10 and phone_digits[0] in "6789":
                    validated_details["phone"] = phone_digits

            if raw_details.get("address") and raw_details["address"] != "null":
                validated_details["address"] = raw_details["address"].strip()

            if raw_details.get("city") and raw_details["city"] != "null":
                validated_details["city"] = raw_details["city"].strip().title()

            if raw_details.get("preferred_date") and raw_details["preferred_date"] != "null":
                validated_details["preferred_date"] = raw_details["preferred_date"]

            if raw_details.get("preferred_time_slot") and raw_details["preferred_time_slot"] != "null":
                validated_details["preferred_time_slot"] = raw_details["preferred_time_slot"]

            return validated_details

        except json.JSONDecodeError:
            return {}
