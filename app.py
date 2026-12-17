
import streamlit as st
import datetime

from database.db_manager import (
    get_connection,
    get_pending_requests_by_priority
)
from agents.resource_agent import ResourceManagementAgent
from services.allocation_service import AllocationService


# =====================================================
# 1. PAGE CONFIGURATION
# =====================================================

st.set_page_config(
    page_title="SmartCampus AI",
    page_icon="🏫",
    layout="wide",
    initial_sidebar_state="expanded"
)


# =====================================================
# 2. CUSTOM UI DESIGN
# =====================================================

st.markdown("""
<style>
    .main {
        background-color: #f7f9fc;
    }

    .block-container {
        padding-top: 1.8rem;
        padding-bottom: 2rem;
    }

    [data-testid="stSidebar"] {
        background-color: #10243a;
    }

    [data-testid="stSidebar"] * {
        color: #ffffff;
    }

    [data-testid="stMetric"] {
        background-color: white;
        padding: 18px;
        border-radius: 12px;
        border: 1px solid #e5eaf1;
        box-shadow: 0 2px 8px rgba(0,0,0,0.04);
    }

    div.stButton > button {
        border-radius: 8px;
        min-height: 42px;
        font-weight: 600;
    }

    div[data-testid="stForm"] {
        background-color: white;
        padding: 22px;
        border-radius: 12px;
        border: 1px solid #e5eaf1;
    }

    .app-subtitle {
        color: #64748b;
        font-size: 15px;
    }

    .section-heading {
        font-weight: 700;
        color: #19324d;
    }
</style>
""", unsafe_allow_html=True)


# =====================================================
# 3. SESSION STATE
# =====================================================

if "processing_results" not in st.session_state:
    st.session_state.processing_results = None

if "preview_results" not in st.session_state:
    st.session_state.preview_results = None

if "booking_success" not in st.session_state:
    st.session_state.booking_success = None


# =====================================================
# 4. DATABASE HELPER FUNCTIONS
# =====================================================

def get_data(query, parameters=()):
    connection = get_connection()

    try:
        rows = connection.execute(
            query, parameters
        ).fetchall()

        return [dict(row) for row in rows]

    finally:
        connection.close()


def get_dashboard_statistics():

    rooms = get_data("""
        SELECT room_id
        FROM rooms
        WHERE is_active = 1
    """)

    requests = get_data("""
        SELECT request_id
        FROM booking_requests
    """)

    allocations = get_data("""
        SELECT allocation_id
        FROM allocations
        WHERE status = 'Confirmed'
    """)

    pending = get_pending_requests_by_priority()

    return {
        "rooms": len(rooms),
        "requests": len(requests),
        "pending": len(pending),
        "allocations": len(allocations)
    }


FACILITIES = [
    "Computers",
    "Projector",
    "Wi-Fi",
    "Sound System",
    "Whiteboard"
]


# =====================================================
# 5. SIDEBAR NAVIGATION
# =====================================================

st.sidebar.markdown("# 🏫 SmartCampus AI")
st.sidebar.caption("Intelligent Campus Resource Management")

st.sidebar.divider()

page = st.sidebar.radio(
    "MAIN MENU",
    [
        "Dashboard",
        "New Booking",
        "Room Availability",
        "Allocations"
    ],
    label_visibility="visible"
)

st.sidebar.divider()

st.sidebar.markdown("### System Information")
st.sidebar.caption("Python Multi-Agent System")
st.sidebar.caption("SQLite Database")
st.sidebar.caption("Streamlit Interface")

st.sidebar.divider()

st.sidebar.caption("EEI6320 Mini Project | OUSL")
st.sidebar.caption("SmartCampus AI | 2026 | L.T.Deemantha")


# =====================================================
# 6. DASHBOARD PAGE
# =====================================================

