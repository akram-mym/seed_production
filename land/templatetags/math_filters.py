from django import template

register = template.Library()


@register.filter(name='multiply')
def multiply(value, arg):
    try:
        return value * arg
    except Exception:
        return ''


@register.filter(name='divide')
def divide(value, arg):
    try:
        return value / arg
    except Exception:
        return ''


@register.filter(name='subtract')
def subtract(value, arg):
    try:
        return value - arg
    except Exception:
        return ''


@register.filter(name='add')
def add(value, arg):
    try:
        return value + arg
    except Exception:
        return ''

