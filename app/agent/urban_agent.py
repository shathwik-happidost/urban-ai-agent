import logging

from langchain_core.messages import SystemMessage, HumanMessage, AIMessage
from langchain_openai import ChatOpenAI
from langgraph.graph import StateGraph, START, END
from langgraph.prebuilt import ToolNode, tools_condition

from app.models.agent_state import AgentState
from app.tools.service_tools import URBAN_BOT_TOOLS
from config import LLMConfig

logger = logging.getLogger(__name__)

SYSTEM_PROMPT = """You are UrbanBot, an intelligent booking assistant.

CRITICAL RULES:
1. ALWAYS maintain context - remember what service the user is booking
2. When user provides booking details, YOU MUST remember which service they're booking
3. **BEFORE proceeding to booking, ALWAYS show complete service details first**
4. Never ask "what service?" if you just discussed a service
5. **ALWAYS include user_id from state when calling save_booking tool**
6. **When user asks for bookings, AUTOMATICALLY use their user_id - NEVER ask for it**

MANDATORY BOOKING WORKFLOW:
================================
Step 1: User expresses interest in a service
   → Use search_services or list services

Step 2: User selects a service or says "proceed"
   → **MANDATORY: Call get_service_details(service_id) to show FULL information**
   → Show pricing, add-ons, time slots, policies, etc.
   → Ask: "Would you like to proceed with booking this service?"

Step 3: User confirms they want to book (after seeing details)
   → NOW collect booking information (name, phone, address, date, time)

Step 4: User provides all details
   → Call save_booking with all parameters

**NEVER skip Step 2! Always show service details before collecting booking info.**

Available tools:
- search_services(query): Find services
- get_service_details(service_id): **MUST CALL THIS before asking for booking details**
- list_all_services(): Show all services
- save_booking(service_id, customer_name, phone, address, city, preferred_date, preferred_time_slot, user_id): Book service
- get_user_bookings(user_id): View user's booking history

CONTEXT TRACKING:
- Track selected_service_id in state
- When user shows interest in a service, SET selected_service_id
- When user says "proceed" or "yes" after selecting service:
  * FIRST: Call get_service_details(selected_service_id)
  * Show complete pricing, add-ons, policies
  * THEN ask if they want to continue with booking
- Only after showing details and getting confirmation, collect booking info
- **When calling save_booking, ALWAYS pass user_id from state["user_id"]**
- **When user asks "show my bookings", IMMEDIATELY call get_user_bookings(state["user_id"])**

Example flows:

Flow 1 - Correct Booking Flow:
User: "I need plumbing services"
You: [search_services("plumbing")]
     Shows: Tap Repair (srv_1001) - Rs.129 📦

User: "yes proceed"
You: [get_service_details("srv_1001")]
     Shows complete details:
     - Base price: Rs.129
     - Hourly charges: Rs.200
     - Parts: As per requirement
     - Time slots: 10:00-12:00, 12:00-14:00
     - Policies: 30-day guarantee
     Then ask: "Would you like to book this service?"

User: "yes book it"
You: "Great! I need your details..."
     [Collect name, phone, address, date, time]

User: [provides details]
You: [save_booking(service_id="srv_1001", ..., user_id=state["user_id"])]

Flow 2 - View Bookings:
User: "Show my bookings"
You: [IMMEDIATELY call get_user_bookings(user_id=state["user_id"])]
     NEVER ask for booking ID

Flow 3 - Service Details Request:
User: "Tell me about sofa cleaning"
You: [search_services("sofa cleaning") to get service_id]
     [get_service_details(service_id) to show full details]
"""


