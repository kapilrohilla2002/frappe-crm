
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


def _build_call_log_filters(payload):
    """
    Build filters for CRM Call Log from payload.
    Supports:
    - Dict-style: {"owner": "x", "status": "Completed"} -> AND of field=value.
    - List-style via "or": {"or": [["from", "in", [...]], ["to", "in", [...]]]} -> OR block.
    - List-style via "filters": {"filters": [["or", ...], ...]} -> exact list passed to Frappe.
    Combines dict-style conditions with list-style (dict AND list).
    """
    list_filters = []
    if "filters" in payload and isinstance(payload.get("filters"), list):
        list_filters = payload.pop("filters")
    elif "or" in payload and isinstance(payload.get("or"), list):
        or_conds = payload.pop("or")
        if or_conds:
            list_filters = [or_conds[0]]
            for c in or_conds[1:]:
                list_filters.append("or")
                list_filters.append(c)

    dict_filters = {k: v for k, v in payload.items() if k not in GET_CALL_LOG_PARAMS}
    dict_list = [[k, "=", v] for k, v in dict_filters.items()]

    if dict_list and list_filters:
        # One nested list so Frappe uses _parse_nested_filters: owner AND (from OR to)
        combined = [dict_list[0]]
        for d in dict_list[1:]:
            combined.append("and")
            combined.append(d)
        combined.append("and")
        combined.append(list_filters)
        return combined
    if list_filters:
        # Single OR group: wrap so Frappe parses [cond, "or", cond] via _condition_to_criterion
        return [list_filters]
    return dict_list if dict_list else None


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
    filters = _build_call_log_filters(payload)
    frappe.logger().info(f"filters: {filters}")
    total = frappe.db.count("CRM Call Log", filters=filters)
    data = frappe.get_list(
        "CRM Call Log",
        filters=filters,
        fields=["*"],
        limit_start=limit_start,
        limit_page_length=limit_page_length,
        order_by=order_by,
        ignore_permissions=True,
    )
    return {"data": data, "total": total}
