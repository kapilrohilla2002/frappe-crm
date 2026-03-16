'''
This file is used to create the call session.

REF: https://docs.smartflo.tatatelebusiness.com/reference/v1dialersession_call

BODY -> campaignId (required)
'''

import frappe
from crm.integrations.smartflo.util.apiWrapper import execute_smartflo_api
import crm.integrations.smartflo.util.urls as urls

DOCTYPE = "smartflo call session"
STATUS_ACTIVE = "ACTIVE"
STATUS_INACTIVE = "INACTIVE"


def _get_campaign_id_from_request(campaign_id: str | None) -> str | None:
	"""Get campaign_id from argument or request body."""
	if campaign_id is not None:
		return campaign_id
	payload = frappe.request.get_json() if frappe.request.is_json else frappe.form_dict
	payload = payload or {}
	return payload.get("campaign_id")


def _get_active_session_for_user(user: str) -> dict | None:
	"""Get the latest ACTIVE smartflo call session for the user."""
	rows = frappe.get_all(
		DOCTYPE,
		filters={"user": user, "status": STATUS_ACTIVE},
		fields=["name", "campaignid"],
		order_by="modified desc",
		limit_page_length=1,
	)
	return rows[0] if rows else None


@frappe.whitelist()
def createCallSession(campaign_id: str | None = None) -> str:
	"""
	Start a Smartflo call session for the current user.
	Expects campaign_id (Smartflo campaign id) in request body or as arguments.
	Creates an entry in smartflo call session with status ACTIVE.
	"""
	user = frappe.session.user
	campaign_id = _get_campaign_id_from_request(campaign_id)

	if not campaign_id:
		frappe.throw(frappe._("campaign_id is required"))

	api_config = urls.change_session_status_config
	pre_api_config = urls.pre_start_session_config;
	body = {
		"startOrEnd": True,  # True = start session
		"campaignId": campaign_id,
		"logout": False,
	}
	pre_body = {
		"campaign_id": int(campaign_id),
	}
	print("-------------pre_body----------------")
	print(pre_body)
	print("-------------pre_body_end-------------------")
	print(body)
	print("--------------------------------")
	try:
		try:
			execute_smartflo_api(url=pre_api_config['url'],headers=pre_api_config['headers'], method= pre_api_config['method'], body= pre_body, user= user)
		except Exception as e:
			pass
		execute_smartflo_api(url=api_config["url"], headers= api_config["headers"], method= api_config["method"], body= body, user= user)
	except Exception as e:
		frappe.throw(frappe._(f"Failed to create call session: {getattr(e, 'message', str(e))}"))

	# Set any existing ACTIVE session for this user to INACTIVE
	frappe.db.sql(
		f"update `tab{DOCTYPE}` set status = %(status)s where user = %(user)s and status = %(active)s",
		{"status": STATUS_INACTIVE, "user": user, "active": STATUS_ACTIVE},
	)
	frappe.db.commit()

	# Create new session with ACTIVE status
	doc = frappe.get_doc(
		{
			"doctype": DOCTYPE,
			"user": user,
			"status": STATUS_ACTIVE,
			"campaignid": campaign_id,
		}
	)
	doc.insert(ignore_permissions=True)
	frappe.db.commit()

	return "success"


@frappe.whitelist()
def endCallSession() -> str:
	"""
	End a Smartflo call session for the current user.
	Fetches campaign_id from the user's ACTIVE smartflo call session in the DB.
	Updates the session status to INACTIVE.
	"""
	user = frappe.session.user
	active = _get_active_session_for_user(user)
	if not active or not active.get("campaignid"):
		frappe.throw(frappe._("No active call session found"))
	campaign_id = active["campaignid"]

	api_config = urls.change_session_status_config
	body = {
		"startOrEnd": False,  # False = end session
		"campaignId": campaign_id,
		"logout": True,
	}
	try:
		execute_smartflo_api(api_config["url"], api_config["headers"], api_config["method"], body, user)
	except Exception as e:
		err_text = str(getattr(e, "message", e) or "")
		if "No active call session found" in err_text:
			return "success"

		frappe.throw(frappe._(f"Failed to end call session: {err_text}"))

	# Update session(s) for this user and campaign to INACTIVE
	frappe.db.sql(
		f"update `tab{DOCTYPE}` set status = %(status)s where user = %(user)s and campaignid = %(campaign_id)s",
		{"status": STATUS_INACTIVE, "user": user, "campaign_id": campaign_id},
	)
	frappe.db.commit()

	return "success"


@frappe.whitelist()
def getCallSession() -> dict:
	"""
	Get the current call session for the API-executing user.
	Returns campaignId (from smartflo call session or null) and status (ACTIVE or INACTIVE).
	If no record exists, returns campaignId: null, status: INACTIVE.
	"""
	user = frappe.session.user
	active = _get_active_session_for_user(user)

	if active and active.get("campaignid"):
		return {
			"campaignId": active["campaignid"],
			"status": STATUS_ACTIVE,
		}
	return {
		"campaignId": None,
		"status": STATUS_INACTIVE,
	}
