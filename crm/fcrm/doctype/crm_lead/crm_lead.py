# Copyright (c) 2023, Frappe Technologies Pvt. Ltd. and contributors
# For license information, please see license.txt

import re

import frappe
from frappe import _
from frappe.desk.form.assign_to import add as assign
from frappe.model.document import Document
from frappe.utils import has_gravatar, validate_email_address
from frappe.utils.synchronization import filelock

from crm.fcrm.doctype.crm_service_level_agreement.utils import get_sla
from crm.fcrm.doctype.crm_status_change_log.crm_status_change_log import (
	add_status_change_log,
)


LEAD_ID_PATTERN = re.compile(r"^[A-Z]{4}\d{4}$")

# ID space configuration: AAAA0001–ZZZZ9999
MAX_PER_PREFIX = 9999  # 0001..9999
MAX_PREFIXES = 26**4   # AAAA..ZZZZ
MAX_COUNTER = MAX_PER_PREFIX * MAX_PREFIXES


def increment_letters(s: str) -> str:
	"""Increment a 4-letter uppercase prefix (e.g. AAAA -> AAAB, AAAZ -> AABA)."""
	if not s or len(s) != 4 or not s.isalpha() or not s.isupper():
		raise ValueError("Prefix must be 4 uppercase letters (A–Z)")

	letters = list(s)
	i = len(letters) - 1

	while i >= 0:
		if letters[i] != "Z":
			letters[i] = chr(ord(letters[i]) + 1)
			break
		else:
			letters[i] = "A"
			i -= 1

	return "".join(letters)


def number_to_letters(n: int) -> str:
	"""0-based index -> 4-letter uppercase code (0 => AAAA, 1 => AAAB, ...)."""
	base = 26
	letters = []
	for _ in range(4):
		letters.append(chr(ord("A") + (n % base)))
		n //= base
	return "".join(reversed(letters))


def lead_id_to_counter(lead_id: str) -> int:
	"""Parse a lead ID (e.g. AAAA0001) to its 1-based counter value."""
	if not lead_id or not LEAD_ID_PATTERN.match(lead_id):
		raise ValueError(f"Invalid lead ID format: {lead_id!r}")
	prefix = lead_id[:4]
	num_part = int(lead_id[4:], 10)  # 1..9999
	# prefix -> 0-based letters index
	letters_index = 0
	for c in prefix:
		letters_index = letters_index * 26 + (ord(c) - ord("A"))
	# counter = letters_index * MAX_PER_PREFIX + num_part (1-based)
	return letters_index * MAX_PER_PREFIX + num_part


def _get_latest_lead_id_from_db() -> str | None:
	"""Return the latest CRM Lead name matching AAAA0001–ZZZZ9999, or None if none exist."""
	regex_op = frappe.db.REGEX_CHARACTER
	result = frappe.db.sql(
		f"""
		SELECT name FROM `tabCRM Lead`
		WHERE name {regex_op} %s
		ORDER BY name DESC
		LIMIT 1
		""",
		(r"^[A-Z]{4}[0-9]{4}$",),
	)
	if result:
		return result[0][0]
	return None


def get_next_crm_lead_id() -> str:
	"""
	Return the next CRM Lead ID in the AAAA0001–ZZZZ9999 sequence.
	Uses Redis for an atomic counter. If the Redis key does not exist, initializes
	it from the latest lead ID in the database, then increments and returns the next ID.
	"""
	cache = frappe.cache()
	key = "crm_lead_id_counter"

	# Redis INCR requires a plain string value; get_value/set_value use pickle, so use raw get/set
	# If key doesn't exist, initialize from latest DB entry (with lock to avoid race)
	if cache.get(key) is None:
		with filelock("crm_lead_id_counter_init", timeout=10):
			if cache.get(key) is None:
				latest_name = _get_latest_lead_id_from_db()
				if latest_name:
					try:
						initial = lead_id_to_counter(latest_name)
						cache.set(key, str(initial))
					except ValueError:
						pass

	counter = int(cache.incr(key))

	if counter > MAX_COUNTER:
		frappe.throw(_("Lead ID space exhausted (ZZZZ9999 reached)"))

	idx = counter - 1
	letters_index = idx // MAX_PER_PREFIX
	number = (idx % MAX_PER_PREFIX) + 1
	prefix = number_to_letters(letters_index)
	return f"{prefix}{str(number).zfill(4)}"


