from django import template

register = template.Library()

def format_indian_currency(num):
    num = float(num)
    s = f"{num:.2f}"
    integer, decimal = s.split(".")

    if len(integer) > 3:
        last3 = integer[-3:]
        rest = integer[:-3]
        rest = ",".join([rest[max(i-2,0):i] for i in range(len(rest),0,-2)][::-1])
        integer = rest + "," + last3

    return integer + "." + decimal


@register.filter
def money(value):
    try:
        value = value or 0
        return format_indian_currency(value)
    except:
        return "0.00"