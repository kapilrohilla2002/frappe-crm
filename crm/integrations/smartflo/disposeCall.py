'''
This File is used for disposition logic for the call.

Calls Smartflo store-disposition API and updates CRM Call Log.
REF: https://api-smartflo.tatateleservices.com/v1/dialer/store-disposition
'''

import frappe
from crm.integrations.smartflo.util.apiWrapper import execute_smartflo_api
import crm.integrations.smartflo.util.urls as urls

CALL_LOG_DOCTYPE = "CRM Call Log"


@frappe.whitelist()
def disposeCall(
	call_id: str,
	disposition: str,
	sub_disposition: str | None = None,
	comments: str | None = None,
) -> str:
	"""
	Call Smartflo store-disposition API and update CRM Call Log.
	Expects call_id (CRM Call Log name), disposition (required), sub_disposition and comments (optional).
	"""
	if not call_id or not disposition:
		frappe.throw(frappe._("call_id and disposition are required"))

	if not frappe.db.exists(CALL_LOG_DOCTYPE, call_id):
		frappe.throw(frappe._("Call log not found"))

	call_log = frappe.get_doc(CALL_LOG_DOCTYPE, call_id)
	user = frappe.session.user

	# unique_id for Smartflo: use call log's id (external/Smartflo call id) if set, else call_id
	unique_id = (call_log.get("id") or call_id).strip()

	# Call Smartflo store-disposition API
	api_config = urls.store_disposition_config

	body = {
		"disposition_status": disposition,
		"unique_id": unique_id,
	}
	
	if(sub_disposition):
		body["sub_disposition_status"] = sub_disposition

	print(body)
	try:
		execute_smartflo_api(
			api_config["url"],
			api_config["headers"],
			api_config["method"],
			body,
			user,
		)
	except Exception as e:
		frappe.throw(
			frappe._(f"Smartflo store-disposition failed: {getattr(e, 'message', str(e))}")
		)

	# Update CRM Call Log
	call_log.disposition = disposition
	call_log.disposition_raw = {
		"disposition": disposition,
		"sub_disposition": sub_disposition,
		"comments": comments,
	}
	call_log.status = "Disposed"
	call_log.save(ignore_permissions=True)
	frappe.db.commit()

	frappe.publish_realtime(
		event="smartflo.call_disposed",
		message={"message": "call disposed", "call_id": call_id},
		user=user,
	)
	return "success"