class CRMLead(Document):
	# begin: auto-generated types
	# This code is auto-generated. Do not modify anything in this block.

	from typing import TYPE_CHECKING

	if TYPE_CHECKING:
		from crm.fcrm.doctype.crm_products.crm_products import CRMProducts
		from crm.fcrm.doctype.crm_rolling_response_time.crm_rolling_response_time import CRMRollingResponseTime
		from crm.fcrm.doctype.crm_status_change_log.crm_status_change_log import CRMStatusChangeLog
		from frappe.types import DF

		aadhaar_card_back: DF.Attach | None
		aadhaar_card_front: DF.Attach | None
		aadhar_no: DF.Data | None
		address: DF.Data | None
		bank_passbook_pic: DF.Attach | None
		communication_status: DF.Link | None
		converted: DF.Check
		current_address_proof: DF.Attach | None
		document_status: DF.Literal["PENDING", "PARTIAL", "DONE"]
		driver_partner_selfie: DF.AttachImage | None
		driving_license_back: DF.Attach | None
		driving_license_front: DF.Attach | None
		driving_license_number: DF.Data | None
		email: DF.Data | None
		facebook_form_id: DF.Data | None
		facebook_lead_id: DF.Data | None
		first_responded_on: DF.Datetime | None
		first_response_time: DF.Duration | None
		follow_up_date: DF.Date | None
		follow_up_status: DF.Literal["NOT_SET", "PENDING", "DONE"]
		follow_up_time: DF.Time | None
		followup_scheduled_by: DF.Link | None
		gate_ticket_no: DF.Data | None
		gate_ticket_status: DF.Literal["PENDING", "Converted", "Interested- Think & Say", "Interested- Deposit Issue", "Left without any update", "Not Interested", "Rejected- Uber ID Blocked", "Rejected- Document Not Available", "Rejected- Driver has LLR", "Rejected- BGC Failed", "Rejected- Outside Geofence", "Rejected- Negative Area", "Rejected- Test Drive Fail", "Rejected- Bad Bedts", "Rejected- Over Age"]
		gender: DF.Link | None
		hub_id: DF.Data | None
		image: DF.AttachImage | None
		last_call_date: DF.Date | None
		last_responded_on: DF.Datetime | None
		last_response_time: DF.Duration | None
		lead_name: DF.Data | None
		lead_owner: DF.Link | None
		lead_type: DF.Literal["DRIVER", "LEAD"]
		lost_notes: DF.Text | None
		lost_reason: DF.Link | None
		mobile_no: DF.Data
		naming_series: DF.Literal["CRM-LEAD-.YYYY.-"]
		net_total: DF.Currency
		pancard_pic: DF.Attach | None
		phone: DF.Data | None
		preferred_scheme: DF.Data | None
		products: DF.Table[CRMProducts]
		response_by: DF.Datetime | None
		rolling_responses: DF.Table[CRMRollingResponseTime]
		salutation: DF.Link | None
		sla: DF.Link | None
		sla_creation: DF.Datetime | None
		sla_status: DF.Literal["", "First Response Due", "Rolling Response Due", "Failed", "Fulfilled"]
		status: DF.Link
		status_change_log: DF.Table[CRMStatusChangeLog]
		total: DF.Currency
		total_paid_amount: DF.Currency
		uber_id: DF.Data | None
		uber_id_status: DF.Literal["PENDING", "BLOCKED", "DONE"]
		uber_rating: DF.Data | None
		walk_in_date: DF.Date | None
		walk_in_scheduled_by: DF.Link | None
		walk_in_status: DF.Literal["NOT_SCHEDULED", "SCHEDULED", "VISITED"]
		walk_in_time: DF.Time | None
	# end: auto-generated types

	def before_validate(self):
		# Apply custom naming for new CRM Leads
		if self.is_new():
			# Only override when name is empty or not already in our custom format
			if not self.name or not LEAD_ID_PATTERN.match(self.name):
				self.name = get_next_crm_lead_id()

		self.set_sla()

	def validate(self):
		# self.set_full_name()
		# self.set_lead_name()
		self.set_title()
		self.validate_email()
		lead_owner = getattr(self, "lead_owner", None)
		if not self.is_new() and self.has_value_changed("lead_owner") and lead_owner:
			self.share_with_agent(lead_owner)
			self.assign_agent(lead_owner)
		if self.has_value_changed("status"):
			add_status_change_log(self)

	def after_insert(self):
		lead_owner = getattr(self, "lead_owner", None)
		if lead_owner:
			self.assign_agent(lead_owner)

	def before_save(self):
		self.apply_sla()

	def set_title(self):
		value = getattr(self, "organization", None) or getattr(self, "lead_name", None)
		if value and self.meta.get_field("title"):
			self.title = value

	def validate_email(self):
		email = getattr(self, "email", None)
		if not email:
			return
		if not self.flags.ignore_email_validation:
			validate_email_address(email, throw=True)
		if email == getattr(self, "lead_owner", None):
			frappe.throw(_("Lead Owner cannot be same as the Lead Email Address"))
		if self.is_new() or not getattr(self, "image", None):
			if self.meta.get_field("image"):
				self.image = has_gravatar(email)

	def assign_agent(self, agent):
		if not agent:
			return

		assignees = self.get_assigned_users()
		if assignees:
			for assignee in assignees:
				if agent == assignee:
					# the agent is already set as an assignee
					return

		assign({"assign_to": [agent], "doctype": "CRM Lead", "name": self.name})

	def share_with_agent(self, agent):
		if not agent:
			return

		docshares = frappe.get_all(
			"DocShare",
			filters={"share_name": self.name, "share_doctype": self.doctype},
			fields=["name", "user"],
		)

		shared_with = [d.user for d in docshares] + [agent]

		for user in shared_with:
			if user == agent and not frappe.db.exists(
				"DocShare",
				{"user": agent, "share_name": self.name, "share_doctype": self.doctype},
			):
				frappe.share.add_docshare(
					self.doctype,
					self.name,
					agent,
					write=1,
					flags={"ignore_share_permission": True},
				)
			elif user != agent:
				frappe.share.remove(self.doctype, self.name, user)

	def create_contact(self, existing_contact=None, throw=True):
		if not self.name:
			pass;

		existing_contact = existing_contact or self.contact_exists(throw)
		if existing_contact:
			self.update_lead_contact(existing_contact)
			return existing_contact

		contact = frappe.new_doc("Contact")
		contact.update(
			{
				"first_name": getattr(self, "first_name", None) or getattr(self, "lead_name", None) or "Unnamed",
				"last_name": getattr(self, "lead_name", None),
				"salutation": getattr(self, "salutation", None),
				"gender": getattr(self, "gender", None),
				"designation": getattr(self, "job_title", None),
				"company_name": getattr(self, "organization", None),
				"image": getattr(self, "image", None) or "",
			}
		)

		email = getattr(self, "email", None)
		if email:
			contact.append("email_ids", {"email_id": email, "is_primary": 1})

		phone = getattr(self, "phone", None)
		if phone:
			contact.append("phone_nos", {"phone": phone, "is_primary_phone": 1})

		if self.mobile_no:
			contact.append("phone_nos", {"phone": self.mobile_no, "is_primary_mobile_no": 1})

		contact.insert(ignore_permissions=True)
		contact.reload()  # load changes by hooks on contact

		return contact.name

	def create_organization(self, existing_organization=None):
		org_name = getattr(self, "organization", None)
		if not org_name and not existing_organization:
			return

		existing_organization = existing_organization or frappe.db.exists(
			"CRM Organization", {"organization_name": org_name}
		)
		if existing_organization and self.meta.get_field("organization"):
			self.db_set("organization", existing_organization)
			return existing_organization

		organization = frappe.new_doc("CRM Organization")
		organization.update(
			{
				"organization_name": org_name,
				"website": getattr(self, "website", None),
				"territory": getattr(self, "territory", None),
				"industry": getattr(self, "industry", None),
				"annual_revenue": getattr(self, "annual_revenue", None),
			}
		)
		organization.insert(ignore_permissions=True)
		return organization.name

	def update_lead_contact(self, contact):
		contact = frappe.get_cached_doc("Contact", contact)
		updates = {
			"salutation": contact.salutation,
			"first_name": contact.first_name,
			"lead_name": contact.last_name,
			"email": contact.email_id,
			"mobile_no": contact.mobile_no,
		}
		updates = {k: v for k, v in updates.items() if self.meta.get_field(k)}
		if updates:
			frappe.db.set_value("CRM Lead", self.name, updates)

	def contact_exists(self, throw=True):
		email = getattr(self, "email", None)
		phone = getattr(self, "phone", None)
		email_exist = frappe.db.exists("Contact Email", {"email_id": email}) if email else None
		phone_exist = frappe.db.exists("Contact Phone", {"phone": phone}) if phone else None
		mobile_exist = frappe.db.exists("Contact Phone", {"phone": self.mobile_no}) if self.mobile_no else None

		doctype = "Contact Email" if email_exist else "Contact Phone"
		name = email_exist or phone_exist or mobile_exist

		if name:
			text = "Email" if email_exist else "Phone" if phone_exist else "Mobile No"
			data = email if email_exist else phone if phone_exist else self.mobile_no

			value = "{0}: {1}".format(text, data)

			contact = frappe.db.get_value(doctype, name, "parent")

			if throw:
				frappe.throw(
					_("Contact already exists with {0}").format(value),
					title=_("Contact Already Exists"),
				)
			return contact

		return False

	def create_deal(self, contact, organization, deal=None):
		new_deal = frappe.new_doc("CRM Deal")

		lead_deal_map = {
			"lead_owner": "deal_owner",
		}

		restricted_fieldtypes = [
			"Tab Break",
			"Section Break",
			"Column Break",
			"HTML",
			"Button",
			"Attach",
		]
		restricted_map_fields = [
			"name",
			"naming_series",
			"creation",
			"owner",
			"modified",
			"modified_by",
			"idx",
			"docstatus",
			"status",
			"email",
			"mobile_no",
			"phone",
			"sla",
			"sla_status",
			"response_by",
			"first_response_time",
			"first_responded_on",
			"communication_status",
			"sla_creation",
			"status_change_log",
		]

		for field in self.meta.fields:
			if field.fieldtype in restricted_fieldtypes:
				continue
			if field.fieldname in restricted_map_fields:
				continue

			fieldname = field.fieldname
			if field.fieldname in lead_deal_map:
				fieldname = lead_deal_map[field.fieldname]

			if hasattr(new_deal, fieldname):
				if fieldname == "organization":
					new_deal.update({fieldname: organization})
				else:
					new_deal.update({fieldname: self.get(field.fieldname)})

		new_deal.update(
			{
				"lead": self.name,
				"contacts": [{"contact": contact}],
			}
		)

		if self.first_responded_on:
			new_deal.update(
				{
					"sla_creation": self.sla_creation,
					"response_by": self.response_by,
					"sla_status": self.sla_status,
					"communication_status": self.communication_status,
					"first_response_time": self.first_response_time,
					"first_responded_on": self.first_responded_on,
				}
			)

		if deal:
			new_deal.update(deal)

		new_deal.insert(ignore_permissions=True)
		return new_deal.name

	def set_sla(self):
		"""
		Find an SLA to apply to the lead.
		"""
		if self.sla:
			return

		sla = get_sla(self)
		if not sla:
			self.first_responded_on = None
			self.first_response_time = None
			return
		self.sla = sla.name

	def apply_sla(self):
		"""
		Apply SLA if set.
		"""
		if not self.sla:
			return
		sla = frappe.get_last_doc("CRM Service Level Agreement", {"name": self.sla})
		if sla:
			sla.apply(self)

	def convert_to_deal(self, deal=None):
		return convert_to_deal(lead=self.name, doc=self, deal=deal)

	@staticmethod
	def get_non_filterable_fields():
		return ["converted"]

	@staticmethod
	def default_list_data():
		columns = [
			{
				"label": "Lead ID",
				"type": "Data",
				"key": "name",
				"width": "10rem",
			},
			{
				"label": "Status",
				"type": "Select",
				"key": "status",
				"width": "8rem",
			},
			{
				"label": "Last Call Date",
				"type": "Date",
				"key": "last_call_date",
				"width": "8rem",
			},
			{
				"label": "Last Call Time",
				"type": "Time",
				"key": "last_call_time",
				"width": "8rem",
			},
			{
				"label": "Amount Paid",
				"type": "Data",
				"key": "total_paid_amount",
				"width": "8rem",
			},
			{
				"label": "Document Status",
				"type": "Select",
				"key": "document_status",
				"width": "10rem",
			},
			{
				"label": "Uber ID Status",
				"type": "Data",
				"key": "uber_id_status",
				"width": "10rem",
			},
			{
				"label": "TC Name",
				"type": "Link",
				"key": "lead_owner",
				"options": "User",
				"width": "10rem",
			},
		]
		rows = [
			"name",
			"status",
			"last_call_date",
			"last_call_time",
			"total_paid_amount",
			"document_status",
			"uber_id_status",
			"lead_owner",
		]
		return {"columns": columns, "rows": rows}

	@staticmethod
	def default_kanban_settings():
		return {
			"column_field": "status",
			"title_field": "lead_name",
			"kanban_fields": '["organization", "email", "mobile_no", "_assign", "modified"]',
		}


@frappe.whitelist()
def convert_to_deal(
	lead: str,
	doc: Document | None = None,
	deal: str | dict | None = None,
	existing_contact: str | None = None,
	existing_organization: str | None = None,
):
	if not (doc and doc.flags.get("ignore_permissions")) and not frappe.has_permission(
		"CRM Lead", "write", lead
	):
		frappe.throw(_("Not allowed to convert Lead to Deal"), frappe.PermissionError)

	lead = frappe.get_cached_doc("CRM Lead", lead)
	if frappe.db.exists("CRM Lead Status", "Qualified"):
		lead.db_set("status", "Qualified")
	lead.db_set("converted", 1)
	if lead.sla and frappe.db.exists("CRM Communication Status", "Replied"):
		lead.db_set("communication_status", "Replied")
	contact = lead.create_contact(existing_contact, False)
	organization = lead.create_organization(existing_organization)
	_deal = lead.create_deal(contact, organization, deal)
	return _deal
