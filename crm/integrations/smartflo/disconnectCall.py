'''
Disconnect a Smartflo call and update CRM Call Log status to Disconnected.

REF: https://docs.smartflo.tatatelebusiness.com/reference/v1dialerdisconnect_call
'''
import frappe
from crm.integrations.smartflo.util.apiWrapper import execute_smartflo_api
import crm.integrations.smartflo.util.urls as urls

CALL_LOG_DOCTYPE = "CRM Call Log"
STATUS_DISCONNECTED = "Disconnected"


def _get_call_id_from_request(call_id: str | None) -> str | None:
	"""Get call_id from argument or request body."""
	if call_id is not None:
		return call_id
	payload = frappe.request.get_json() if frappe.request.is_json else frappe.form_dict
	payload = payload or {}
	return payload.get("call_id") or payload.get("callId")


@frappe.whitelist()
def disconnectCall(call_id: str | None = None) -> str:
	"""
	Disconnect a Smartflo call by call_id and set CRM Call Log status to Disconnected.
	Expects call_id in request body or as argument.
	"""
	user = frappe.session.user
	if not user:
		frappe.throw(frappe._("User not found"))

	call_id = _get_call_id_from_request(call_id)
	if not call_id:
		frappe.throw(frappe._("call_id is required"))

	api_config = urls.disconnect_call_config
	body = {"call_id": call_id}

	try:
		execute_smartflo_api(api_config["url"], api_config["headers"], api_config["method"], body, user)
	except Exception as e:
		frappe.throw(frappe._(f"Failed to disconnect call: {getattr(e, 'message', str(e))}"))

	# Update CRM Call Log status to Disconnected
	if frappe.db.exists(CALL_LOG_DOCTYPE, call_id):
		call_log = frappe.get_doc(CALL_LOG_DOCTYPE, call_id)
		call_log.status = STATUS_DISCONNECTED
		call_log.save(ignore_permissions=True)
		frappe.db.commit()

	return "success"
