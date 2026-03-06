import frappe
from redis.utils import C
import requests

callMaticClick2CallUrl = "https://api.telmatic.dev/v1/calls";
agentAssociatedCampaignId = "efa8ecce-7f91-434d-9222-781aba9f285b"
agentPhoneNumber = "9439867234"

@frappe.whitelist()
def click2Call(phone_number: str):
    # get the associated campaign id against this user 
    # get the associated phone number against this user 
    user = frappe.session.user

    payload = {
        "campaignId": agentAssociatedCampaignId,
        "phoneNumber": agentPhoneNumber,
        "variables": {
            "transferNumber": phone_number,
            "callback": "https://webhook.site/f0221774-cc97-425c-ae89-9143991c1c00",
            "fromNumber": "+918035491373"
        }
    }

    headers = {
        "api-key": "a7f77d15-ac01-4107-9810-947a4252b5bf"
    }
    response = requests.api.post(url=callMaticClick2CallUrl, json=payload,headers=headers)
    data = response.json()
    print(data)
    return "Call initiated"