# Copyright (c) 2024, Frappe Technologies Pvt. Ltd. and contributors
# For license information, please see license.txt

import copy
import json

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import random_string


class CRMFieldsLayout(Document):
	# begin: auto-generated types
	# This code is auto-generated. Do not modify anything in this block.

	from typing import TYPE_CHECKING

	if TYPE_CHECKING:
		from frappe.types import DF

		dt: DF.Link | None
		layout: DF.Code | None
		type: DF.Literal["Quick Entry", "Side Panel", "Data Fields", "Grid Row", "Required Fields"]
	# end: auto-generated types

	pass


# Persistent, non-configurable layout for CRM Lead Data tab (code-first)
# Structure: Person details (two columns) + Document uploads (grid section)
LEAD_DATA_FIELDS_LAYOUT = [
	{
		"name": "person_tab",
		"label": "",
		"sections": [
			{
				"label": "Person",
				"name": "person_section",
				"opened": True,
				"columns": [
					{
						"name": "col_left",
						"fields": [
							"salutation",
							"lead_name",
							"uber_id",
							"uber_id_status",
							"mobile_no",
							"document_status"
						],
					},
					{
						"name": "col_right",
						"fields": [
							"address",
							"preferred_scheme",
							"aadhar_no",
							"driving_license_number",
							"uber_rating",
						],
					},
				],
			},
			{
				"label": "Document uploads",
				"name": "documents_section",
				"opened": True,
				"hideBorder": True,
				"columns": [
					{
						"name": "col_documents",
						"fields": [
							"aadhaar_card_front",
							"aadhaar_card_back",
							"driving_license_front",
							"driving_license_back",
							"driver_partner_selfie",
							"pancard_pic",
							"bank_passbook_pic",
							"current_address_proof",
						],
					},
				],
			},
		],
	},
]

# Persistent, non-configurable layout for CRM Lead side panel (code-first)
LEAD_SIDEPANEL_LAYOUT = [
	# {
	# 	"label": "Details",
	# 	"name": "details_section",
	# 	"opened": True,
	# 	"columns": [
	# 		{
	# 			"name": "column_details",
	# 			"fields": [
	# 				"organization",
	# 				"website",
	# 				"territory",
	# 				"industry",
	# 				"job_title",
	# 				"source",
	# 				"lead_owner",
	# 			],
	# 		}
	# 	],
	# },
	{
		"label": "Personal Details",
		"name": "person_section",
		"opened": True,
		"columns": [
			{
				"name": "column_person",
				"fields": [
					"salutation",
					"lead_name",
					"email",
					"mobile_no",
					"uber_id",
					"uber_id_status",
					"address",
					"preferred_scheme",
					"aadhar_no",
					"driving_license_number",
					"uber_rating",
				],
			},
		],
	},
]


def get_lead_data_fields_layout():
	"""Return a deep copy so downstream code does not mutate the constant."""
	return copy.deepcopy(LEAD_DATA_FIELDS_LAYOUT)


def get_lead_sidepanel_layout():
	"""Return a deep copy so downstream code does not mutate the constant."""
	return copy.deepcopy(LEAD_SIDEPANEL_LAYOUT)


