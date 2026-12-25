"""Streamlit frontend for Assignment Submission Tracker.

All database operations are performed strictly through the FastAPI REST API.
"""

from datetime import date
import os
from typing import Any, Optional

import pandas as pd
import requests
import streamlit as st

DEFAULT_API_URL = os.environ.get("TRACKER_API_URL", "http://127.0.0.1:8000")

st.set_page_config(
    page_title="Assignment Submission Tracker",
    page_icon="📚",
    layout="wide",
    initial_sidebar_state="expanded",
)

CUSTOM_CSS = """
<style>
    .main-header {
        background: linear-gradient(135deg, #0f172a 0%, #1e3a8a 100%);
        color: #ffffff;
        padding: 1.4rem 1.8rem;
        border-radius: 14px;
        margin-bottom: 1.2rem;
        box-shadow: 0 8px 24px rgba(15, 23, 42, 0.14);
    }
    .main-header h1 {
        margin: 0;
        font-size: 1.85rem;
        font-weight: 700;
        letter-spacing: -0.02em;
    }
    .main-header p {
        margin: 0.35rem 0 0 0;
        color: #cbd5e1;
        font-size: 0.96rem;
    }
    .kpi-card {
        background: #ffffff;
        border: 1px solid #e2e8f0;
        border-radius: 12px;
        padding: 1rem 1.2rem;
        box-shadow: 0 2px 10px rgba(15, 23, 42, 0.04);
    }
    .kpi-label {
        font-size: 0.82rem;
        font-weight: 600;
        color: #64748b;
        text-transform: uppercase;
        letter-spacing: 0.05em;
    }
    .kpi-value {
        font-size: 2rem;
        font-weight: 700;
        margin-top: 0.25rem;
        line-height: 1.1;
    }
    .kpi-sub {
        font-size: 0.8rem;
        color: #64748b;
        margin-top: 0.35rem;
    }
    .kpi-total { color: #0f172a; border-top: 4px solid #2563eb; }
    .kpi-pending { color: #b45309; border-top: 4px solid #f59e0b; }
    .kpi-submitted { color: #047857; border-top: 4px solid #10b981; }
    .kpi-late { color: #b91c1c; border-top: 4px solid #ef4444; }
</style>
"""
st.markdown(CUSTOM_CSS, unsafe_allow_html=True)


def extract_api_error(response: requests.Response) -> str:
    """Parse a clean, user-friendly error message from an API error response."""
    try:
        payload = response.json()
        if isinstance(payload, dict) and "detail" in payload:
            detail = payload["detail"]
            if isinstance(detail, list):
                return "; ".join(str(item.get("msg", item)) for item in detail)
            return str(detail)
    except ValueError:
        pass
    return f"HTTP {response.status_code}: {response.text or 'Unexpected API error.'}"


def api_request(
    method: str,
    api_url: str,
    path: str,
    *,
    params: Optional[dict[str, Any]] = None,
    json_data: Optional[dict[str, Any]] = None,
) -> tuple[bool, Any]:
    """Execute an HTTP request against the FastAPI backend."""
    url = f"{api_url.rstrip('/')}{path}"
    try:
        response = requests.request(
            method=method,
            url=url,
            params=params,
            json=json_data,
            timeout=6,
        )
    except requests.RequestException as exc:
        return False, f"Cannot reach backend API at {api_url}. ({exc})"

    if response.ok:
        return True, response.json()
    return False, extract_api_error(response)


