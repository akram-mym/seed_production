from django.urls import path,include
from invoice import views
app_name = 'invoice'
urlpatterns = [
    path('dashboard/', views.dashboard, name='dashboard'),
    path('invoices/add/', views.invoice_add, name='invoice_add'),
    # path('invoices/<int:pk>/edit/', views.invoice_update, name='invoice_update'),
    path('invoices/', views.invoice_list, name='invoice_list'),
    path('product-invoice-add/',views.product_invoice_add, name='product_invoice_add')
]