@frappe.whitelist()
def get_fields_layout(doctype: str, type: str, parent_doctype: str | None = None):
	tabs = []
	layout = None

	# Code-first: use persistent layout for CRM Lead Data Fields (non-configurable)
	if doctype == "CRM Lead" and type == "Data Fields":
		tabs = get_lead_data_fields_layout()
	else:
		if frappe.db.exists("CRM Fields Layout", {"dt": doctype, "type": type}):
			layout = frappe.get_doc("CRM Fields Layout", {"dt": doctype, "type": type})

		if layout and layout.layout:
			tabs = json.loads(layout.layout)

		if not tabs and type != "Required Fields":
			tabs = get_default_layout(doctype)

	has_tabs = False
	if isinstance(tabs, list) and len(tabs) > 0 and isinstance(tabs[0], dict):
		has_tabs = any("sections" in tab for tab in tabs)

	if not has_tabs:
		tabs = [{"name": "first_tab", "sections": tabs}]

	allowed_fields = []
	for tab in tabs:
		for section in tab.get("sections"):
			if "columns" not in section:
				continue
			for column in section.get("columns"):
				if not column.get("fields"):
					continue
				allowed_fields.extend(column.get("fields"))

	fields = frappe.get_meta(doctype).fields
	fields = [field for field in fields if field.fieldname in allowed_fields]

	required_fields = []

	if type == "Required Fields":
		required_fields = [
			field for field in frappe.get_meta(doctype, False).fields if field.reqd and not field.default
		]

	for tab in tabs:
		for section in tab.get("sections"):
			if section.get("columns"):
				section["columns"] = [column for column in section.get("columns") if column]
			for column in section.get("columns") if section.get("columns") else []:
				column["fields"] = [field for field in column.get("fields") if field]
				for field in column.get("fields") if column.get("fields") else []:
					field = next((f for f in fields if f.fieldname == field), None)
					if field:
						field = field.as_dict()
						handle_perm_level_restrictions(field, doctype, parent_doctype)
						column["fields"][column.get("fields").index(field["fieldname"])] = field

						# remove field from required_fields if it is already present
						if (
							type == "Required Fields"
							and field.reqd
							and any(f.get("fieldname") == field.get("fieldname") for f in required_fields)
						):
							required_fields = [
								f for f in required_fields if f.get("fieldname") != field.get("fieldname")
							]

	if type == "Required Fields" and required_fields and tabs:
		tabs[-1].get("sections").append(
			{
				"label": "Required Fields",
				"name": "required_fields_section_" + str(random_string(4)),
				"opened": True,
				"hideLabel": True,
				"columns": [
					{
						"name": "required_fields_column_" + str(random_string(4)),
						"fields": [field.as_dict() for field in required_fields],
					}
				],
			}
		)

	return tabs or []


@frappe.whitelist()
def get_sidepanel_sections(doctype: str):
	# Code-first: use persistent layout for CRM Lead (non-configurable)
	if doctype == "CRM Lead":
		layout = get_lead_sidepanel_layout()
	else:
		if not frappe.db.exists("CRM Fields Layout", {"dt": doctype, "type": "Side Panel"}):
			return []
		layout = frappe.get_doc("CRM Fields Layout", {"dt": doctype, "type": "Side Panel"}).layout

		if not layout:
			return []

		layout = json.loads(layout)

	not_allowed_fieldtypes = [
		"Tab Break",
		"Section Break",
		"Column Break",
	]

	fields = frappe.get_meta(doctype).fields
	fields = [field for field in fields if field.fieldtype not in not_allowed_fieldtypes]

	add_forecasting_section(layout, doctype)

	for section in layout:
		section["name"] = section.get("name") or section.get("label")
		for column in section.get("columns") if section.get("columns") else []:
			for field in column.get("fields") if column.get("fields") else []:
				field_obj = next((f for f in fields if f.fieldname == field), None)
				if field_obj:
					field_obj = field_obj.as_dict()
					handle_perm_level_restrictions(field_obj, doctype)
					column["fields"][column.get("fields").index(field)] = get_field_obj(field_obj)

	fields_meta = {}
	for field in fields:
		fields_meta[field.fieldname] = field

	return layout


def add_forecasting_section(layout, doctype):
	if (
		doctype == "CRM Deal"
		and frappe.db.get_single_value("FCRM Settings", "enable_forecasting")
		and not any(section.get("name") == "forecasted_sales_section" for section in layout)
	):
		contacts_section_index = next(
			(
				i
				for i, section in enumerate(layout)
				if section.get("name") == "contacts_section" or section.get("label") == "Contacts"
			),
			None,
		)

		if contacts_section_index is not None:
			layout.insert(
				contacts_section_index + 1,
				{
					"name": "forecasted_sales_section",
					"label": "Forecasted Sales",
					"opened": True,
					"columns": [
						{
							"name": "column_" + str(random_string(4)),
							"fields": ["expected_closure_date", "probability", "expected_deal_value"],
						}
					],
				},
			)


