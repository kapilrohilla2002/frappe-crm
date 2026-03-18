import frappe


@frappe.whitelist()
def update_lead(phoneNo: str, leadType: str, ticketNo: str, ticketStatus: str):
    lead_name = frappe.db.get_value("CRM Lead", {"mobile_no": phoneNo}, "name")
    if not lead_name:
        frappe.throw(
            frappe._("No CRM Lead found with mobile number {0}").format(phoneNo),
            frappe.DoesNotExistError,
        )

    lead = frappe.get_doc("CRM Lead", lead_name)
    lead.lead_type = leadType
    lead.gate_ticket_no = ticketNo
    lead.gate_ticket_status = ticketStatus
    lead.save()

    return lead
