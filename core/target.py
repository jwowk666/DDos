"""تحقق من صيغ الأهداف"""
import re

class TargetError(ValueError):
    pass

def validate_phone(number):
    if not re.fullmatch(r"\+[1-9][0-9]{6,14}", number or ""):
        raise TargetError(f"رقم غير صالح بصيغة E.164: {number}")
    return number
