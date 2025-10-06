import operator
from typing import TypedDict, Annotated, List, Dict, Optional

from langchain_core.messages import AnyMessage


class AgentState(TypedDict):
    messages: Annotated[List[AnyMessage], operator.add]
    user_id: str
    customer_profile: Optional[Dict]
    selected_service_id: Optional[str]
    booking_details: Dict
