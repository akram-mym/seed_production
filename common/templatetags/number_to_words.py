from django import template
from num2words import num2words

register = template.Library()



@register.filter
def in_words(value):
    try:
        value = int(float(value))
        if value == 0:
            return 'Zero'
        return num2words(value, lang='en').title()
    except Exception:
        return ''
