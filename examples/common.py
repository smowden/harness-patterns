"""Small shared helpers; all example execution uses the standard library."""
import json
import re


def units(text):
    """Count words and punctuation. This is a toy tokenizer, not an LLM tokenizer."""
    return len(re.findall(r"\w+|[^\w\s]", text))


def emit(value):
    print(json.dumps(value, indent=2, sort_keys=True))


def positive_cents(value):
    if type(value) is not int or value <= 0:
        raise ValueError("amount_cents must be a positive integer")
    return value
