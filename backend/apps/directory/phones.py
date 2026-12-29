import re

import phonenumbers


def parse_phone(value):
    """
    First valid number in `value`, or None. Data sources often hold several
    numbers in one field ("01-4412345 / 9841234567").
    """
    for part in re.split(r'[;,/|]|\bor\b', str(value or '')):
        try:
            number = phonenumbers.parse(part.strip(), 'NP')
        except phonenumbers.NumberParseException:
            continue
        if phonenumbers.is_valid_number(number):
            return number
    return None


def to_e164(value):
    number = parse_phone(value)
    return phonenumbers.format_number(number, phonenumbers.PhoneNumberFormat.E164) if number else ''


def split_phones(value):
    """Every distinct valid number in `value`, as E.164."""
    found = []
    for part in re.split(r'[;,/|]|\bor\b', str(value or '')):
        number = to_e164(part)
        if number and number not in found:
            found.append(number)
    return found
