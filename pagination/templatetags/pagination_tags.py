# from django import template
# from django.core.paginator import Paginator
# from urllib.parse import urlencode

# register = template.Library()


# ROWS_PER_PAGE = [20, 50, 100, 250, 500]
# DEFAULT_PER_PAGE = 20


# @register.simple_tag(takes_context=True)
# def paginate(context, queryset, as_var='page_obj'):

#     request = context['request']

#     # -----------------------------
#     # Rows per page
#     # -----------------------------

#     try:
#         per_page = int(
#             request.GET.get(
#                 'per_page',
#                 DEFAULT_PER_PAGE
#             )
#         )
#     except (TypeError, ValueError):

#         per_page = DEFAULT_PER_PAGE


#     if per_page not in ROWS_PER_PAGE:
#         per_page = DEFAULT_PER_PAGE


#     # -----------------------------
#     # Paginator
#     # -----------------------------

#     paginator = Paginator(
#         queryset,
#         per_page
#     )


#     # -----------------------------
#     # Current page
#     # -----------------------------

#     page_number = request.GET.get(
#         'page',
#         1
#     )


#     page_obj = paginator.get_page(
#         page_number
#     )


#     # -----------------------------
#     # Context
#     # -----------------------------

#     context[as_var] = page_obj
#     context['per_page'] = per_page
#     context['rows_per_page'] = ROWS_PER_PAGE


#     return ''


# @register.simple_tag(takes_context=True)
# def pagination_url(
#     context,
#     page=None,
#     per_page=None
# ):

#     request = context['request']

#     params = request.GET.copy()


#     # Change page

#     if page is not None:
#         params['page'] = page


#     # Change per page

#     if per_page is not None:
#         params['per_page'] = per_page


#     return '?' + params.urlencode()


from django import template
from urllib.parse import urlencode

register = template.Library()


@register.simple_tag(takes_context=True)
def pagination_url(context, page=None, per_page=None):

    request = context['request']

    # Current GET parameters copy
    params = request.GET.copy()

    # Change page number
    if page is not None:
        params['page'] = page

    # Change rows per page
    if per_page is not None:
        params['per_page'] = per_page

        # When changing rows/page,
        # always go to page 1
        params['page'] = 1

    return '?' + params.urlencode()