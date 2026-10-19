# bills/urls.py
from django.urls import path
from . import views

app_name = 'bills'

# =============================================
# URL PATTERN CONSTANTS
# =============================================

MONTHLY_PATHS = [
    path('monthly/<int:year>/<int:month>/', views.monthly_detail_view, name='monthly_detail'),
    path('monthly/<int:year>/<int:month>/<str:cc_id>/', views.monthly_detail_view, name='monthly_detail_landlord'),
]

MONTHLY_EXPORT_PATHS = [
    path('monthly/<int:year>/<int:month>/pdf/', views.monthly_detail_pdf, name='monthly_detail_pdf'),
    path('monthly/<int:year>/<int:month>/<str:cc_id>/pdf/', views.monthly_detail_pdf, name='monthly_detail_landlord_pdf'),
    path('monthly/<int:year>/<int:month>/excel/', views.monthly_detail_excel, name='monthly_detail_excel'),
    path('monthly/<int:year>/<int:month>/<str:cc_id>/excel/', views.monthly_detail_excel, name='monthly_detail_landlord_excel'),
]

ANALYSIS_PATHS = [
    path('analysis/<int:year>/<int:month>/', views.monthly_detail_view, name='analysis_detail'),
    path('analysis/<int:year>/<int:month>/<str:cc_id>/', views.monthly_detail_view, name='analysis_detail_landlord'),
]

urlpatterns = [
    # ===== Dashboard =====
    path('', views.dashboard, name='dashboard'),
    path('analysis/', views.dashboard, name='analysis'),
    
    # ===== API =====
    path('api/data/', views.get_api_data, name='api_data'),
    
    # ===== Exports =====
    path('export/excel/', views.export_excel, name='export_excel'),
    path('export/pdf/', views.export_pdf, name='export_pdf'),
    
    # ===== Detail Views =====
    path('landlord/<str:landlord_id>/', views.landlord_detail, name='landlord_detail'),
    path('bill/<str:bill_no>/', views.bill_detail, name='bill_detail'),
    path('monthly/<int:year>/', views.monthly_analysis, name='monthly_analysis'),
    
    # ===== Monthly Views =====
    *MONTHLY_PATHS,
    
    # ===== Analysis Views =====
    *ANALYSIS_PATHS,
    
    # ===== Export Paths =====
    *MONTHLY_EXPORT_PATHS,
    
    # ===== Health Check =====
    path('health/', views.health_check, name='health_check'),

    path("monthly-report/", views.monthly_report, name="monthly_report"),
    path("yearly-report/",  views.yearly_report,  name="yearly_report"), 
    
]


# =============================================
# ERROR HANDLERS
# =============================================

handler500 = views.handler500
handler404 = views.handler404
handler403 = views.handler403