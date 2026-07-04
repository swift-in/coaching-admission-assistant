import re

def extract_lead(text):

    phone_pattern = r"\d{10}"
    email_pattern = r"[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}"

    phone = re.search(phone_pattern, text)
    email = re.search(email_pattern, text)

    return {
        "name": None,
        "phone": phone.group() if phone else None,
        "email": email.group() if email else None
    }