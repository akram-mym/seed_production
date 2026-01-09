# urls.py
from django.urls import path
from common import views

app_name = 'common'  # ✅ namespace for reverse()

urlpatterns = [
    # Invoice detail
    path('invoice/<int:pk>/', views.InvoiceDetailView.as_view(), name='invoice_detail'),

    # # Invoice print (same CBV but with autoprint)
    # path('invoice/<int:pk>/print/', views.InvoiceDetailView.as_view(), name='invoice_print'),

    # Optional: separate function-based print view (if needed)
    # path('invoice/print/<int:pk>/', views.invoice_print, name='invoice_print_f'),
]
