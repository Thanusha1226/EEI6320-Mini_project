
from database.db_manager import get_connection


class AllocationDecisionAgent:
    """Agent 3: Selects and allocates the best campus room."""

    def calculate_score(self, participants, capacity):
        """Calculate room capacity utilisation score."""

        return (participants / capacity) * 100

    def select_best_room(self, analysed_request, candidates):

        if not candidates:
            return {
                "success": False,
                "message": "No suitable rooms available."
            }

        participants = analysed_request["participants"]

        # Calculate scores for all candidate rooms
        scored_rooms = []

        for room in candidates:

            score = self.calculate_score(
                participants,
                room["capacity"]
            )

            scored_rooms.append({
                **room,
                "score": score
            })

        # Select the room with the highest utilisation score
        best_room = max(
            scored_rooms,
            key=lambda room: (
                room["score"],
                -room["room_id"]
            )
        )

        return {
            "success": True,
            "selected_room": best_room,
            "all_candidates": scored_rooms,
            "message": "Best room selected successfully."
        }

    def save_allocation(self, request_id, room_id):

        connection = get_connection()

        try:
            # Start a database transaction
            connection.execute("BEGIN IMMEDIATE")

            # Check that the request is still pending
            request = connection.execute("""
                SELECT *
                FROM booking_requests
                WHERE request_id = ?
            """, (request_id,)).fetchone()

            if not request or request["status"] != "Pending":
                raise ValueError(
                    "Request does not exist or is not pending."
                )

            # Check for overlapping confirmed allocations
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
                request["booking_date"],
                request["end_time"],
                request["start_time"]
            )).fetchone()

            if conflict["total"] > 0:
                raise ValueError(
                    "Selected room is already booked."
                )

            # Save the allocation
            connection.execute("""
                INSERT INTO allocations
                (request_id, room_id, status)
                VALUES (?, ?, 'Confirmed')
            """, (request_id, room_id))

            # Update booking request status
            connection.execute("""
                UPDATE booking_requests
                SET status = 'Allocated'
                WHERE request_id = ?
            """, (request_id,))

            connection.commit()

            return {
                "success": True,
                "message": "Room allocated successfully."
            }

        except (ValueError, Exception) as error:
            connection.rollback()

            return {
                "success": False,
                "message": str(error)
            }

        finally:
            connection.close()
