
from database.db_manager import get_connection


class ResourceManagementAgent:
    """Agent 2: Finds suitable and available campus rooms."""

    def find_suitable_rooms(self, analysed_request):

        connection = get_connection()

        try:
            participants = analysed_request["participants"]
            required_facilities = analysed_request["required_facilities"]

            booking_date = analysed_request["booking_date"]
            start_time = analysed_request["start_time"]
            end_time = analysed_request["end_time"]

            # Get active rooms with sufficient capacity
            rooms = connection.execute("""
                SELECT *
                FROM rooms
                WHERE is_active = 1
                AND capacity >= ?
                ORDER BY capacity ASC
            """, (participants,)).fetchall()

            suitable_rooms = []

            for room in rooms:

                room_id = room["room_id"]

                # Get facilities available in this room
                facility_rows = connection.execute("""
                    SELECT facility_name
                    FROM facilities
                    WHERE room_id = ?
                """, (room_id,)).fetchall()

                room_facilities = [
                    item["facility_name"]
                    for item in facility_rows
                ]

                # Check whether all requested facilities exist
                if not all(
                    facility in room_facilities
                    for facility in required_facilities
                ):
                    continue

                # Check for overlapping confirmed bookings
                conflict = connection.execute("""
                    SELECT COUNT(*) AS total
                    FROM allocations a
                    JOIN booking_requests b
                    ON a.request_id = b.request_id
                    WHERE a.room_id = ?
                    AND a.status = 'Confirmed'
                    AND b.booking_date = ?
                    AND b.start_time < ?
                    AND b.end_time > ?
                """, (
                    room_id,
                    booking_date,
                    end_time,
                    start_time
                )).fetchone()

                if conflict["total"] > 0:
                    continue

                # Room satisfies all requirements
                suitable_rooms.append({
                    "room_id": room["room_id"],
                    "room_name": room["room_name"],
                    "building": room["building"],
                    "capacity": room["capacity"],
                    "room_type": room["room_type"],
                    "facilities": room_facilities
                })

            return {
                "success": True,
                "candidates": suitable_rooms,
                "message": (
                    "Suitable rooms found."
                    if suitable_rooms
                    else "No suitable rooms available."
                )
            }

        except Exception as error:
            return {
                "success": False,
                "candidates": [],
                "message": str(error)
            }

        finally:
            connection.close()
