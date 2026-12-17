
class RequestAnalysisAgent:
    """Agent 1: Analyses campus resource booking requests."""

    def analyse_request(self, request):

        # Extract request information
        request_id = request["request_id"]
        participants = request["participant_count"]
        priority = request["priority"]

        # Convert comma-separated facilities into a list
        facilities = [
            facility.strip()
            for facility in request["required_facilities"].split(",")
            if facility.strip()
        ]

        # Validate the booking request
        if participants <= 0:
            return {
                "success": False,
                "message": "Invalid participant count."
            }

        if priority not in ["Low", "Medium", "High"]:
            return {
                "success": False,
                "message": "Invalid request priority."
            }

        # Prepare analysed request
        analysed_request = {
            "request_id": request_id,
            "requester_name": request["requester_name"],
            "purpose": request["purpose"],
            "participants": participants,
            "booking_date": request["booking_date"],
            "start_time": request["start_time"],
            "end_time": request["end_time"],
            "priority": priority,
            "required_facilities": facilities,
            "status": "Analysed"
        }

        return {
            "success": True,
            "data": analysed_request,
            "message": "Request analysed successfully."
        }
