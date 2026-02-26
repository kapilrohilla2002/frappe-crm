# Copyright (c) 2026, Frappe Technologies Pvt. Ltd. and contributors
# For license information, please see license.txt

# import frappe
from frappe.model.document import Document


class smartflo_session_break_log(Document):
	# begin: auto-generated types
	# This code is auto-generated. Do not modify anything in this block.

	from typing import TYPE_CHECKING

	if TYPE_CHECKING:
		from frappe.types import DF

		break_code: DF.Data | None
		end_time: DF.Datetime | None
		smartflo_session: DF.Link | None
		start_time: DF.Datetime | None
		user: DF.Link | None
	# end: auto-generated types

	pass
