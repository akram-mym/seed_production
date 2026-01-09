from django.urls import path
from account import views

app_name = 'account'

urlpatterns = [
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
    path('dashboard/public/', views.public_dashboard, name='dashboard_public'),
    path('api/dashboard-data/', views.dashboard_data_api, name='dashboard_api'),
    
    path('logout/', views.user_logout, name='user_logout'),

    path('profile/', views.profile_view, name='profile'),
    path('profile/update/', views.profile_update, name='profile_update'),    
    
    path('person/', views.person_list, name='person_list'),
     
    path('blocks/', views.block_list, name='block_list'),
    path('blocks/add/', views.block_create, name='block_add'),
    path('blocks/<str:pk>/edit/', views.block_edit, name='block_edit'),
    path('blocks/<str:pk>/delete/', views.block_delete, name='block_delete'),
    
    path('current-block/', views.current_block_list, name='current_block_list'),
    path('current-block/add/', views.current_block_add, name='current_block_add'),
    path('current-block/<str:pk>/edit/', views.current_block_edit, name='current_block_edit'),
    path('current-block/<str:pk>/delete/', views.current_block_delete, name='current_block_delete'),
    
    
    path('employees/', views.employee_list, name='employee_list'),
    # urls.py
    path('employees/add/', views.employee_form, name='employee_add'),
    path('employees/<str:pk>/edit/', views.employee_form, name='employee_edit'),

    path('employees/<str:pk>/delete/', views.employee_delete, name='employee_delete'),
    
    path('profiles/', views.userprofile_list, name='userprofile_list'),
    path('profiles/add/', views.userprofile_add, name='userprofile_add'),
    path('profiles/<int:pk>/edit/', views.userprofile_edit, name='userprofile_edit'),
    path('profiles/<int:pk>/delete/', views.userprofile_delete, name='userprofile_delete'),
    
    path('change-password/', views.change_password, name='change_password'),
    path('change-email/', views.change_email, name='change_email'),
    path('privacy-settings/', views.privacy_settings, name='privacy_settings'),
    path('delete-account/', views.delete_account, name='delete_account'),
    
    path('byear/', views.byear_list, name='byear_list'),
    path('byear/add/', views.byear_add, name='byear_add'),
    path('byear/<str:pk>/edit/', views.byear_edit, name='byear_edit'),
    path('byear/<str:pk>/delete/', views.byear_delete, name='byear_delete'),    
    
    path('dangerous-tools/', views.dangerous_tools, name='dangerous_tools'),
    
    path('landlord/', views.landlord_list, name='landlord_list'),
    path('landlord/add/', views.add_landlord, name='add_landlord'),
    path('landlord/edit/<str:pk>/', views.edit_landlord, name='edit_landlord'),
    path('landlord/<str:id>/', views.landlord_detail, name='landlord_detail'),
    path('landlord/<str:id>/delete/', views.delete_landlord, name='delete_landlord'),
    
    path('head_create/', views.head_create, name='head_create'),
    path('head_list/', views.head_list, name='head_list'),
    path('heads/edit/<int:pk>/', views.head_update, name='head_update'),
    path('heads/delete/<int:pk>/', views.head_delete, name='head_delete'),
    
    path('subheads/', views.subhead_list, name='subhead_list'),
    path('subheads/add/', views.subhead_add, name='subhead_add'),
    path('subheads/edit/<int:pk>/', views.subhead_edit, name='subhead_edit'),
    path('subheads/delete/<int:pk>/', views.subhead_delete, name='subhead_delete'),
    
    path('Today-Birthday/', views.emp_birthday, name='emp_birthday')

]

