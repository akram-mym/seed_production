# templatetags/print_tags.py
from django import template
from django.template.loader import get_template

register = template.Library()

@register.simple_tag(takes_context=True)
def print_document(context, **kwargs):
    """
    Creates a print-ready document context
    Usage: {% print_document title="My Title" subtitle="Report" %}
    """
    context.update({
        'print_date': kwargs.get('print_date', ''),
        'document_title': kwargs.get('title', 'Document'),
        'document_subtitle': kwargs.get('subtitle', ''),
        'logo_url': kwargs.get('logo_url', 'logo.png'),
        'watermark': kwargs.get('watermark', ''),
        'barcode_data': kwargs.get('barcode_data', ''),
        'prepared_by': kwargs.get('prepared_by', context.get('user', '').get_full_name()),
        'authorized_by': kwargs.get('authorized_by', ''),
    })
    return context