def handle_perm_level_restrictions(field, doctype, parent_doctype=None):
	if field.permlevel == 0:
		return
	field_has_write_access = field.permlevel in get_permlevel_access("write", doctype, parent_doctype)
	field_has_read_access = field.permlevel in get_permlevel_access("read", doctype, parent_doctype)

	if not field_has_write_access and field_has_read_access:
		field.read_only = 1
	if not field_has_read_access and not field_has_write_access:
		field.hidden = 1


def get_permlevel_access(permission_type="write", doctype=None, parent_doctype=None):
	allowed_permlevels = []
	roles = frappe.get_roles()

	meta = frappe.get_meta(doctype)

	if meta.istable and parent_doctype:
		meta = frappe.get_meta(parent_doctype)
	elif meta.istable and not parent_doctype:
		return [1, 0]

	for perm in meta.permissions:
		if perm.role in roles and perm.get(permission_type) and perm.permlevel not in allowed_permlevels:
			allowed_permlevels.append(perm.permlevel)

	return allowed_permlevels


def get_field_obj(field):
	field["placeholder"] = field.get("placeholder") or "Add " + field.label + "..."

	if field.fieldtype == "Link":
		field["placeholder"] = field.get("placeholder") or "Select " + field.label + "..."
	elif field.fieldtype == "Select" and field.options:
		field["placeholder"] = field.get("placeholder") or "Select " + field.label + "..."
		field["options"] = [{"label": option, "value": option} for option in field.options.split("\n")]

	if field.read_only:
		field["tooltip"] = "This field is read only and cannot be edited."

	return field


@frappe.whitelist()
def save_fields_layout(doctype: str, type: str, layout: str):
	# Non-configurable: do not save layout for CRM Lead Data Fields or Side Panel
	if doctype == "CRM Lead" and type in ("Data Fields", "Side Panel"):
		existing = frappe.db.get_value(
			"CRM Fields Layout", {"dt": doctype, "type": type}, "layout"
		)
		return existing or "[]"

	if frappe.db.exists("CRM Fields Layout", {"dt": doctype, "type": type}):
		doc = frappe.get_doc("CRM Fields Layout", {"dt": doctype, "type": type})
	else:
		doc = frappe.new_doc("CRM Fields Layout")

	doc.update(
		{
			"dt": doctype,
			"type": type,
			"layout": layout,
		}
	)
	doc.save(ignore_permissions=True)

	return doc.layout


def get_default_layout(doctype: str):
	fields = frappe.get_meta(doctype).fields

	tabs = []

	if fields and fields[0].fieldtype != "Tab Break":
		sections = []
		if fields and fields[0].fieldtype != "Section Break":
			sections.append(
				{
					"name": "section_" + str(random_string(4)),
					"columns": [{"name": "column_" + str(random_string(4)), "fields": []}],
				}
			)
		tabs.append({"name": "tab_" + str(random_string(4)), "sections": sections})

	for field in fields:
		if field.fieldtype == "Tab Break":
			tabs.append(
				{
					"name": "tab_" + str(random_string(4)),
					"sections": [
						{
							"name": "section_" + str(random_string(4)),
							"columns": [{"name": "column_" + str(random_string(4)), "fields": []}],
						}
					],
				}
			)
		elif field.fieldtype == "Section Break":
			tabs[-1]["sections"].append(
				{
					"name": "section_" + str(random_string(4)),
					"columns": [{"name": "column_" + str(random_string(4)), "fields": []}],
				}
			)
		elif field.fieldtype == "Column Break":
			tabs[-1]["sections"][-1]["columns"].append(
				{"name": "column_" + str(random_string(4)), "fields": []}
			)
		else:
			tabs[-1]["sections"][-1]["columns"][-1]["fields"].append(field.fieldname)

	return tabs
