# bills/templatetags/nav.py
from django import template

register = template.Library()


@register.simple_tag(takes_context=True)
def nav_class(context, name, active="btn-primary", inactive="btn-outline-primary"):
    request = context.get("request")
    rm = getattr(request, "resolver_match", None)
    return active if rm and rm.url_name == name else inactive