if page == "Dashboard":

    st.title("🏫 SmartCampus AI Dashboard")

    st.markdown(
        '<p class="app-subtitle">'
        'Intelligent campus room booking and resource allocation.'
        '</p>',
        unsafe_allow_html=True
    )

    stats = get_dashboard_statistics()

    # DASHBOARD METRICS

    col1, col2, col3, col4 = st.columns(4)

    col1.metric(
        "Total Rooms",
        stats["rooms"]
    )

    col2.metric(
        "Total Requests",
        stats["requests"]
    )

    col3.metric(
        "Pending Requests",
        stats["pending"]
    )

    col4.metric(
        "Confirmed Allocations",
        stats["allocations"]
    )

    st.divider()

    # PRIORITY QUEUE

    st.subheader("📌 Priority-Based Request Queue")

    pending = get_pending_requests_by_priority()

    if pending:

        queue_data = []

        for request in pending:
            queue_data.append({
                "Request ID": request["request_id"],
                "Requester": request["requester_name"],
                "Purpose": request["purpose"],
                "Participants": request["participant_count"],
                "Priority": request["priority"],
                "Booking Date": request["booking_date"],
                "Time": (
                    request["start_time"]
                    + " - "
                    + request["end_time"]
                )
            })

        st.dataframe(
            queue_data,
            use_container_width=True,
            hide_index=True
        )

    else:

        st.success("All booking requests have been processed.")

    st.divider()

    # INTELLIGENT AGENT PROCESSING

    st.subheader("🤖 Intelligent Agent Processing")

    st.markdown(
        "Coordinate the three intelligent agents to analyse requests, "
        "find suitable rooms and make allocation decisions."
    )

    st.info(
        "Preview evaluates requests without saving allocations. "
        "Process executes the allocation workflow and updates SQLite."
    )

    col1, col2 = st.columns(2)

    with col1:

        preview_clicked = st.button(
            "🔍 Preview Allocation",
            use_container_width=True
        )

    with col2:

        process_clicked = st.button(
            "🚀 Process Pending Requests",
            type="primary",
            use_container_width=True
        )

    allocation_service = AllocationService()

    # PREVIEW PROCESSING

    if preview_clicked:

        try:

            with st.spinner("Intelligent agents are evaluating requests..."):

                result = allocation_service.process_pending_requests(
                    dry_run=True
                )

            st.session_state.preview_results = result
            st.session_state.processing_results = None

        except Exception as error:

            st.session_state.preview_results = {
                "error": str(error)
            }

        st.rerun()

    # ACTUAL ALLOCATION PROCESSING

    if process_clicked:

        try:

            with st.spinner("Agents are processing booking requests..."):

                result = allocation_service.process_pending_requests(
                    dry_run=False
                )

            st.session_state.processing_results = result
            st.session_state.preview_results = None

        except Exception as error:

            st.session_state.processing_results = {
                "error": str(error)
            }

        st.rerun()

    # DISPLAY PREVIEW RESULTS

    if st.session_state.preview_results is not None:

        st.divider()
        st.subheader("🔍 Allocation Preview Results")

        result = st.session_state.preview_results

        if "error" in result:

            st.error(result["error"])

        else:

            st.write(
                "Requests evaluated:",
                result["total_processed"]
            )

            if result["results"]:

                preview_data = []

                for item in result["results"]:

                    preview_data.append({
                        "Request ID": item["request_id"],
                        "Status": item["status"],
                        "Selected Room": item.get("room", "N/A"),
                        "Decision Score": item.get("score", "N/A"),
                        "Message": item["message"]
                    })

                st.dataframe(
                    preview_data,
                    use_container_width=True,
                    hide_index=True
                )

            else:

                st.info("No pending requests to evaluate.")

    # DISPLAY PROCESSING RESULTS

    if st.session_state.processing_results is not None:

        st.divider()
        st.subheader("🚀 Allocation Processing Results")

        result = st.session_state.processing_results

        if "error" in result:

            st.error(
                "Processing error: " + result["error"]
            )

        else:

            results = result["results"]

            allocated_count = sum(
                1 for item in results
                if item["status"] == "Allocated"
            )

            unavailable_count = sum(
                1 for item in results
                if item["status"] == "Unavailable"
            )

            failed_count = sum(
                1 for item in results
                if item["status"] == "Failed"
            )

            col1, col2, col3 = st.columns(3)

            col1.metric(
                "Successfully Allocated",
                allocated_count
            )

            col2.metric(
                "Unavailable",
                unavailable_count
            )

            col3.metric(
                "Failed",
                failed_count
            )

            if results:

                processing_data = []

                for item in results:

                    processing_data.append({
                        "Request ID": item["request_id"],
                        "Status": item["status"],
                        "Selected Room": item.get("room", "N/A"),
                        "Decision Score": item.get("score", "N/A"),
                        "Message": item["message"]
                    })

                st.dataframe(
                    processing_data,
                    use_container_width=True,
                    hide_index=True
                )

            else:

                st.info("No pending requests were available.")

            if allocated_count > 0:

                st.success(
                    f"{allocated_count} booking request(s) "
                    "successfully allocated!"
                )

            elif results:

                st.warning(
                    "No bookings were allocated. "
                    "Check the processing results above."
                )

            st.caption(
                "The dashboard statistics above have been refreshed. "
                "Check the Allocations page for saved bookings."
            )


