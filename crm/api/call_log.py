
from re import A
from crm.utils import parse_phone_number
import frappe

def getUndisposeCalls() -> list[dict]:
    """
    Get all undispose calls.
    """
    return frappe.db.get_list(
        "CRM Call Log",
        filters={"status": "disconnected", "telephony_medium": "Tatatel"},
    )

@frappe.whitelist(allow_guest=True)
def capture_callmatic_webhook():
    data = frappe.request.get_json()

    directions = {
        "incoming": {
            "fromTable": "Leads",
            "toTable": "Users",
        },
        "outgoing": {
            "fromTable": "Users",
            "toTable": "Leads",
        }
    }
    direction = directions.get(data.get("direction")) or {}
    fromTable = direction.get("fromTable") or ""
    toTable = direction.get("toTable") or ""

    fromNumber = parse_phone_number(data.get("fromNumber")).get("national_number")
    toNumber = parse_phone_number(data.get("toNumber")).get("national_number")

    def get_or_create_lead(mobile_no):
        if not mobile_no:
            return ""
        lead_name = frappe.db.get_value("CRM Lead", {"mobile_no": mobile_no}, "name")
        if lead_name:
            return lead_name
        default_status = frappe.db.get_value(
            "CRM Lead Status", {"type": "Lead"}, "name", order_by="creation asc"
        )
        lead = frappe.new_doc("CRM Lead")
        lead.mobile_no = mobile_no
        lead.status = default_status or ""
        lead.flags.ignore_mandatory = True
        lead.insert(ignore_permissions=True)
        return lead.name

    fromId = ""
    toId = ""
    agentId = data.get("agentId")

    if fromTable == "Leads":
        fromId = get_or_create_lead(fromNumber)
    if toTable == "Leads":
        toId = get_or_create_lead(toNumber)

    call_log = frappe.new_doc("CRM Call Log")
    call_log.telephony_medium = "Callmatic"
    call_log.telephony_id = data.get("callId")

    setattr(call_log, "from", fromNumber)
    setattr(call_log, "to", toNumber)
    call_log.from_id = fromId or data.get("fromId")
    call_log.to_id = toId or data.get("toId")
    call_log.from_table = fromTable or ""
    call_log.to_table = toTable or ""
    call_log.status = "Completed"
    call_log.dummy_call_status = data.get('status')

    call_log.medium = 'Callmatic'
    call_log.direction = data.get("direction")
    call_log.duration = data.get('duration')
    if data.get("startDate"):
        call_log.start_time = frappe.utils.get_datetime_str(
            frappe.utils.get_datetime(data.get("startDate"))
        )
    if data.get("endTime"):
        call_log.end_time = frappe.utils.get_datetime_str(
            frappe.utils.get_datetime(data.get("endTime"))
        )
    call_log.disconnect_raw = data.get('raw')
    
    call_log.save(ignore_permissions=True)


    if agentId:
        frappe.db.set_value("CRM Call Log", call_log.name, "owner", agentId)
        frappe.db.set_value("CRM Call Log", call_log.name, "modified_by", agentId)



    frappe.db.commit()


    return "success"


# Pagination/filter keys expected in request body; not used as doctype filters
GET_CALL_LOG_PARAMS = {"limit_start", "limit_page_length", "order_by"}


@frappe.whitelist(allow_guest=True)
def get_call_log():
    """
    List CRM Call Log with pagination and filtration.
    Body: filters (field names and values), limit_start (default 0), limit_page_length (default 20), order_by (e.g. "creation desc").
    Returns: { "data": [...], "total": int }.
    """
    payload = frappe.request.get_json() or {}
    limit_start = int(payload.pop("limit_start", 0))
    limit_page_length = int(payload.pop("limit_page_length", 20))
    order_by = payload.pop("order_by", None)
    # Rest of payload is filters (e.g. status, direction, from_id, ...)
    filters = {k: v for k, v in payload.items() if k not in GET_CALL_LOG_PARAMS}

    total = frappe.db.count("CRM Call Log", filters=filters or None)
    data = frappe.get_list(
        "CRM Call Log",
        filters=filters or None,
        fields=["*"],
        limit_start=limit_start,
        limit_page_length=limit_page_length,
        order_by=order_by,
        ignore_permissions=True,
    )
    return {"data": data, "total": total}
