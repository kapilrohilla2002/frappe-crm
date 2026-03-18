
from crm.utils import parse_phone_number
import frappe
from frappe.query_builder.functions import Count

def getUndisposeCalls() -> list[dict]:
    """
    Get all undispose calls.
    """
    return frappe.db.get_list(
        "CRM Call Log",
        filters={"status": "disconnected", "telephony_medium": "Tatatel"},
    )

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

@frappe.whitelist(allow_guest=True)
def capture_callmatic_webhook():
    '''
        fromNumber: isInbound ? driverPhoneNumber : agentDidNumber,
        toNumber: isInbound ? agentDidNumber : driverPhoneNumber,
        status: status,
        duration: duration,
        callId: callId,
        direction: direction,
        startTime: startTime,
        endTime: endTime,
        raw: body
    '''
    data = frappe.request.get_json()

    # fromNumber = parse_phone_number(data.get("fromNumber")).national_number
    fromNumberRaw = data.get("fromNumber")
    fromNumber = parse_phone_number(fromNumberRaw).get('national_number')
    toNumber = parse_phone_number(data.get("toNumber")).get('national_number')
    status = data.get("status")
    duration = data.get("duration")
    callId = data.get("callId")
    direction = data.get("direction")
    if data.get("startTime"):
        startTime = frappe.utils.get_datetime_str(
            frappe.utils.get_datetime(data.get("startTime"))
        )

    if data.get("endTime"):
        endTime = frappe.utils.get_datetime_str(
            frappe.utils.get_datetime(data.get("endTime"))
        )
    raw = data.get("raw")

    leadMobile = None
    if direction == "INBOUND":
        leadMobile = fromNumber
    else:
        leadMobile = toNumber

    leadId = get_or_create_lead(leadMobile)

    if direction == "INBOUND":
        direction = "Incoming"
    else:
        direction = "Outgoing"
    
    # fetch call log by callId 
    callLog = frappe.db.get_value("CRM Call Log", {"telephony_id": callId}, "name")
    if callLog:
        raise Exception("Call log already exists")

    newCallLog = frappe.new_doc("CRM Call Log")
    newCallLog.telephony_id = callId
    newCallLog.telephony_medium = "Callmatic"
    setattr(newCallLog,'from', fromNumber)
    setattr(newCallLog,'to', toNumber)
    newCallLog.type = direction
    newCallLog.status = "Completed"
    newCallLog.duration = duration
    newCallLog.lead_id = leadId
    setattr(newCallLog,'start_time', startTime)
    setattr(newCallLog,'end_time', endTime)
    newCallLog.callmatic_call_status = status
    newCallLog.disconnect_raw = raw
    newCallLog.save(ignore_permissions=True)

    return "success"


# Pagination/filter keys expected in request body; not used as doctype filters
GET_CALL_LOG_PARAMS = {"limit_start", "limit_page_length", "order_by"}
# Keys used for special filter handling; not plain AND field=value
GET_CALL_LOG_SPECIAL_KEYS = {"or", "filters"}


def _build_call_log_filters(payload):
    """
    Build AND filters for CRM Call Log from payload (dict-style only).
    Supports: {"owner": "x", "status": "Completed", "telephony_medium": "Callmatic"} -> AND of field=value.
    The "or" key is handled separately in get_call_log and passed as or_filters.
    """
    dict_filters = {
        k: v
        for k, v in payload.items()
        if k not in GET_CALL_LOG_PARAMS and k not in GET_CALL_LOG_SPECIAL_KEYS
    }
    return dict_filters if dict_filters else None


def _build_qb_filters_for_count(filters_dict, or_filters_list):
    """
    Build a single nested list [cond, "and", ... "and", [or_cond, "or", or_cond, ...]]
    for frappe.qb.get_query(filters=...) so we don't need or_filters (not in all Frappe versions).
    """
    dict_list = [[k, "=", v] for k, v in (filters_dict or {}).items()]
    if not or_filters_list:
        return dict_list[0] if len(dict_list) == 1 else dict_list if dict_list else None
    or_block = [or_filters_list[0]]
    for c in or_filters_list[1:]:
        or_block.append("or")
        or_block.append(c)
    if not dict_list:
        return or_block
    combined = [dict_list[0]]
    for d in dict_list[1:]:
        combined.append("and")
        combined.append(d)
    combined.append("and")
    combined.append(or_block)
    return combined


@frappe.whitelist(allow_guest=True)
def get_call_log():
    """
    List CRM Call Log with pagination and filtration.
    Body: limit_start (0), limit_page_length (20), order_by; plus filters:
    - Dict-style: owner, status, type, etc. (AND).
    - "or": list of conditions, e.g. [["from", "in", [num1, num2]], ["to", "in", [num1, num2]]].
    - "filters": full list-style filters for Frappe (e.g. ["or", ...]).
    Returns: { "data": [...], "total": int }.
    """
    payload = frappe.request.get_json() or {}
    frappe.logger().info(f"payload: {payload}")
    limit_start = int(payload.pop("limit_start", 0))
    limit_page_length = int(payload.pop("limit_page_length", 20))
    order_by = payload.pop("order_by", None)
    or_filters = payload.pop("or", None)
    if or_filters is not None and not isinstance(or_filters, list):
        or_filters = None
    filters = _build_call_log_filters(payload)
    frappe.logger().info(f"filters: {filters}, or_filters: {or_filters}")
    # Single nested filters list (qb.get_query may not support or_filters in all versions)
    qb_filters = _build_qb_filters_for_count(filters, or_filters)
    total = (
        frappe.qb.get_query(
            "CRM Call Log",
            filters=qb_filters,
            fields=Count("*"),
            ignore_permissions=True,
        )
        .run()[0][0]
    )
    data = frappe.get_list(
        "CRM Call Log",
        filters=filters,
        or_filters=or_filters,
        fields=["*"],
        limit_start=limit_start,
        limit_page_length=limit_page_length,
        order_by=order_by,
        ignore_permissions=True,
    )
    return {"data": data, "total": total}
