# account/urls.py

from django.urls import path
from account import views

app_name = 'account'

urlpatterns = [
    # ============================================================================
    # AUTHENTICATION
    # ============================================================================
    path('', views.dashboard, name='dashboard'),                    # ✅ Root = home
    path('login/', views.user_login, name='user_login'),  # ✅ Login আলাদা
    path('register/', views.register, name='register'),
    path('logout/', views.user_logout, name='user_logout'),

    # ============================================================================
    # Session ping
    # ============================================================================
    path('ping-session/', views.ping_session, name='ping_session'),
    path('employee-permission-status/', views.employee_permission_status, name='employee_permission_status'),


    # ============================================================================
    # DASHBOARD
    # ============================================================================
    path('dashboard/', views.dashboard, name='dashboard'),
    path('main-dashboard/', views.main_dashboard, name='main_dashboard'),
    path('dashboard/public/', views.public_dashboard, name='dashboard_public'),
    path('dashboard/credit-debt/', views.dashboard_info, name='dashboard_info'),
    path('api/dashboard-data/', views.dashboard_data_api, name='dashboard_api'),
    
    # ============================================================================
    # ROLE-BASED HOME
    # ============================================================================
    path('manager/', views.manager_home, name='manager_home'),
    # path('sales/', views.sales_home, name='sales_home'),
    
    # ============================================================================
    # USER PROFILE
    # ============================================================================
    path('profile/', views.profile_view, name='profile'),
    path('profile/update/', views.profile_update, name='profile_update'),
    path('change-password/', views.change_password, name='change_password'),
    path('change-email/', views.change_email, name='change_email'),
    path('privacy-settings/', views.privacy_settings, name='privacy_settings'),
    path('delete-account/', views.delete_account, name='delete_account'),
    
    # ============================================================================
    # USER MANAGEMENT
    # ============================================================================
    path('users/', views.user_list, name='user_list'),
    path('users/add/', views.user_create, name='user_create'),
    path('users/<int:pk>/', views.user_detail, name='user_detail'),
    path('users/<int:pk>/edit/', views.user_update, name='user_update'),
    path('users/<int:pk>/delete/', views.user_delete, name='user_delete'),
    path('users/<int:pk>/change-password/', views.user_change_password, name='user_change_password'),
    
    # ============================================================================
    # USER PROFILE MANAGEMENT
    # ============================================================================
    path('profiles/', views.userprofile_list, name='userprofile_list'),
    path('profiles/add/', views.add_user_with_profile, name='add_user_with_profile'),
    path('profiles/<int:pk>/update/', views.update_user_profile, name='update_user_profile'),
    path('profiles/<int:pk>/delete/', views.userprofile_delete, name='userprofile_delete'),
    
    # ============================================================================
    # EMPLOYEE MANAGEMENT
    # ============================================================================
    path('employees/', views.employee_list, name='employee_list'),
    path('employees/add/', views.add_employee_form, name='add_employee_form'),
    path('employees/<str:pk>/edit/', views.add_employee_form, name='employee_edit'),
    path('employees/<str:pk>/delete/', views.employee_delete, name='employee_delete'),
    path('employees/birthday/', views.emp_birthday, name='emp_birthday'),
    
    # ============================================================================
    # EMPLOYEE PERMISSION
    # ============================================================================
    path('permission/', views.emp_permition_create, name='emp_permition_create'),
    path('permission/update-byear/', views.update_employee_to_current_byear, name='update_employee_to_current_byear'),
    path('permission/status/', views.employee_permission_status, name='employee_permission_status'),
    
    # ============================================================================
    # PERSON / LANDLORD MANAGEMENT
    # ============================================================================
    path('persons/', views.person_list, name='person_list'),
    path('persons/<str:LLordID>/edit/', views.person_edit, name='person_edit'),
    
    path('landlords/', views.landlord_list, name='landlord_list'),
    path('landlords/add/', views.add_landlord, name='add_landlord'),
    path('landlords/<str:pk>/edit/', views.edit_landlord, name='edit_landlord'),
    path('landlords/<str:id>/', views.landlord_detail, name='landlord_detail'),
    path('landlords/<str:id>/delete/', views.delete_landlord, name='delete_landlord'),
    
    # ============================================================================
    # CATEGORY MANAGEMENT
    # ============================================================================
    path('categories/', views.category_list, name='category_list'),
    path('categories/create/', views.category_create, name='category_create'),
    path('categories/<int:pk>/', views.category_detail, name='category_detail'),
    path('categories/<int:pk>/edit/', views.category_update, name='category_update'),
    path('categories/<int:pk>/delete/', views.category_delete, name='category_delete'),
    path('categories/bulk-delete/', views.category_bulk_delete, name='category_bulk_delete'),
    path('categories/export/', views.category_export, name='category_export'),
    
    
    # ============================================================================
    # BLOCK MANAGEMENT
    # ============================================================================
    path('blocks/', views.block_list, name='block_list'),
    path('blocks/add/', views.block_create, name='block_add'),
    path('blocks/<str:pk>/edit/', views.block_edit, name='block_edit'),
    path('blocks/<str:pk>/delete/', views.block_delete, name='block_delete'),
    
    # ============================================================================
    # CURRENT BLOCK (USER PROFILE BLOCK)
    # ============================================================================
    path('current-blocks/', views.current_block_list, name='current_block_list'),
    path('current-blocks/<str:pk>/edit/', views.current_block_edit, name='current_block_edit'),
    path('current-blocks/<str:pk>/delete/', views.current_block_delete, name='current_block_delete'),
    
    # ============================================================================
    # BUSINESS YEAR
    # ============================================================================
    path('byears/', views.byear_list, name='byear_list'),
    path('byears/add/', views.byear_add, name='byear_add'),
    path('byears/<str:pk>/edit/', views.byear_edit, name='byear_edit'),
    path('byears/<str:byear>/delete/', views.byear_delete, name='byear_delete'),
    
    # ============================================================================
    # HEAD & SUBHEAD MANAGEMENT
    # ============================================================================
    path('heads/', views.head_list, name='head_list'),
    path('heads/create/', views.head_create, name='head_create'),
    path('heads/<int:pk>/edit/', views.head_update, name='head_update'),
    path('heads/<int:pk>/delete/', views.head_delete, name='head_delete'),
    
    path('subheads/', views.subhead_list, name='subhead_list'),
    path('subheads/add/', views.subhead_add, name='subhead_add'),
    path('subheads/<int:pk>/edit/', views.subhead_edit, name='subhead_edit'),
    path('subheads/<int:pk>/delete/', views.subhead_delete, name='subhead_delete'),
    
    # ============================================================================
    # EXPENSE MANAGEMENT
    # ============================================================================
    # Common Expense
    path('expenses/common/', views.common_expense_list, name='common_expense_list'),
    path('expenses/common/add/', views.add_common_expense, name='add_common_expense'),
    path('expenses/common/<int:pk>/', views.common_expense_detail, name='common_expense_detail'),
    path('expenses/common/<int:pk>/edit/', views.common_expense_update, name='common_expense_update'),
    path('expenses/common/<int:pk>/delete/', views.common_expense_delete, name='common_expense_delete'),
    path('expenses/common/head/', views.common_expense_head, name='common_expense_head'),
    path('expenses/common/page/', views.common_expense_page, name='common_expense_page'),
    path('expenses/common/ajax/', views.common_expense_ajax, name='common_expense_ajax'),
    path('ajax/load-subheads/', views.ajax_load_subheads, name='ajax_load_subheads'),
    
    # Basic Expense
    path('expenses/basic/', views.basic_expense_list, name='basic_expense_list'),
    path('expenses/basic/add/', views.basic_expense_office_add, name='basic_expense_office_add'),
    path('expenses/basic/<int:pk>/edit/', views.basic_expanse_office_edit, name='basic_expanse_office_edit'),
    path('expenses/basic/<int:pk>/delete/', views.basic_expanse_office_delete, name='basic_expanse_office_delete'),
    
    # Immediate Due Bill
    path('expenses/immediate/', views.immediate_duebill_list, name='immediate_duebill_list'),
    path('expenses/immediate/create/', views.immedite_duebill_create, name='immedite_duebill_create'),
    path('expenses/immediate/<int:id>/update/', views.immedite_duebill_update, name='immedite_duebill_update'),
    path('expenses/immediate/<int:id>/delete/', views.immedite_duebill_delete, name='immedite_duebill_delete'),
    path('expenses/immediate/report/', views.immediate_duebill_report, name='immediate_duebill_report'),
    
    # ============================================================================
    # PRODUCT DELIVERY
    # ============================================================================
    path('deliveries/', views.com_product_delivery_list, name='com_product_delivery_list'),
    path('deliveries/add/', views.com_product_delivery_create, name='com_product_delivery_create'),
    path('deliveries/<int:pk>/edit/', views.com_product_delivery_update, name='com_product_delivery_update'),
    path('deliveries/<int:pk>/delete/', views.com_product_delivery_delete, name='com_product_delivery_delete'),
    path('deliveries/<str:delivery_invoice_no>/',views.com_product_delivery_detail,name='com_product_delivery_detail'),
    # path('deliveries/<str:delivery_invoice_no>/',views.com_product_delivery_list_invoice,name='com_product_delivery_list'),
    path('deliveries/total/', views.com_product_delivery_total_bill, name='com_product_delivery_total_bill'),
    
    # ============================================================================
    # VARIETY MANAGEMENT
    # ============================================================================
    path('varieties/', views.hvariety_list, name='hvariety_list'),
    path('varieties/add/', views.add_hvariety, name='add_hvariety'),
    path('varieties/<str:pk>/edit/', views.edit_hvariety, name='edit_hvariety'),
    path('varieties/<str:pk>/delete/', views.delete_hvariety, name='delete_hvariety'),
    
    # ============================================================================
    # MRR MANAGEMENT
    # ============================================================================
    path('mrr/list/', views.mrr_list, name='mrr_list'),
    path('mrr/add/', views.mrr_create, name='mrr_create'),
    path('mrr/calc/', views.mrr_calc_ajax, name='mrr_calc_ajax'),
    
    # ============================================================================
    # Car Management / Reports
    # ============================================================================

    # Report list
    path('reports-info/', views.report_list_info, name='report_list_info'),
    path('report-list/', views.report_list, name='report_list'),
    path('reports/', views.report_list, name='report_list_alt'),
    path('reports-info/<str:month>/', views.report_list_info_search, name='report_list_info_search'),

    # Report CRUD
    path('reports/create/', views.report_create, name='report_create'),
    path('reports/<int:pk>/', views.report_detail, name='report_detail'),
    path('reports/<int:pk>/update/', views.report_update, name='report_update'),
    path('reports/<int:pk>/delete/', views.report_delete, name='report_delete'),

    # Bulk upload
    path('reports/bulk-upload/', views.report_bulk_upload, name='report_bulk_upload'),

    # Export
    path('reports/export/csv/', views.report_export_csv, name='report_export_csv'),
    path('reports/export/excel/', views.report_export_excel, name='report_export_excel'),

    # Template download
    path(
        'reports/download-template/csv/',
        views.download_template_csv,
        name='download_template_csv'
    ),
    path(
        'reports/download-template/excel/',
        views.download_template_excel,
        name='download_template_excel'
    ),

    # PDF
    path('reports/<int:pk>/pdf/', views.report_pdf, name='report_pdf'),

    # Chart data
    path('reports/chart-data/', views.report_chart_data, name='report_chart_data'),
    

    # ============================================================================
    # TOOLS
    # ============================================================================
    path('dangerous-tools/', views.dangerous_tools, name='dangerous_tools'),
    
    
]