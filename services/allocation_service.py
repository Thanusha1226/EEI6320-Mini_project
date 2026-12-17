
from database.db_manager import get_pending_requests_by_priority

from agents.request_agent import RequestAnalysisAgent
from agents.resource_agent import ResourceManagementAgent
from agents.allocation_agent import AllocationDecisionAgent


class AllocationService:
    """
    Coordinates the three intelligent agents
    to process campus booking requests.
    """

    def __init__(self):
        self.request_agent = RequestAnalysisAgent()
        self.resource_agent = ResourceManagementAgent()
        self.allocation_agent = AllocationDecisionAgent()

    def process_request(self, request, dry_run=False):

        request_id = request["request_id"]

        # AGENT 1: Request Analysis
        analysis = self.request_agent.analyse_request(request)

        if not analysis["success"]:
            return {
                "request_id": request_id,
                "status": "Failed",
                "message": analysis["message"]
            }

        analysed_request = analysis["data"]

        # AGENT 2: Resource Management
        resource_result = self.resource_agent.find_suitable_rooms(
            analysed_request
        )

        if not resource_result["success"]:
            return {
                "request_id": request_id,
                "status": "Failed",
                "message": resource_result["message"]
            }

        candidates = resource_result["candidates"]

        if not candidates:
            return {
                "request_id": request_id,
                "status": "Unavailable",
                "message": "No suitable room is currently available."
            }

        # AGENT 3: Allocation Decision
        decision = self.allocation_agent.select_best_room(
            analysed_request,
            candidates
        )

        if not decision["success"]:
            return {
                "request_id": request_id,
                "status": "Failed",
                "message": decision["message"]
            }

        selected_room = decision["selected_room"]

        # DRY RUN: Evaluate without changing the database
        if dry_run:
            return {
                "request_id": request_id,
                "status": "Evaluated",
                "room": selected_room["room_name"],
                "score": round(selected_room["score"], 2),
                "message": "Room evaluated successfully. No allocation saved."
            }

        # SAVE THE ALLOCATION
        allocation_result = self.allocation_agent.save_allocation(
            request_id,
            selected_room["room_id"]
        )

        if not allocation_result["success"]:
            return {
                "request_id": request_id,
                "status": "Failed",
                "message": allocation_result["message"]
            }

        return {
            "request_id": request_id,
            "status": "Allocated",
            "room": selected_room["room_name"],
            "score": round(selected_room["score"], 2),
            "message": allocation_result["message"]
        }

    def process_pending_requests(self, dry_run=False, limit=None):

        pending_requests = get_pending_requests_by_priority()

        if limit is not None:
            pending_requests = pending_requests[:limit]

        results = []

        for request in pending_requests:

            result = self.process_request(
                request,
                dry_run=dry_run
            )

            results.append(result)

        return {
            "total_processed": len(results),
            "results": results
        }
