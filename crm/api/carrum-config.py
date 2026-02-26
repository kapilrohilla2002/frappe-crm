import frappe
import requests

carrumBaseUrl = "http://localhost:3000/api/v1/config/key";
## fetch config value by key

tokenKeyInGlobalConfig = "NestBackendToken"

@frappe.whitelist()
def getCarrumConfigByKey(key: str = None) -> str:
    data = frappe.request.get_json() or {}
    key = key or data.get("key") or (data.get("args") or [None])[0]
    if not key:
        frappe.throw("Key is required")

    token = frappe.db.get_value(doctype="Global Config", filters={"key": tokenKeyInGlobalConfig},fieldname="value" )

    print(token)

    headers = {
        "Authorization": token
    }

    url = carrumBaseUrl + "/" + key
    res = requests.get(url, headers=headers)

    value = res.json()
    print(value)

    return value;