from typing import Optional

from pydantic import BaseModel, Field


class BookingRequest(BaseModel):
    service_id: str
    customer_name: str
    phone: str
    address: str
    city: str
    preferred_date: str
    preferred_time_slot: str
    additional_notes: Optional[str] = None


class ChatMessage(BaseModel):
    message: str
    user_id: str = Field(default="user")


class IntentAnalysisResult(BaseModel):
    intent: str
    service_mentioned: Optional[str] = None
    can_reuse_customer_profile: bool = False
    wants_different_date: bool = False
    confidence: str


class ServiceMatchResult(BaseModel):
    service_id: Optional[str] = None
    service_name: Optional[str] = None
    confidence: str


class DateExtractionResult(BaseModel):
    date_found: Optional[str] = None
    date_confidence: str


class BookingDetails(BaseModel):
    customer_name: Optional[str] = None
    phone: Optional[str] = None
    address: Optional[str] = None
    city: Optional[str] = None
    preferred_date: Optional[str] = None
    preferred_time_slot: Optional[str] = None


class BotResponse(BaseModel):
    response: str
    action_type: str
    booking_data: Optional[dict] = None
    selected_service: Optional[str] = None
    customer_profile: dict
    reused_profile: bool = False
