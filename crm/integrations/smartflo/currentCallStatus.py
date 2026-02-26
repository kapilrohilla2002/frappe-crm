import frappe

CALL_LOG_DOCTYPE = "CRM Call Log"

@frappe.whitelist()
def getCurrentCallStatus():
	user = frappe.session.user
	rows = frappe.get_all(
		doctype=CALL_LOG_DOCTYPE,
		filters={"caller": user},
		order_by="start_time desc",
		limit_page_length=1,
		fields=[
			"name",
			"status",
			"type",
			"from",
			"to",
			"duration",
			"start_time",
			"end_time",
			"reference_doctype",
			"reference_docname",
		],
	)
	if not rows:
		return None
	row = rows[0]
	out = {
		"name": row.get("name"),
		"status": row.get("status"),
		"type": row.get("type"),
		"from_number": row.get("from"),
		"to_number": row.get("to"),
		"duration": row.get("duration"),
		"start_time": row.get("start_time"),
		"end_time": row.get("end_time"),
		"reference_doctype": row.get("reference_doctype"),
		"reference_docname": row.get("reference_docname"),
	}
	return out

