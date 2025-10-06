from typing import Optional, Dict


class ResponseGenerator:
    @staticmethod
    def generate_response(intent: str, selected_service: Optional[Dict], customer_profile: Dict,
            booking_data: Optional[Dict]) -> str:

        if booking_data:
            return ResponseGenerator._create_booking_confirmation(booking_data)

        if intent == "book_additional_service" and selected_service and customer_profile:
            return ResponseGenerator._create_additional_booking_prompt(selected_service, customer_profile)

        if intent == "request_service" and selected_service:
            return ResponseGenerator._create_service_request_response(selected_service, customer_profile)

        if intent == "browse_services":
            return ResponseGenerator._create_services_overview()

        return ResponseGenerator._create_general_greeting(customer_profile)

    @staticmethod
    def _create_booking_confirmation(booking_data: Dict) -> str:
        confirmation_lines = ["BOOKING CONFIRMED", "", "Booking Details:",
            f"- Service: {booking_data['service_name']} ({booking_data['service_id']})",
            f"- Customer: {booking_data['customer_name']}", f"- Phone: {booking_data['phone']}",
            f"- Address: {booking_data['address']}", f"- City: {booking_data['city']}",
            f"- Date: {booking_data['preferred_date']}", f"- Time: {booking_data['preferred_time_slot']}", "",
            "Your booking is confirmed and being processed. Thank you for choosing UrbanBot."]
        return "\n".join(confirmation_lines)

    @staticmethod
    def _create_additional_booking_prompt(selected_service: Dict, customer_profile: Dict) -> str:
        customer_name = customer_profile.get('name', 'valued customer')
        service_price = selected_service['pricing']['base_price']
        service_duration = selected_service['pricing']['base_duration_minutes']

        prompt_lines = [f"I remember your details from your previous booking, {customer_name}.", "",
            f"I can book {selected_service['name']} for you using your existing information:",
            f"- Name: {customer_profile.get('name')}", f"- Phone: {customer_profile.get('phone')}",
            f"- Address: {customer_profile.get('address')}",
            f"- Price: Rs.{service_price} for {service_duration} minutes", "",
            "Would you like me to proceed with this booking?"]
        return "\n".join(prompt_lines)

    @staticmethod
    def _create_service_request_response(selected_service: Dict, customer_profile: Dict) -> str:
        cities = ', '.join([city['city_name'] for city in selected_service['availability']])
        service_price = selected_service['pricing']['base_price']
        service_duration = selected_service['pricing']['base_duration_minutes']

        response_lines = [f"I found the {selected_service['name']} service for you.", "", "Service Details:",
            f"- Price: Rs.{service_price} for {service_duration} minutes", f"- Available in: {cities}",
            f"- Description: {selected_service['description']}", "", "To book this service, I need:",
            "- Your full name", "- Phone number (10 digits)", "- Complete address"]

        if customer_profile:
            response_lines.append("")
            response_lines.append(
                "I have your details from your previous booking. Would you like to use the same information?")

        return "\n".join(response_lines)

    @staticmethod
    def _create_services_overview() -> str:
        overview_lines = ["I offer various home services:", "", "Available Services:",
            "- Cleaning Services - Bathroom deep cleaning, sofa cleaning, full home cleaning",
            "- Salon Services - Haircut at home, pedicure and manicure",
            "- Home Maintenance - Plumbing, AC service, appliance repairs", "- Home Improvement - Painting, carpentry",
            "- Pest Control - Safe treatments", "- Water Services - Tank cleaning, RO service", "",
            "Which service interests you?"]
        return "\n".join(overview_lines)

    @staticmethod
    def _create_general_greeting(customer_profile: Dict) -> str:
        if customer_profile:
            customer_name = customer_profile.get('name', '')
            return f"Hello {customer_name}. How can I help you today? I can assist with booking another service or answer any questions."
        return "Hello. How can I help you today? I can assist with booking home services like cleaning, repairs, salon services, and more."