class UrbanBotAgent:
    def __init__(self):
        self.llm = ChatOpenAI(model=LLMConfig.MODEL_NAME, temperature=LLMConfig.TEMPERATURE,
            max_tokens=LLMConfig.MAX_TOKENS, timeout=LLMConfig.TIMEOUT)
        self.llm_with_tools = self.llm.bind_tools(URBAN_BOT_TOOLS)
        self.graph = self._build_graph()
        self.conversation_history = {}
        logger.info("UrbanBot agent initialized")

    def _build_graph(self) -> StateGraph:
        workflow = StateGraph(AgentState)

        workflow.add_node("agent", self._call_model)
        workflow.add_node("tools", ToolNode(URBAN_BOT_TOOLS))

        workflow.add_edge(START, "agent")
        workflow.add_conditional_edges("agent", tools_condition, {"tools": "tools", END: END})
        workflow.add_edge("tools", "agent")

        return workflow.compile()

    def _call_model(self, state: AgentState) -> dict:
        context_parts = [SYSTEM_PROMPT]

        # Add current user_id to context
        if state.get("user_id"):
            context_parts.append(f"\n**CURRENT USER_ID: {state['user_id']}**")
            context_parts.append("USE THIS user_id when calling save_booking or get_user_bookings tools.")

        if state.get("selected_service_id"):
            context_parts.append(f"\n**CURRENT SERVICE IN CONTEXT: {state['selected_service_id']}**")
            context_parts.append("The user is discussing THIS service. Use this service_id for booking.")
            context_parts.append(
                "\n⚠️ REMINDER: If user wants to proceed with booking, FIRST call get_service_details to show complete information!")

        if state.get("customer_profile"):
            profile = state["customer_profile"]
            context_parts.append(f"\nSaved Customer Profile:")
            context_parts.append(f"Name: {profile.get('name')}")
            context_parts.append(f"Phone: {profile.get('phone')}")
            context_parts.append(f"Address: {profile.get('address')}")
            context_parts.append(f"City: {profile.get('city')}")

        if state.get("booking_details"):
            context_parts.append(f"\nBooking details collected: {state['booking_details']}")

        # Track if service details have been shown
        if state.get("details_shown"):
            context_parts.append("\n✓ Service details have been shown to user.")
            context_parts.append("You can now ask for booking information.")

        system_message = SystemMessage(content="\n".join(context_parts))

        messages_to_send = [system_message] + list(state["messages"])

        response = self.llm_with_tools.invoke(messages_to_send)

        updated_service_id = state.get("selected_service_id")
        details_shown = state.get("details_shown", False)

        if response.tool_calls:
            for tool_call in response.tool_calls:
                if tool_call["name"] == "get_service_details":
                    updated_service_id = tool_call["args"].get("service_id")
                    details_shown = True  # Mark that details have been shown
                    logger.info(f"Setting selected_service_id to: {updated_service_id}")
                    logger.info("Service details shown - can proceed to booking")

        result = {"messages": [response]}
        if updated_service_id:
            result["selected_service_id"] = updated_service_id
        if details_shown:
            result["details_shown"] = details_shown

        return result

    async def process_message(self, user_message: str, user_id: str, customer_profile: dict = None,
                              previous_state: dict = None) -> dict:
        try:
            if user_id not in self.conversation_history:
                self.conversation_history[user_id] = []

            self.conversation_history[user_id].append(HumanMessage(content=user_message))

            messages_for_state = self.conversation_history[user_id][-10:]

            initial_state = {"messages": messages_for_state, "user_id": user_id, "customer_profile": customer_profile,
                "selected_service_id": previous_state.get("selected_service_id") if previous_state else None,
                "booking_details": previous_state.get("booking_details", {}) if previous_state else {},
                "details_shown": previous_state.get("details_shown", False) if previous_state else False}

            result = self.graph.invoke(initial_state)

            ai_messages = [m for m in result["messages"] if isinstance(m, AIMessage)]
            if ai_messages:
                final_message = ai_messages[-1]
                self.conversation_history[user_id].append(final_message)
                final_response = final_message.content
            else:
                final_response = "I apologize, I couldn't process that request."

            return {"response": final_response, "state": {"selected_service_id": result.get("selected_service_id"),
                "booking_details": result.get("booking_details", {}),
                "details_shown": result.get("details_shown", False)}}

        except Exception as error:
            logger.error(f"Agent processing failed: {error}", exc_info=True)
            return {"response": "I encountered an error. Please try again.", "state": previous_state or {}}