def render_kpi_card(label: str, value: Any, subtext: str, css_class: str) -> None:
    """Render a styled KPI summary card."""
    st.markdown(
        f"""
        <div class="kpi-card {css_class}">
            <div class="kpi-label">{label}</div>
            <div class="kpi-value">{value}</div>
            <div class="kpi-sub">{subtext}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def style_status_cell(val: str) -> str:
    """Apply subtle color styling to the Status column in DataFrame display."""
    palette = {
        "Pending": "background-color: #fef3c7; color: #92400e; font-weight: 600;",
        "Submitted": "background-color: #d1fae5; color: #065f46; font-weight: 600;",
        "Late": "background-color: #fee2e2; color: #991b1b; font-weight: 600;",
    }
    return palette.get(val, "")


def main() -> None:
    with st.sidebar:
        st.header("System Controls")
        api_url = st.text_input("FastAPI Backend URL", value=DEFAULT_API_URL)
        ok_health, health_data = api_request("GET", api_url, "/health")
        if ok_health:
            st.success(f"API Connected | DB: `{health_data['database']}`")
        else:
            st.error("API Disconnected")
            st.caption(str(health_data))

        st.divider()
        st.subheader("Business Rules")
        st.markdown(
            "- **Pending**: No submitted date entered.\n"
            "- **Submitted**: Submitted on or before Due Date.\n"
            "- **Late**: Submitted **after** Due Date."
        )
        st.subheader("Validation Rules")
        st.markdown(
            "- **Student USN**: Required, 4-20 alphanumeric/hyphen characters with at least one digit.\n"
            "- **Subject**: Required, 2-100 characters.\n"
            "- **Due Date**: Required valid date (`YYYY-MM-DD`)."
        )
        if st.button("Refresh Dashboard", use_container_width=True):
            st.rerun()

    st.markdown(
        """
        <div class="main-header">
            <h1>Assignment Submission Tracker</h1>
            <p>Digital submission management, automated Late flagging, search &amp; filtering, and live status analytics via FastAPI + SQLite.</p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    if not ok_health:
        st.warning(
            "Start the FastAPI backend first (`uvicorn backend.main:app --reload`) to load and manage submissions."
        )
        st.stop()

    # Flash message support after add/edit/delete
    if "flash_success" in st.session_state:
        st.success(st.session_state.pop("flash_success"))

    # --- SUMMARY DASHBOARD ---
    ok_summary, summary = api_request("GET", api_url, "/api/submissions/summary")
    if not ok_summary:
        st.error(f"Failed to load summary dashboard: {summary}")
        st.stop()

    c1, c2, c3, c4 = st.columns(4)
    with c1:
        render_kpi_card(
            "Total Submissions",
            summary["total"],
            f"On-Time Rate: {summary['on_time_rate']}%",
            "kpi-total",
        )
    with c2:
        render_kpi_card(
            "Pending",
            summary["pending"],
            "Awaiting student submission",
            "kpi-pending",
        )
    with c3:
        render_kpi_card(
            "Submitted",
            summary["submitted"],
            "Submitted on or before due date",
            "kpi-submitted",
        )
    with c4:
        render_kpi_card(
            "Late",
            summary["late"],
            "Flagged after due date",
            "kpi-late",
        )

    st.markdown("")

    # Charts Row
    chart_col1, chart_col2 = st.columns(2)
    with chart_col1:
        with st.container(border=True):
            st.subheader("Status Breakdown")
            status_df = pd.DataFrame(
                {
                    "Status": ["Pending", "Submitted", "Late"],
                    "Count": [summary["pending"], summary["submitted"], summary["late"]],
                }
            ).set_index("Status")
            st.bar_chart(status_df, height=220, color="#2563eb")

    with chart_col2:
        with st.container(border=True):
            st.subheader("Submissions by Subject")
            by_subject = summary.get("by_subject", [])
            if by_subject:
                subj_df = pd.DataFrame(by_subject).set_index("subject")[
                    ["pending", "submitted", "late"]
                ]
                subj_df.columns = ["Pending", "Submitted", "Late"]
                st.bar_chart(subj_df, height=220)
            else:
                st.info("No records yet to chart by subject.")

    # --- MAIN WORKSPACE TABS ---
    tab_records, tab_add, tab_manage, tab_api = st.tabs(
        [
            "Records & Search",
            "Add Submission",
            "Edit & Delete Record",
            "API Reference",
        ]
    )

    # TAB 1: VIEW, SEARCH & FILTER
    with tab_records:
        st.subheader("Search & Filter Submissions")
        f1, f2, f3, f4 = st.columns([2, 1.3, 1.5, 1.2])
        with f1:
            search_kw = st.text_input(
                "Keyword Search",
                placeholder="Search USN, Subject, Status, or Date...",
            )
        with f2:
            filter_status = st.selectbox(
                "Status",
                options=["All", "Pending", "Submitted", "Late"],
            )
        with f3:
            filter_usn = st.text_input("Filter by Student USN", placeholder="e.g., 1TD25CS023")
        with f4:
            filter_subject = st.text_input("Filter by Subject", placeholder="e.g., DBMS")

        d1, d2, d3, d4 = st.columns([1.3, 1.3, 1.2, 1.2])
        with d1:
            filter_due_date = st.text_input(
                "Filter by Due Date",
                placeholder="YYYY-MM-DD",
            )
        with d2:
            filter_sub_date = st.text_input(
                "Filter by Submitted Date",
                placeholder="YYYY-MM-DD",
            )
        with d3:
            sort_by = st.selectbox(
                "Sort By",
                options=[
                    "id",
                    "student_usn",
                    "subject",
                    "due_date",
                    "submitted_date",
                    "status",
                    "updated_at",
                ],
            )
        with d4:
            sort_order = st.selectbox("Sort Order", options=["desc", "asc"])

        query_params: dict[str, str] = {
            "sort_by": sort_by,
            "sort_order": sort_order,
        }
        if search_kw.strip():
            query_params["search"] = search_kw.strip()
        if filter_status != "All":
            query_params["status"] = filter_status
        if filter_usn.strip():
            query_params["student_usn"] = filter_usn.strip()
        if filter_subject.strip():
            query_params["subject"] = filter_subject.strip()
        if filter_due_date.strip():
            query_params["due_date"] = filter_due_date.strip()
        if filter_sub_date.strip():
            query_params["submitted_date"] = filter_sub_date.strip()

        ok_list, records = api_request(
            "GET", api_url, "/api/submissions", params=query_params
        )
        if not ok_list:
            st.error(records)
        else:
            st.caption(f"Showing **{len(records)}** matching record(s).")
            if records:
                df = pd.DataFrame(records)
                display_df = df[
                    [
                        "id",
                        "student_usn",
                        "subject",
                        "due_date",
                        "submitted_date",
                        "status",
                        "updated_at",
                    ]
                ].rename(
                    columns={
                        "id": "ID",
                        "student_usn": "Student USN",
                        "subject": "Subject",
                        "due_date": "Due Date",
                        "submitted_date": "Submitted Date",
                        "status": "Status",
                        "updated_at": "Last Updated (UTC)",
                    }
                )
                display_df["Submitted Date"] = display_df["Submitted Date"].fillna("—")
                styled = display_df.style.map(style_status_cell, subset=["Status"])
                st.dataframe(styled, use_container_width=True, hide_index=True)

                csv_bytes = display_df.to_csv(index=False).encode("utf-8")
                st.download_button(
                    "Export Filtered Table (CSV)",
                    data=csv_bytes,
                    file_name="assignment_submissions.csv",
                    mime="text/csv",
                )
            else:
                st.info("No assignment submissions matched your current filters.")

    # TAB 2: ADD NEW SUBMISSION
    with tab_add:
        st.subheader("Add New Assignment Submission")
        with st.form("add_submission_form", clear_on_submit=False):
            a1, a2 = st.columns(2)
            with a1:
                new_usn = st.text_input(
                    "Student USN *",
                    placeholder="e.g., 1TD25CS023",
                )
                new_due_str = st.text_input(
                    "Due Date * (YYYY-MM-DD)",
                    value=date.today().isoformat(),
                    placeholder="YYYY-MM-DD",
                )
            with a2:
                new_subject = st.text_input(
                    "Subject *",
                    placeholder="e.g., AI-Assisted Software Development",
                )
                is_submitted = st.checkbox(
                    "Assignment has been submitted",
                    value=True,
                    help="Uncheck to record this assignment as Pending.",
                )
                new_sub_str = st.text_input(
                    "Submitted Date (YYYY-MM-DD)",
                    value=date.today().isoformat(),
                    disabled=not is_submitted,
                    placeholder="Leave unchecked above if Pending",
                )

            submitted_btn = st.form_submit_button(
                "Create Submission", type="primary", use_container_width=True
            )
            if submitted_btn:
                payload = {
                    "student_usn": new_usn,
                    "subject": new_subject,
                    "due_date": new_due_str,
                    "submitted_date": new_sub_str if is_submitted else None,
                }
                ok_create, created = api_request(
                    "POST", api_url, "/api/submissions", json_data=payload
                )
                if ok_create:
                    st.session_state["flash_success"] = (
                        f"Created submission #{created['id']} for {created['student_usn']} "
                        f"({created['subject']}) — Status: {created['status']}."
                    )
                    st.rerun()
                else:
                    st.error(f"Validation / API Error: {created}")

    # TAB 3: EDIT & DELETE RECORD
    with tab_manage:
        st.subheader("Edit or Delete Existing Submission")
        ok_all, all_records = api_request("GET", api_url, "/api/submissions")
        if not ok_all:
            st.error(all_records)
        elif not all_records:
            st.info("No records available to edit or delete.")
        else:
            options = {
                f"#{r['id']} | {r['student_usn']} | {r['subject']} ({r['status']})": r
                for r in all_records
            }
            selected_label = st.selectbox(
                "Select Submission Record", options=list(options.keys())
            )
            selected = options[selected_label]
            rec_id = selected["id"]

            with st.form(f"edit_form_{rec_id}"):
                e1, e2 = st.columns(2)
                with e1:
                    edit_usn = st.text_input("Student USN *", value=selected["student_usn"])
                    edit_due = st.text_input(
                        "Due Date * (YYYY-MM-DD)", value=selected["due_date"]
                    )
                with e2:
                    edit_subject = st.text_input("Subject *", value=selected["subject"])
                    has_sub = st.checkbox(
                        "Submitted Date Provided",
                        value=selected["submitted_date"] is not None,
                    )
                    edit_sub = st.text_input(
                        "Submitted Date (YYYY-MM-DD)",
                        value=selected["submitted_date"] or date.today().isoformat(),
                    )

                update_btn = st.form_submit_button(
                    "Save Changes", type="primary", use_container_width=True
                )
                if update_btn:
                    payload = {
                        "student_usn": edit_usn,
                        "subject": edit_subject,
                        "due_date": edit_due,
                        "submitted_date": edit_sub if has_sub else None,
                    }
                    ok_upd, upd_res = api_request(
                        "PUT",
                        api_url,
                        f"/api/submissions/{rec_id}",
                        json_data=payload,
                    )
                    if ok_upd:
                        st.session_state["flash_success"] = (
                            f"Updated submission #{rec_id} — New Status: {upd_res['status']}."
                        )
                        st.rerun()
                    else:
                        st.error(f"Update Failed: {upd_res}")

            st.divider()
            with st.container(border=True):
                st.markdown(f"#### Delete Record #{rec_id}")
                confirm_del = st.checkbox(
                    f"Confirm permanent deletion of #{rec_id} ({selected['student_usn']} - {selected['subject']})",
                    key=f"confirm_del_{rec_id}",
                )
                if st.button(
                    "Delete Submission",
                    type="secondary",
                    disabled=not confirm_del,
                ):
                    ok_del, del_res = api_request(
                        "DELETE", api_url, f"/api/submissions/{rec_id}"
                    )
                    if ok_del:
                        st.session_state["flash_success"] = del_res["message"]
                        st.rerun()
                    else:
                        st.error(f"Delete Failed: {del_res}")

    # TAB 4: API REFERENCE
    with tab_api:
        st.subheader("REST API Endpoints (FastAPI)")
        st.markdown(
            f"Interactive Swagger documentation is available at [`{api_url}/docs`]({api_url}/docs)."
        )
        endpoints_df = pd.DataFrame(
            [
                {"Method": "GET", "Endpoint": "/health", "Purpose": "Health and DB status check"},
                {
                    "Method": "GET",
                    "Endpoint": "/api/submissions/summary",
                    "Purpose": "Status counts & subject breakdown",
                },
                {
                    "Method": "GET",
                    "Endpoint": "/api/submissions",
                    "Purpose": "List, search, and filter records",
                },
                {
                    "Method": "GET",
                    "Endpoint": "/api/submissions/{id}",
                    "Purpose": "Fetch single record by ID",
                },
                {
                    "Method": "POST",
                    "Endpoint": "/api/submissions",
                    "Purpose": "Create submission with validation",
                },
                {
                    "Method": "PUT",
                    "Endpoint": "/api/submissions/{id}",
                    "Purpose": "Update submission & recompute status",
                },
                {
                    "Method": "DELETE",
                    "Endpoint": "/api/submissions/{id}",
                    "Purpose": "Delete submission record",
                },
            ]
        )
        st.table(endpoints_df)
        st.json(summary)


if __name__ == "__main__":
    main()