# =====================================================
# 7. NEW BOOKING PAGE
# =====================================================

elif page == "New Booking":

    st.title("📝 New Room Booking")

    st.markdown(
        '<p class="app-subtitle">'
        'Submit a new campus resource booking request.'
        '</p>',
        unsafe_allow_html=True
    )

    with st.form("booking_form"):

        st.subheader("Requester Information")

        col1, col2 = st.columns(2)

        with col1:

            requester_name = st.text_input(
                "Requester Name",
                placeholder="Enter your full name"
            )

        with col2:

            purpose = st.text_input(
                "Booking Purpose",
                placeholder="Example: Python Workshop"
            )

        st.divider()

        st.subheader("Booking Details")

        col1, col2 = st.columns(2)

        with col1:

            participant_count = st.number_input(
                "Number of Participants",
                min_value=1,
                max_value=500,
                value=20
            )

            booking_date = st.date_input(
                "Booking Date",
                value=datetime.date.today(),
                min_value=datetime.date.today()
            )

        with col2:

            priority = st.selectbox(
                "Booking Priority",
                ["Low", "Medium", "High"],
                index=1
            )

        col1, col2 = st.columns(2)

        with col1:

            start_time = st.time_input(
                "Start Time",
                value=datetime.time(9, 0)
            )

        with col2:

            end_time = st.time_input(
                "End Time",
                value=datetime.time(12, 0)
            )

        st.divider()

        st.subheader("Required Facilities")

        required_facilities = st.multiselect(
            "Select the facilities required",
            FACILITIES
        )

        submitted = st.form_submit_button(
            "Submit Booking Request",
            type="primary",
            use_container_width=True
        )

        if submitted:

            if not requester_name.strip():

                st.error("Please enter the requester name.")

            elif not purpose.strip():

                st.error("Please enter the booking purpose.")

            elif booking_date < datetime.date.today():

                st.error("Booking date cannot be in the past.")

            elif end_time <= start_time:

                st.error("End time must be later than start time.")

            else:

                connection = get_connection()

                try:

                    connection.execute("""
                        INSERT INTO booking_requests (
                            requester_name,
                            purpose,
                            participant_count,
                            booking_date,
                            start_time,
                            end_time,
                            priority,
                            required_facilities,
                            status
                        )
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'Pending')
                    """, (
                        requester_name.strip(),
                        purpose.strip(),
                        participant_count,
                        booking_date.isoformat(),
                        start_time.strftime("%H:%M"),
                        end_time.strftime("%H:%M"),
                        priority,
                        ", ".join(required_facilities)
                    ))

                    connection.commit()

                    st.session_state.booking_success = (
                        "Booking request submitted successfully!"
                    )

                except Exception as error:

                    st.error(f"Database error: {error}")

                finally:

                    connection.close()

    if st.session_state.booking_success:

        st.success(st.session_state.booking_success)

        if st.button("Dismiss Message"):

            st.session_state.booking_success = None
            st.rerun()


