'''
This file is used for authentication logic for the call.

REF: https://docs.smartflo.tatatelebusiness.com/reference/authentication-using-tokens
'''
import frappe
import requests
from crm.integrations.smartflo.util.urls import generate_token_config


def _generate_token_handler(username, password):
    url = generate_token_config["url"]
    headers = generate_token_config.get("headers", {})

    print(username,password)
    response = requests.post(
        url,
        json={"email": username, "password": password},
        headers=headers
    )
    data = response.json()

    if response.status_code == 200: 
        access_token = data.get("access_token")
        return access_token
    else:
        raise Exception(data.get("message"))

def _generate_and_save_token(username, password, smart_flow_user_id):
    access_token = _generate_token_handler(username, password)
    frappe.db.set_value(dt="SmartFlo Users", dn={
        "name": smart_flow_user_id
    },field="jwttoken", val=access_token)
    return access_token


@frappe.whitelist()
def generate_token() -> str:
    if frappe.request.is_json:
        print("is json")
        request_body = frappe.request.get_json()
    else:
        print("is not json")
        request_body = dict(frappe.request.form) if frappe.request.form else frappe.form_dict
    print(request_body)
    username = request_body.get("username")
    password = request_body.get("password")
    smart_flow_user_id = request_body.get("smartFloUserName")


    return _generate_and_save_token(username, password, smart_flow_user_id)