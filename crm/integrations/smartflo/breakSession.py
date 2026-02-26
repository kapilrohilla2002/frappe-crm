'''
This file is used to handle the break in auto-dialer session

REF: https://docs.smartflo.tatatelebusiness.com/reference/v1dialerbreak_list
REF: https://docs.smartflo.tatatelebusiness.com/reference/v1dialerpause_codeid
'''
import crm.integrations.smartflo.util.urls as urls
import frappe
import crm.integrations.smartflo.util.apiWrapper as apiWrapper
from crm.integrations.smartflo.session import _get_active_session_for_user

BREAK_LOG_DOCTYPE = "smartflo_session_break_log"


def _get_active_break_log_for_user(user: str, session_name: str) -> dict | None:
	"""Get the latest break log for user/session with no end_time (break in progress)."""
	rows = frappe.get_all(
		BREAK_LOG_DOCTYPE,
		filters={"user": user, "smartflo_session": session_name, "end_time": ["is", "not set"]},
		fields=["name"],
		order_by="start_time desc",
		limit_page_length=1,
	)
	return rows[0] if rows else None


@frappe.whitelist()
def getBreakStatus() -> dict:
	"""
	Get current break status for the API-executing user.
	Returns on_break: True if user has an active break (smartflo_session_break_log with no end_time), else False.
	"""
	user = frappe.session.user
	active_session = _get_active_session_for_user(user)
	if not active_session or not active_session.get("name"):
		return {"on_break": False}
	open_break = _get_active_break_log_for_user(user, active_session["name"])
	return {"on_break": bool(open_break)}


@frappe.whitelist()
def changeBreakStatus(break_type: str, break_code: str | None = None):
	'''
	Change the status of currently active session break.
	Creates or updates smartflo_session_break_log on start/end.
	'''
	user = frappe.session.user
	body: dict | None = None

	if break_type == "start":
		api_config = urls.start_session_break_config
		body = {"break_code": break_code}
	elif break_type == "end":
		api_config = urls.end_session_break_config
	else:
		raise Exception("Invalid break type")

	response = apiWrapper.execute_smartflo_api(
		url=api_config["url"],
		headers=api_config["headers"],
		method=api_config["method"],
		body=body,
		user=user,
	)

	# Create or update smartflo_session_break_log
	active_session = _get_active_session_for_user(user)
	session_name = active_session.get("name") if active_session else None

	if break_type == "start" and session_name and break_code:
		doc = frappe.get_doc(
			{
				"doctype": BREAK_LOG_DOCTYPE,
				"user": user,
				"break_code": break_code,
				"start_time": frappe.utils.now(),
				"smartflo_session": session_name,
			}
		)
		doc.insert(ignore_permissions=True)
		frappe.db.commit()
	elif break_type == "end" and session_name:
		open_break = _get_active_break_log_for_user(user, session_name)
		if open_break:
			doc = frappe.get_doc(BREAK_LOG_DOCTYPE, open_break["name"])
			doc.end_time = frappe.utils.now()
			doc.save(ignore_permissions=True)
			frappe.db.commit()

	return response