# =====================================================
# 8. ROOM AVAILABILITY PAGE
# =====================================================

elif page == "Room Availability":

    st.title("🏢 Room Availability")

    st.markdown(
        '<p class="app-subtitle">'
        'Find suitable campus rooms based on your booking requirements.'
        '</p>',
        unsafe_allow_html=True
    )

    with st.form("availability_form"):

        col1, col2 = st.columns(2)

        with col1:

            selected_date = st.date_input(
                "Booking Date",
                value=datetime.date.today(),
                min_value=datetime.date.today()
            )

            participants = st.number_input(
                "Number of Participants",
                min_value=1,
                max_value=500,
                value=20
            )

        with col2:

            start_time = st.time_input(
                "Start Time",
                value=datetime.time(9, 0)
            )

            end_time = st.time_input(
                "End Time",
                value=datetime.time(12, 0)
            )

        facilities = st.multiselect(
            "Required Facilities",
            FACILITIES
        )

        search_clicked = st.form_submit_button(
            "🔍 Search Available Rooms",
            type="primary",
            use_container_width=True
        )

    if search_clicked:

        if end_time <= start_time:

            st.error("End time must be later than start time.")

        elif selected_date < datetime.date.today():

            st.error("Please select today or a future date.")

        else:

            resource_agent = ResourceManagementAgent()

            search_request = {
                "participants": participants,
                "booking_date": selected_date.isoformat(),
                "start_time": start_time.strftime("%H:%M"),
                "end_time": end_time.strftime("%H:%M"),
                "required_facilities": facilities
            }

            try:

                with st.spinner("Checking campus room availability..."):

                    result = resource_agent.find_suitable_rooms(
                        search_request
                    )

                if result["success"] and result["candidates"]:

                    st.success(
                        f"Found {len(result['candidates'])} available room(s)."
                    )

                    st.dataframe(
                        result["candidates"],
                        use_container_width=True,
                        hide_index=True
                    )

                elif result["success"]:

                    st.warning(
                        "No suitable rooms are currently available."
                    )

                else:

                    st.error(result["message"])

            except Exception as error:

                st.error(f"Availability search failed: {error}")


# =====================================================
# 9. ALLOCATION HISTORY PAGE
# =====================================================

elif page == "Allocations":

    st.title("📋 Allocation History")

    st.markdown(
        '<p class="app-subtitle">'
        'Review confirmed room allocations and booking details.'
        '</p>',
        unsafe_allow_html=True
    )

    allocations = get_data("""
        SELECT
            a.allocation_id,
            b.request_id,
            b.requester_name,
            b.purpose,
            r.room_name,
            r.building,
            b.participant_count,
            b.booking_date,
            b.start_time,
            b.end_time,
            b.priority,
            a.status,
            a.allocated_at
        FROM allocations a
        JOIN booking_requests b
            ON a.request_id = b.request_id
        JOIN rooms r
            ON a.room_id = r.room_id
        WHERE a.status = 'Confirmed'
        ORDER BY b.booking_date DESC, b.start_time DESC
    """)

    if allocations:

        total_allocations = len(allocations)

        unique_rooms = len(set(
            item["room_name"] for item in allocations
        ))

        high_priority = sum(
            1 for item in allocations
            if item["priority"] == "High"
        )

        col1, col2, col3 = st.columns(3)

        col1.metric(
            "Total Allocations",
            total_allocations
        )

        col2.metric(
            "Rooms Used",
            unique_rooms
        )

        col3.metric(
            "High Priority Bookings",
            high_priority
        )

        st.divider()

        st.subheader("Confirmed Booking Records")

        st.dataframe(
            allocations,
            use_container_width=True,
            hide_index=True
        )

    else:

        st.info("No confirmed room allocations found.")

