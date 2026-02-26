from datetime import datetime
import frappe
from frappe.utils import getdate, get_time
from crm.integrations.api import get_contact


'''
This file is used for webhooks for the call.
REF: https://docs.smartflo.tatatelebusiness.com/docs/webhook
'''

def _create_lead_if_not_exists(phone_number):
    """Return a CRM Lead doc for the given phone: existing lead if found, else create one."""
    result = get_contact(phone_number)
    # get_contact returns a lead dict (with "name" = lead name), a contact dict, or {"mobile_no": ...}
    if result.get("name") and frappe.db.exists("CRM Lead", result["name"]):
        return frappe.get_doc("CRM Lead", result["name"])
    # No CRM Lead found: create one (Lead requires person or organization name)
    lead = frappe.new_doc("CRM Lead")
    lead.mobile_no = phone_number
    lead.first_name = phone_number or "Unknown"
    lead.insert(ignore_permissions=True)
    return lead


def _parse_call_timestamp(start_date, start_time):
    """Parse start_date and start_time; supports '2/24/2026' and '2:19:58' or ISO-style."""
    if not start_date or not start_time:
        return None
    try:
        # Smartflo format: "2/24/2026", "2:19:58"
        if isinstance(start_date, str) and "/" in start_date and isinstance(start_time, str):
            date_obj = datetime.strptime(start_date.strip(), "%m/%d/%Y").date()
            time_obj = datetime.strptime(start_time.strip(), "%H:%M:%S").time()
            return datetime.combine(date_obj, time_obj)
    except (ValueError, TypeError):
        pass
    try:
        date_obj = getdate(start_date) if isinstance(start_date, str) else start_date
        time_obj = get_time(start_time) if isinstance(start_time, str) else start_time
        return datetime.combine(date_obj, time_obj)
    except (ValueError, TypeError):
        return None


def _get_user_for_agent_email(agent_email):
    """
    Look up smartflo_agent_user_mapping by agent_id = agent_email; return linked user id or None.
    """
    if not agent_email:
        return None
    name = frappe.db.get_value(
        "smartflo_agent_user_mapping",
        {"agent_id": agent_email},
        "user",
    )
    return name


def _parse_duration(value):
    """Parse duration from webhook payload (string or int) to seconds (int). Return None if missing/invalid."""
    if value is None:
        return None
    try:
        return int(value)
    except (TypeError, ValueError):
        return None


@frappe.whitelist(allow_guest=True)
def outbound_connected():
    request_body = frappe.request.get_json() or {}
    print("-------------connected webhook request_body----------------")
    print(request_body)
    print("-------------connected webhook request_body_end----------------")
    # Payload: call_id, call_to_number (customer), agent_number, agent[], start_date, start_time, etc.
    call_id = request_body.get("call_id")
    agent_number = request_body.get("agent_number")
    to_number = request_body.get("call_to_number")  # customer number
    status = "In Progress"
    duration = request_body.get("duration")
    start_date = request_body.get("start_date")
    start_time = request_body.get("start_time")
    agent_list = request_body.get("agent") or {}
    if(type(agent_list) == dict):
        agent_email = agent_list.get("email")
    else:
        agent_email = agent_list[0].get("email") if agent_list else None
        
    target_user = _get_user_for_agent_email(agent_email)
    timestamp = _parse_call_timestamp(start_date, start_time)

    # Lead = customer being called (outbound)
    lead = _create_lead_if_not_exists(to_number)

    new_call_log_doc = {
        "doctype": "CRM Call Log",
        "id": call_id,
        "type": "Outgoing",
        "from": agent_number,
        "to": to_number,
        "status": status,
        "caller": target_user or None,
        "duration": duration,
        "start_time": timestamp,
        "reference_doctype": "CRM Lead",
        "reference_docname": lead.name,
        "connect_raw": request_body,
    }

    call_log = frappe.get_doc(new_call_log_doc)
    call_log.insert(ignore_permissions=True)
    frappe.db.commit()

    # Resolve user from agent[0].email via smartflo_agent_user_mapping; fallback to Administrator
    agent_list = request_body.get("agent") or []
    agent_email = agent_list[0].get("email") if agent_list else None
    target_user = _get_user_for_agent_email(agent_email)

    print(agent_number)
    print(to_number)

    if target_user is not None:
        print("Triggering call connected event for user: ", target_user)
        frappe.publish_realtime(
        event="smartflo.call_connected",
        message={
            "call_log_name": call_log.name,
            "lead_name": lead.name,
            "timestamp": timestamp,
            "from_number": agent_number,
            "to_number": to_number,
            },
            user=target_user,
        )

    return {"message": "outbound connected"}

@frappe.whitelist(allow_guest=True)
def inbound_connected():
    return {"message": "inbound connected"}

@frappe.whitelist(allow_guest=True)
def outbound_disconnected():
    request_body = frappe.request.get_json()
    print(request_body)

    # get the call id from the request body
    call_id = request_body.get("call_id")
    from_number = request_body.get("agent_number")
    print(call_id, from_number)

    if not frappe.db.exists("CRM Call Log", call_id):
        return {"message": "disconnected", "error": "call log not found"}

    # get the call log from the call log table
    call_log = frappe.get_doc("CRM Call Log", call_id)
    print(call_log)

    # update the call log status, duration, and store raw webhook payload
    call_log.status = "Disconnected"
    duration_seconds = _parse_duration(request_body.get("duration"))
    if duration_seconds is not None:
        call_log.duration = duration_seconds
    call_log.disconnect_raw = request_body
    call_log.save(ignore_permissions=True)
    frappe.db.commit()

    agentEmail = request_body.get("answered_agent")[0].get('email');
    target_user = _get_user_for_agent_email(agentEmail)
    
    msg_body = {
        "message": "call disconnected",
        "call_id": call_id,
    }

    if target_user:
        frappe.publish_realtime(
            event="smartflo.call_disconnected",
            message=msg_body,
            user=target_user,
        )

    return {"message": "disconnected"}

@frappe.whitelist(allow_guest=True)
def dispose_call():
    request_body = frappe.request.get_json()
    print(request_body)

    # get the call id from the request body
    call_id = request_body.get("call_id")
    from_number = request_body.get("agent_number")
    print(call_id, from_number)

    if not frappe.db.exists("CRM Call Log", call_id):
        return {"message": "call disposed", "error": "call log not found"}

    # get the call log from the call log table
    call_log = frappe.get_doc("CRM Call Log", call_id)
    print(call_log)

    # disposition: Smartflo sends "disposition" as dict {name, code, note} or string; normalize to string for Data field
    disposition = request_body.get("disposition") or request_body.get("sub_disposition") or request_body.get("status")
    print("====")
    print(disposition)
    print("====")
    if disposition:
        if isinstance(disposition, dict):
            call_log.disposition = disposition.get("name") or disposition.get("code") or ""
        else:
            call_log.disposition = disposition

    # update the call log status, duration, and store raw webhook payload
    call_log.status = "Disposed"
    duration_seconds = _parse_duration(request_body.get("duration"))
    if duration_seconds is not None:
        call_log.duration = duration_seconds
    call_log.disposition_raw = request_body
    call_log.save(ignore_permissions=True)
    frappe.db.commit()

    frappe.publish_realtime(
        event="smartflo.call_disposed",
        message={"message": "call disposed", "call_id": call_id},
        user="Administrator",
    )
    return {"message": "call disposed"}