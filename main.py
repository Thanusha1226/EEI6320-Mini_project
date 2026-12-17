
from database.db_manager import get_connection
from agents.request_agent import RequestAnalysisAgent
from agents.resource_agent import ResourceManagementAgent
from agents.allocation_agent import AllocationDecisionAgent

connection = get_connection()

try:
    request = connection.execute("""
        SELECT *
        FROM booking_requests
        WHERE request_id = 1
    """).fetchone()

    request = dict(request)

finally:
    connection.close()


print("\n===== SMARTCAMPUS AI ALLOCATION TEST =====")

# AGENT 1
print("\n[AGENT 1] Request Analysis")

request_agent = RequestAnalysisAgent()
analysis = request_agent.analyse_request(request)

print(analysis["message"])

if not analysis["success"]:
    exit()

analysed_request = analysis["data"]

# AGENT 2
print("\n[AGENT 2] Resource Management")

resource_agent = ResourceManagementAgent()

resource_result = resource_agent.find_suitable_rooms(
    analysed_request
)

print("Suitable rooms:", len(resource_result["candidates"]))

if not resource_result["success"] or not resource_result["candidates"]:
    print(resource_result["message"])
    exit()

# AGENT 3
print("\n[AGENT 3] Allocation Decision")

allocation_agent = AllocationDecisionAgent()

decision = allocation_agent.select_best_room(
    analysed_request,
    resource_result["candidates"]
)

if not decision["success"]:
    print(decision["message"])
    exit()

for room in decision["all_candidates"]:
    print(
        room["room_name"],
        "- Score:",
        round(room["score"], 2)
    )

selected_room = decision["selected_room"]

print("\nSelected Room:", selected_room["room_name"])

# SAVE ALLOCATION
result = allocation_agent.save_allocation(
    request["request_id"],
    selected_room["room_id"]
)

print("\nAllocation Result:", result["message"])
