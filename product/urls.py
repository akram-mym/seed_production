
# create a new file product/urls.py with the following content:

from django.urls import path
from product import views

app_name = 'Product'

urlpatterns = [   
    path('product-company-list/', views.product_company_list, name='product_company_list'),
    path('company/create/', views.product_company_create, name='product_company_create'),
    path('company/search/', views.product_company_search, name='product_company_search'),  # ✅ Add this line
    path('company/<int:pk>/', views.product_company_detail, name='product_company_detail'),
    path('company/<int:pk>/update/', views.product_company_update, name='product_company_update'),
    path('company/<int:pk>/delete/', views.product_company_delete, name='product_company_delete'),
    
    path('product-list/', views.product_list, name='product_list'),
    path('product-create/', views.product_create, name='product_create'),
    path('product-/<int:pk>/update/', views.product_update, name='product_update'),
    path('product-/<int:pk>/delete/', views.product_delete, name='product_delete'),
    
    path('func/invoices/', views.company_received_invoice_list, name='company_received_invoice_list_func'),
    path('func/invoices/create/', views.company_received_invoice_create, name='company_received_invoice_create_func'),
    path('func/invoices/<int:pk>/', views.company_received_invoice_detail, name='company_received_invoice_detail_func'),
    path('func/invoices/<int:pk>/update/', views.company_received_invoice_update, name='company_received_invoice_update_func'),
    path('func/invoices/<int:pk>/delete/', views.company_received_invoice_delete, name='company_received_invoice_delete_func'),
        
    
    # Function-based views URLs
    path('func/receipts/', views.product_received_list, name='product_received_list'),
    path('func/receipts/create/', views.product_received_create, name='product_received_create'),
    path('func/receipts/<int:pk>/', views.product_received_detail, name='product_received_detail'),
    path('func/receipts/<int:pk>/update/', views.product_received_update, name='product_received_update'),
    path('func/receipts/<int:pk>/delete/', views.product_received_delete, name='product_received_delete'),
    
    
    
    # AJAX/API URLs
    path('api/invoices-by-company/', views.ajax_get_invoices_by_company, name='ajax_invoices_by_company'),
    path('api/product-details/', views.ajax_get_product_details, name='ajax_product_details'),
    path('api/check-stock/', views.ajax_check_stock, name='ajax_check_stock'),
    path('api/create-receipt/', views.ajax_create_receipt, name='ajax_create_receipt'),
    
    # Export URLs
    path('export/receipts/csv/', views.export_receipts_csv, name='export_receipts_csv'),
    path('export/receipts/pdf/', views.export_receipts_pdf, name='export_receipts_pdf'),
    
    # Dashboard/Report URLs
    path('dashboard/', views.receipts_dashboard, name='receipts_dashboard'),
    path('stock-report/', views.stock_report, name='stock_report'), 
        
    # AJAX endpoints
    path('api/invoices-by-company/', views.ajax_get_invoices_by_company, name='ajax_invoices_by_company'),
    path('api/product-details/', views.ajax_get_product_details, name='ajax_product_details'),
    path('api/check-stock/', views.ajax_check_stock, name='ajax_check_stock'),
    
    # Company Received Invoice URLs
    path('received-invoice/', views.company_received_invoice_list, name='company_received_invoice_list'),
    path('received-invoice/create/', views.company_received_invoice_create, name='company_received_invoice_create'),
    path('received-invoice/<int:pk>/update/', views.company_received_invoice_update, name='company_received_invoice_update'),
    
    # Company Delivery Invoice URLs
    path('company-delivery-invoice/create/',views.company_delivery_invoice_create, name='company_delivery_invoice_create'),    
    path('company-delivery-invoice/',views.company_delivery_invoice_list,name='company_delivery_invoice_list'),    
    path('company-delivery-invoice/<int:pk>/',views.company_delivery_invoice_detail,name='company_delivery_invoice_detail'),    
    path('company-delivery-invoice/<int:pk>/update/',views.company_delivery_invoice_update,name='company_delivery_invoice_update'),    
    path('company-delivery-invoice/<int:pk>/delete/',views.company_delivery_invoice_delete,name='company_delivery_invoice_delete'),
    
    
    # 🆕  delivery product
    path('delivery/create/', views.product_delivery_create, name='product_delivery_create'),    
    path('delivery/', views.delivery_list, name='delivery_list'),    
    path('delivery/<int:pk>/edit/', views.delivery_edit, name='delivery_edit'),    
    path('delivery/<int:pk>/delete/', views.delivery_delete, name='delivery_delete'),
    
]


