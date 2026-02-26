"""
Authentication for Smartflo API (token get/generate).
REF: https://docs.smartflo.tatatelebusiness.com/reference/authentication-using-tokens
"""
import frappe
import requests
from crm.integrations.smartflo.util.urls import generate_token_config

CACHE_KEY_PREFIX = "smartflo_token"
CACHE_TTL_SECONDS = 3600  # 1 hour
MAPPING_DOCTYPE = "smartflo_agent_user_mapping"


def _get_credentials_for_user(user: str) -> tuple[str, str] | None:
    """Get Smartflo email and password for the given Frappe user from smartflo_agent_user_mapping.
    Returns (email, password) or None if not configured.
    """
    rows = frappe.get_all(
        MAPPING_DOCTYPE,
        filters={"user": user},
        fields=["smartflo_email", "smartflo_password"],
    )
    for row in rows:
        if row.get("smartflo_email") and row.get("smartflo_password"):
            return (row["smartflo_email"], row["smartflo_password"])
    return None


def _generate_token_handler(username: str, password: str) -> str:
    """Call Smartflo auth/login and return access_token."""
    url = generate_token_config["url"]
    headers = generate_token_config.get("headers", {})
    response = requests.post(
        url,
        json={"email": username, "password": password},
        headers=headers,
        timeout=30,
    )
    data = response.json() if response.headers.get("content-type", "").startswith("application/json") else {}
    if response.status_code == 200:
        access_token = data.get("access_token")
        if access_token:
            return access_token
    raise Exception(data.get("message") or f"Smartflo login failed: {response.status_code}")


def get_or_generate_token_for_user(user: str):
    """
    Get Smartflo access token for the given Frappe user.
    Uses cached token if present and not expired; otherwise generates and caches.
    Credentials are read from smartflo_agent_user_mapping (smartflo_email, smartflo_password) for the user.
    """
    cache_key = f"{CACHE_KEY_PREFIX}:{user}"
    token = frappe.cache().get_value(cache_key)
    if token:
        return token
    creds = _get_credentials_for_user(user)
    if not creds:
        frappe.throw(
            frappe._(
                "Smartflo credentials not configured for user {0}. Add a smartflo_agent_user_mapping row for this user with smartflo_email and smartflo_password."
            ).format(user)
        )
    email, password = creds
    token = _generate_token_handler(email, password)
    frappe.cache().set_value(cache_key, token, expires_in_sec=CACHE_TTL_SECONDS)
    return token


def regenerate_token_for_user(user: str):
    """
    Regenerate Smartflo access token for the given user and cache it.
    Use after 401 to refresh token.
    """
    cache_key = f"{CACHE_KEY_PREFIX}:{user}"
    frappe.cache().delete_value(cache_key)
    return get_or_generate_token_for_user(user)


def _generate_and_save_token(username: str, password: str, smart_flow_user_id: str) -> str:
    """Legacy: generate token and save to SmartFlo Users if that doctype exists."""
    access_token = _generate_token_handler(username, password)
    if frappe.db.table_exists("SmartFlo Users"):
        frappe.db.set_value(
            dt="SmartFlo Users",
            dn={"name": smart_flow_user_id},
            field="jwttoken",
            val=access_token,
        )
        frappe.db.commit()
    return access_token


@frappe.whitelist()
def generate_token() -> str:
    """Generate token from request body (username, password, smartFloUserName)."""
    if frappe.request.is_json:
        request_body = frappe.request.get_json()
    else:
        request_body = dict(frappe.request.form) if frappe.request.form else frappe.form_dict or {}
    username = request_body.get("username")
    password = request_body.get("password")
    smart_flow_user_id = request_body.get("smartFloUserName") or ""
    if not username or not password:
        frappe.throw(frappe._("username and password are required"))
    return _generate_and_save_token(username, password, smart_flow_user_id)