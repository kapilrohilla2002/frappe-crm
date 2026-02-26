generate_token_config = {
    "url": "https://api-smartflo.tatateleservices.com/v1/auth/login",
    "method": "POST",
    "headers": {
        "content-type": "application/json"
    }
}


pre_start_session_config = {
    "url": "https://api-smartflo.tatateleservices.com/v1/dialer/session/create",
    "method": "POST",
    "headers": {
        "content-type": "application/json"
    }
}

change_session_status_config = {
    "url": "https://api-smartflo.tatateleservices.com/v1/dialer/session_call",
    "method": "POST",
    "headers": {
        "content-type": "application/json",
        "accept": "application/json"
    }
}

disconnect_call_config = {
    "url": "https://api-smartflo.tatateleservices.com/v1/dialer/disconnect_call",
    "method": "POST",
    "headers": {
        "content-type": "application/json",
        "accept": "application/json"
    }
}

# store_disposition_config = {
#     "url": "https://api-smartflo.tatateleservices.com/v1/dialer/store-disposition",
#     "method": "POST",
#     "headers": {
#         "content-type": "application/json",
#         "accept": "application/json"
#     }
# }

store_disposition_config = {
    "url": "https://api-smartflo.tatateleservices.com/v1/dialer/disposition_details_update",
    "method": "POST",
    "headers": {
        "content-type": "application/json",
        "accept": "application/json"
    }
}

start_session_break_config= {
    "url": "https://api-smartflo.tatateleservices.com/v1/dialer/break/start",
    "method": "POST",
    "headers": {
        "content-type": "application/json",
        "accept": "application/json"
    }
}

end_session_break_config = {
    "url": "https://api-smartflo.tatateleservices.com/v1/dialer/break/end",
    "method": "POST",
    "headers": {
        "content-type": "application/json",
        "accept": "application/json"
    }
}
