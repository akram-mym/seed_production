from django.urls import path
from account import views

app_name = 'account'

urlpatterns = [
    # path("gemini/", views.ask_question, name='ask_question'),
    
    path('dashboard/', views.dashboard, name='dashboard'),
    path('manager/', views.manager_home, name='manager_home'),
    #path('sales/', views.sales_home, name='sales_home'),
   
    path('emp-byear-permition/', views.emp_permition_create, name='emp_permition_create'),
    path('categories/', views.category_list, name='category_list'),
    path('categories/create/', views.category_create, name='category_create'),
    path('categories/<int:pk>/', views.category_detail, name='category_detail'),
    path('categories/<int:pk>/edit/', views.category_update, name='category_update'),
    path('categories/<int:pk>/delete/', views.category_delete, name='category_delete'),
    path('categories/bulk-delete/', views.category_bulk_delete, name='category_bulk_delete'),
    path('categories/export/', views.category_export, name='category_export'),
    
    path('register/', views.register, name='register'),
    path('login/', views.user_login, name='user_login'),
    path('dashboard/', views.dashboard, name='dashboard'),
    path('main_dashboard/', views.main_dashboard, name='main_dashboard'),
    # path('common-dashboard/', views.common_dashboard, name='common_dashboard'),
    
    path('dashboard/public/', views.public_dashboard, name='dashboard_public'),
    path('api/dashboard-data/', views.dashboard_data_api, name='dashboard_api'),
    
    path('logout/', views.user_logout, name='user_logout'),

    path('profile/', views.profile_view, name='profile'),
    path('profile/update/', views.profile_update, name='profile_update'),  
    
    path('hvariety/add/', views.add_hvariety, name='add_hvariety'),
    path('hvariety/edit/<str:pk>/', views.edit_hvariety, name='edit_hvariety'),
    path('hvariety/delete/<str:pk>/', views.delete_hvariety, name='delete_hvariety'),
    path('hvariety/', views.hvariety_list, name='hvariety_list'),
    
    path('person/', views.person_list, name='person_list'),
    path('person/edit/<str:LLordID>/', views.person_edit, name='person_edit'),
     
    path('blocks/', views.block_list, name='block_list'),
    path('blocks/add/', views.block_create, name='block_add'),
    path('blocks/<str:pk>/edit/', views.block_edit, name='block_edit'),
    path('blocks/<str:pk>/delete/', views.block_delete, name='block_delete'),
    
    path('current-block/', views.current_block_list, name='current_block_list'),    
    path('current-block/<str:pk>/edit/', views.current_block_edit, name='current_block_edit'),
    path('current-block/<str:pk>/delete/', views.current_block_delete, name='current_block_delete'),
    
    
    path('employees/', views.employee_list, name='employee_list'),
    # urls.py
    path('employees/add/', views.add_employee_form, name='add_employee_form'),
    path('employees/<str:pk>/edit/', views.add_employee_form, name='add_employee_form'),

    path('employees/<str:pk>/delete/', views.employee_delete, name='employee_delete'),
    
    path('profiles/', views.userprofile_list, name='userprofile_list'),
    path('profiles/add/', views.add_user_with_profile, name='add_user_with_profile'),
    path('userprofile/<int:pk>/update/', views.update_user_profile, name='update_user_profile'),
    path('profiles/<int:pk>/delete/', views.userprofile_delete, name='userprofile_delete'),
    
    path('change-password/', views.change_password, name='change_password'),
    path('change-email/', views.change_email, name='change_email'),
    path('privacy-settings/', views.privacy_settings, name='privacy_settings'),
    path('delete-account/', views.delete_account, name='delete_account'),
    
    path('byear/', views.byear_list, name='byear_list'),
    path('byear/add/', views.byear_add, name='byear_add'),
    path('byear/<str:pk>/edit/', views.byear_edit, name='byear_edit'),
    path('byear/<str:byear>/delete/', views.byear_delete, name='byear_delete'),    
    
    path('dangerous-tools/', views.dangerous_tools, name='dangerous_tools'),
    
    path('person/', views.landlord_list, name='landlord_list'),
    path('person/add/', views.add_landlord, name='add_landlord'),
    path('person/edit/<str:pk>/', views.edit_landlord, name='edit_landlord'),
    path('person/<str:id>/', views.landlord_detail, name='landlord_detail'),
    path('person/<str:id>/delete/', views.delete_landlord, name='delete_landlord'),
    
    path('head_create/', views.head_create, name='head_create'),
    path('head_list/', views.head_list, name='head_list'),
    path('heads/edit/<int:pk>/', views.head_update, name='head_update'),
    path('heads/delete/<int:pk>/', views.head_delete, name='head_delete'),
    
    path('subheads/', views.subhead_list, name='subhead_list'),
    path('subheads/add/', views.subhead_add, name='subhead_add'),
    path('subheads/edit/<int:pk>/', views.subhead_edit, name='subhead_edit'),
    path('subheads/delete/<int:pk>/', views.subhead_delete, name='subhead_delete'),
    
    path('Today-Birthday/', views.emp_birthday, name='emp_birthday'),
    
    path('expense-list/', views.common_expense_list, name='common_expense_list'),
    path('common-expense/', views.add_common_expense, name='add_common_expense'),
    path('common-expense/<int:pk>/', views.common_expense_detail, name='common_expense_detail'),
    path('common-expense/<int:pk>/edit/', views.common_expense_update, name='common_expense_update'),
    path('common-expense/<int:pk>/delete/', views.common_expense_delete, name='common_expense_delete'),
    path('ajax/load-subheads/', views.ajax_load_subheads, name='ajax_load_subheads'),
    path('common-expense-head/', views.common_expense_head,name='common_expense_head'),
    
    path('common-expense-page/', views.common_expense_page, name='common_expense_page'),
    path('common-expense-ajax/', views.common_expense_ajax, name='common_expense_ajax'),
    
    
    path('credit-debt/',views.dashboard_info,name='dashboard_info'),
    
    path("com-product-deliveries/", views.com_product_delivery_list, name="com_product_delivery_list"),
    path("com-product-deliveries/add/", views.com_product_delivery_create, name="com_product_delivery_create"),
    path("com-product-deliveries/edit/<int:pk>/", views.com_product_delivery_update, name="com_product_delivery_update"),
    path("com-product-deliveries/delete/<int:pk>/", views.com_product_delivery_delete, name="com_product_delivery_delete"),
    path("com-product-total-bill/", views.com_product_delivery_total_bill, name="com_product_delivery_total_bill"),
    path('delivery/<int:pk>/',views.com_product_delivery_detail,name='com_product_delivery_detail'),
    
    path('basic-expense-list/', views.basic_expense_list, name='basic_expense_list'),
    path('basic-expense/add/', views.basic_expense_office_add, name='basic_expense_office_add'),
    path('basic-expense/edit/<int:pk>/', views.basic_expanse_office_edit, name='basic_expanse_office_edit'),
    path('basic-expense/delete/<int:pk>/', views.basic_expanse_office_delete, name='basic_expanse_office_delete'),
    # path('pump-oil/', views.vehicle_visit_view, name='vehicle_visit_view'),
    # path('vehicle-visit-list/', views.vehicle_visit_list, name='vehicle_visit_list'),
    
    
    path('mrr/add/', views.mrr_create, name='mrr_create'),
    path('mrr/list/', views.mrr_list, name='mrr_list'),
    path('mrr/calc/', views.mrr_calc_ajax, name='mrr_calc_ajax'),
    
    path('immediteDueBll/',views.immediate_duebill_list,name='immediate_duebill_list'),
    path('immediteDueBll/create/',views.immedite_duebill_create,name='immedite_duebill_create'),
    path('immediteDueBll/update/<int:id>/',views.immedite_duebill_update,name='immedite_duebill_update'),
    path('immediteDueBll/delete/<int:id>/',views.immedite_duebill_delete,name='immedite_duebill_delete'),
    path("immediate-duebill-chart/",views.immediate_duebill_report,name="immediate_duebill_report"),
    
    

]

