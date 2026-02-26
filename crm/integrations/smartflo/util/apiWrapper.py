import requests
import frappe
from crm.integrations.smartflo.authentication import (
	get_or_generate_token_for_user,
	regenerate_token_for_user,
)


def _raise_smartflo_error(response, context: str = ""):
	"""Raise with Smartflo error message and metadata when response is {ok: False, message: '...'}."""
	try:
		data = response.json()
	except Exception:
		data = None
	if isinstance(data, dict) and data.get("ok") is False and data.get("message"):
		msg = data["message"]
		meta = {k: v for k, v in data.items() if k not in ("ok", "message")}
		if meta:
			msg = f"{msg} | {meta}"
		if context:
			msg = f"{context}: {msg}"
		frappe.throw(msg)
	# Fallback: generic error with status and body
	try:
		detail = response.json() if data is None else data
	except Exception:
		detail = response.text
	err_msg = f"Smartflo API error: {response.status_code} - {detail}"
	if context:
		err_msg = f"{context} {err_msg}"
	frappe.throw(err_msg)


def execute_smartflo_api(url, headers, method, body, user):
	"""
	Execute Smartflo API with token from cache or by generating one.
	Uses url, headers, method, body, user from params.
	On 401, regenerates token and retries once. On other errors, raises.
	Returns the JSON response on success.
	"""
	# Get token from cache or generate and save
	print("-------------url----------------")
	access_token = get_or_generate_token_for_user(user)
	print("-------------access_token----------------")
	print(access_token)
	print("-------------access_token_end----------------")
	if isinstance(access_token, (dict, list)):
		access_token = (access_token.get("access_token") if isinstance(access_token, dict) else None) or ""
	access_token = str(access_token or "").strip()

	request_headers = dict(headers or {})
	request_headers["Authorization"] = f"Bearer {access_token}"

	print("-------------request_headers----------------")
	print(request_headers)
	print("-------------request_headers_end----------------")

	print("-------------body----------------")
	print(body)
	print("-------------body_end----------------")
	response = requests.request(
		method=method.upper(),
		url=url,
		headers=request_headers,
		json=body,
	)
	print("-------------response----------------")
	print(response)
	print("-------------response_end----------------")
	if response.ok:
		try:
			return response.json()
		except ValueError:
			return {}

	if response.status_code == 401:
		# Regenerate token and retry once
		access_token = regenerate_token_for_user(user)
		if isinstance(access_token, (dict, list)):
			access_token = (access_token.get("access_token") if isinstance(access_token, dict) else None) or ""
		access_token = str(access_token or "").strip()
		
		request_headers["Authorization"] = f"Bearer {access_token}"
		response = requests.request(
			method=method.upper(),
			url=url,
			headers=request_headers,
			json=body,
		)
		if response.ok:
			try:
				return response.json()
			except ValueError:
				return {}
		# If still failing, raise with message/metadata or generic detail
		_raise_smartflo_error(response, context="After token refresh")

	# Any other error: raise with message/metadata or generic detail
	_raise_smartflo_error(response)
