
import frappe

def getUndisposeCalls() -> list[dict]:
    """
    Get all undispose calls.
    """
    return frappe.db.get_list(
        "CRM Call Log",
        filters={"status": "disconnected"},
    )