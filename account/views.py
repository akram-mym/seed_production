# account/views.py


# from curses import A_RIGHT
from django.db.models.fields import DecimalField
from reportlab.lib.enums import TA_RIGHT
import logging
import os
from datetime import date, datetime, timedelta
from decimal import Decimal

from django.apps import apps
from django.contrib import messages
from django.contrib.admin.views.decorators import staff_member_required
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import PasswordChangeForm
from django.contrib.auth.hashers import check_password, make_password
from django.contrib.auth.models import User
from django.contrib.auth import update_session_auth_hash
from django.core import serializers
from django.core.cache import cache
from django.core.paginator import Paginator, EmptyPage, PageNotAnInteger
from django.db import connection, transaction
from django.db.models import Q, ExpressionWrapper, Sum, Avg, Max, Count, F, FloatField, Value, OuterRef, Subquery, Case, When
from django.db.models.functions import Coalesce, Cast, Round, Substr
from django.http import HttpResponse, HttpResponseForbidden, JsonResponse
from django.shortcuts import render, redirect, get_object_or_404
from django.template.loader import render_to_string
from django.utils import timezone
from django.views.decorators.cache import cache_page
from django.views.decorators.http import require_GET

import num2words
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer

from common.utils import birth_day

from investment.models import Expense
from product.models import ProductBill
from seed_growers.models import CgBill, SeedProductionInfo
from seedbuyer.models import SBCBill
from shareholder.models import BussinessShareInvest

from .forms import (
    CustomRegisterForm, HeadForm, UserProfileForm, CategoryForm,
    BlockNameForm, ByearForm, EmployeeInfoForm, LandlordForm,
    BasicExpanseOfficeForm, UserForm, UserProfileForm as UserProfileForm2,
    UserUpdateForm, UserProfileUpdateForm, ComProductDeliveryForm,
    CommonExpenseForm, SubHeadForm, HVarietyForm, MRRForm,
    ImediateDueBillForm, ImediateDueBillFormUpdate, UserCreateForm,
    UserUpdateForm1
)
from .models import (
    Category, BlockName, Byear, Employee_Info, Head, UserProfile,
    Landlord, MRR, BasicExpanseOffice, ComProductDelivery, CommonExpense,
    HVariety, Knowledge, PrivacySettings, EmpPermition, ImediateDueBill,
    SubHead,Company,
)
from permissions.models import RoleGroup, URLPermission
from decimal import Decimal
from django.db import transaction
from django.shortcuts import get_object_or_404, redirect, render
from django.contrib import messages
from decimal import Decimal

from django.db.models import Sum, Avg, Count
from django.shortcuts import render

# ============================================================================
# CONSTANTS
# ============================================================================

ROWS_PER_PAGE_OPTIONS = [10, 20, 50, 100, 250, 500]
DEFAULT_PER_PAGE = 20


# ============================================================================
# HELPER FUNCTIONS
# ============================================================================

def get_user_profile(request):
    """Get user profile."""
    return get_object_or_404(UserProfile, user=request.user)


def get_company_context(request):
    """Get company context from user profile."""
    profile = get_user_profile(request)
    return {
        'profile': profile,
        'com_id': profile.com_id,
        'byear': profile.byear,
        'login_emp': profile.login_emp,
    }


def get_paginated_queryset(queryset, request, per_page=DEFAULT_PER_PAGE):
    """Get paginated queryset."""
    try:
        per_page = int(request.GET.get('per_page', per_page))
    except (TypeError, ValueError):
        per_page = per_page
    
    if per_page not in ROWS_PER_PAGE_OPTIONS:
        per_page = DEFAULT_PER_PAGE
    
    paginator = Paginator(queryset, per_page)
    page_number = request.GET.get('page', 1)
    
    try:
        page_obj = paginator.page(page_number)
    except PageNotAnInteger:
        page_obj = paginator.page(1)
    except EmptyPage:
        page_obj = paginator.page(paginator.num_pages)
    
    return page_obj


def reset_auto_increment(table_name, model):
    """Reset auto-increment for a table."""
    vendor = connection.vendor
    
    with connection.cursor() as cursor:
        if vendor == 'mysql':
            cursor.execute(f"ALTER TABLE `{table_name}` AUTO_INCREMENT = 1;")
        elif vendor == 'sqlite':
            cursor.execute(f"DELETE FROM sqlite_sequence WHERE name='{table_name}';")
        elif vendor == 'postgresql':
            pk_field = model._meta.pk.name
            seq_name = f"{table_name}_{pk_field}_seq"
            cursor.execute(f"ALTER SEQUENCE {seq_name} RESTART WITH 1;")


def backup_table(model):
    """Backup table data to JSON."""
    table_name = model._meta.db_table
    backup_dir = os.path.join(settings.BASE_DIR, 'backups')
    os.makedirs(backup_dir, exist_ok=True)
    
    backup_file = os.path.join(backup_dir, f"{table_name}.json")
    data = serializers.serialize("json", model.objects.all())
    
    with open(backup_file, "w", encoding="utf-8") as f:
        f.write(data)
    
    return backup_file


# ============================================================================
# DASHBOARD VIEWS
# ============================================================================

def main_dashboard(request):
    """Main dashboard view."""
    total_seedbuyerbill = SBCBill.objects.aggregate(
        total_debt=Sum('debt_bill'),
        total_credit=Sum('credit_bill')
    )
    
    total_common_expense = CommonExpense.objects.aggregate(
        total_amount=Sum('amount')
    )
    
    total_growerbill = CgBill.objects.aggregate(
        total_debt=Sum('debt_bill'),
        total_credit=Sum('credit_bill')
    )
    
    total_ProductBill = ProductBill.objects.aggregate(
        total_debt=Sum('debt_bill'),
        total_credit=Sum('credit_bill')
    )
    
    total_sbb_credit = total_seedbuyerbill['total_credit'] or Decimal('0.00')
    total_sbb_debt = total_seedbuyerbill['total_debt'] or Decimal('0.00')
    total_expense = total_common_expense['total_amount'] or Decimal('0.00')
    total_cgb_credit = total_growerbill['total_credit'] or Decimal('0.00')
    total_cgb_debt = total_growerbill['total_debt'] or Decimal('0.00')
    total_product_debt = total_ProductBill['total_debt'] or Decimal('0.00')
    total_product_credit = total_ProductBill['total_credit'] or Decimal('0.00')
    
    total_income = total_cgb_credit + total_sbb_credit + total_product_credit
    total_expenses = total_expense + total_sbb_debt + total_cgb_debt + total_product_debt
    
    context = {
        'title': 'Main Dashboard',
        'total_seedbuyerbill_credit': total_sbb_credit,
        'total_seedbuyerbill_debt': total_sbb_debt,
        'total_seedbuyerbill_due': total_sbb_debt - total_sbb_credit,
        'total_common_expense': total_expense,
        'total_growerbill_credit': total_cgb_credit,
        'total_growerbill_debt': total_cgb_debt,
        'total_growerbill_due': total_cgb_debt - total_cgb_credit,
        'total_product_debt': total_product_debt,
        'total_product_credit': total_product_credit,
        'total_product_due': total_product_credit - total_product_debt,
        'total_income': total_income,
        'total_expenses': total_expenses,
        'total_dues': total_income - total_expenses,
        'net_profit': Decimal('0.00'),
    }
    
    return render(request, 'account/dashboard/main_dashboard.html', context)




@login_required
def dashboard(request):
    """Main dashboard view showing overview statistics and charts."""
    user_profile = get_user_profile(request)
    
    # CG Bill Totals
    cg_agg = CgBill.objects.aggregate(
        total_debt=Sum('debt_bill'),
        total_credit=Sum('credit_bill')
    )
    total_CG_bill_debt = cg_agg['total_debt'] or Decimal('0.00')
    total_CG_bill_credit = cg_agg['total_credit'] or Decimal('0.00')
    total_CG_bill_credit_percent = (0 if total_CG_bill_debt == 0
                                    else (total_CG_bill_credit / total_CG_bill_debt) * 100)
    total_CG_bill_due = total_CG_bill_debt - total_CG_bill_credit
    
    # SBC Bill Totals
    sbc_agg = SBCBill.objects.aggregate(
        total_debt=Sum('debt_bill'),
        total_credit=Sum('credit_bill')
    )
    total_SBC_bill_debt = sbc_agg['total_debt'] or Decimal('0.00')
    total_SBC_bill_credit = sbc_agg['total_credit'] or Decimal('0.00')
    total_SBC_bill_credit_percent = (0 if total_SBC_bill_debt == 0
                                     else (total_SBC_bill_credit / total_SBC_bill_debt) * 100)
    total_SBC_bill_due = total_SBC_bill_debt - total_SBC_bill_credit
    total_rest_amount = total_SBC_bill_debt - total_CG_bill_debt
    
    # Stats
    total_company = Company.objects.count()
    total_employee = Employee_Info.objects.count()
    
    context = {
        'user_profile': user_profile,
        'total_company': total_company,
        'total_employee': total_employee,
        'total_CG_bill_debt': total_CG_bill_debt,
        'total_CG_bill_credit': total_CG_bill_credit,
        'total_CG_bill_credit_percent': total_CG_bill_credit_percent,
        'total_CG_bill_due': total_CG_bill_due,
        'total_SBC_bill_debt': total_SBC_bill_debt,
        'total_SBC_bill_credit': total_SBC_bill_credit,
        'total_SBC_bill_credit_percent': total_SBC_bill_credit_percent,
        'total_SBC_bill_due': total_SBC_bill_due,
        'total_rest_amount': total_rest_amount,
        'monthly_data': get_monthly_summary(),
        'recent_companies': Company.objects.order_by('-cname')[:5],
        'recent_employees': Employee_Info.objects.order_by('-em_Name')[:5],
        'page_title': 'Dashboard',
        'dashboard_active': True,
    }
    
    return render(request, 'account/dashboard/dashboard.html', context)


def get_monthly_summary():
    """Temporary chart data."""
    return {
        'labels': ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul'],
        'companies_data': [12, 19, 15, 25, 22, 30, 40],
        'employees_data': [10, 15, 13, 20, 18, 25, 35],
    }


@cache_page(300)
def public_dashboard(request):
    """Public dashboard (no login required)."""
    visitor_count = cache.get('visitor_count', 0) + 1
    cache.set('visitor_count', visitor_count, 60 * 60 * 24)
    
    context = {
        'total_company': Company.objects.filter(is_public=True).count(),
        'total_employee': Employee_Info.objects.filter(company__is_public=True).count(),
        'visitor_count': visitor_count,
        'current_year': datetime.now().year,
        'is_public': True,
        'page_title': 'Public Dashboard',
    }
    
    return render(request, 'account/dashboard/dashboard_public.html', context)


@require_GET
def dashboard_data_api(request):
    """API endpoint for AJAX dashboard data updates."""
    try:
        data = {
            'total_company': Company.objects.count(),
            'total_employee': Employee_Info.objects.count(),
            'monthly_summary': get_monthly_summary(),
            'status': 'success'
        }
        return JsonResponse(data)
    except Exception as e:
        return JsonResponse({'status': 'error', 'message': str(e)}, status=500)


def dashboard_info(request):
    """Dashboard info view."""
    ctx = get_company_context(request)
    
    SBCDebtBill = SBCBill.objects.filter(com_id=ctx['com_id'], byear=ctx['byear'])
    total_sbc_debt_bill = SBCDebtBill.aggregate(total=Sum('debt_bill'))['total'] or 0
    
    CgDebtBill = CgBill.objects.filter(com_id=ctx['com_id'], byear=ctx['byear'])
    total_cg_debt_bill = CgDebtBill.aggregate(total=Sum('debt_bill'))['total'] or 0
    
    common_expense = CommonExpense.objects.filter(com_id=ctx['com_id'], byear=ctx['byear'])
    total_common_expense = common_expense.aggregate(total=Sum('amount'))['total'] or 0
    
    deff = total_sbc_debt_bill - (total_cg_debt_bill + total_common_expense)
    deff_percent = round((deff / total_sbc_debt_bill) * 100 if total_sbc_debt_bill > 0 else 0, 2)
    
    if deff > 0:
        title = 'Profit'
        color_class = 'text-success'
    elif deff < 0:
        title = 'Loss'
        color_class = 'text-danger'
    else:
        title = 'No Profit No Loss'
        color_class = 'text-secondary'
    
    context = {
        'total_sbc_debt_bill': total_sbc_debt_bill,
        'total_cg_debt_bill': total_cg_debt_bill,
        'total_common_expense': total_common_expense,
        'deff': deff,
        'deff_percent': deff_percent,
        'title': title,
        'color_class': color_class,
    }
    
    return render(request, 'account/dashboard/dashboard_info.html', context)


# ============================================================================
# EMPLOYEE BIRTHDAY
# ============================================================================

def emp_birthday(request):
    """Employee birthday list."""
    birthdays = birth_day()
    return render(request, 'account/person/today_emp_birthday.html', {
        'birthdays': birthdays
    })


# ============================================================================
# DANGEROUS TOOLS
# ============================================================================

@staff_member_required
def dangerous_tools(request):
    """Dangerous tools for deleting table data."""
    app_models = apps.get_app_config('seed_growers').get_models()
    model_names = [model.__name__ for model in app_models]
    
    if request.method == 'POST':
        input_pin = request.POST.get("pin")
        model_name = request.POST.get("model_name")
        
        if input_pin != str(settings.DANGEROUS_TOOLS_PIN):
            messages.error(request, "❌ Wrong PIN! Action blocked.")
            return redirect('account:dangerous_tools')
        
        Model = apps.get_model('seed_growers', model_name)
        backup_file = backup_table(Model)
        deleted_count, _ = Model.objects.all().delete()
        reset_auto_increment(Model._meta.db_table, Model)
        
        messages.warning(
            request,
            f"⚠️ Deleted {deleted_count} rows from {model_name}. Backup saved at: {backup_file}"
        )
        return redirect('account:dangerous_tools')
    
    return render(request, 'account/dangerous_tools.html', {
        'model_list': model_names
    })


# ============================================================================
# AUTHENTICATION VIEWS
# ============================================================================

def register(request):
    """User registration view."""
    if request.method == 'POST':
        form = CustomRegisterForm(request.POST, request.FILES)
        if form.is_valid():
            user = form.save()
            UserProfile.objects.get(user=user).save()
            messages.success(request, "Account created successfully! Please login.")
            return redirect('account:user_login')
    else:
        form = CustomRegisterForm()
    return render(request, 'account/register.html', {'form': form})

# account/views.py

from django.utils import timezone
from django.contrib.auth import authenticate, login
from django.contrib import messages
from django.shortcuts import render, redirect
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.conf import settings


def user_login(request):
    """
    User login view with session initialization.
    """
    
    # ✅ If user already logged in, redirect to dashboard
    if request.user.is_authenticated:
        messages.info(request, "You are already logged in.")
        return redirect('account:dashboard')
    
    if request.method == 'POST':
        username = request.POST.get('username')
        password = request.POST.get('password')
        
        user = authenticate(request, username=username, password=password)
        
        if user:
            login(request, user)
            
            # ✅ Session initialization
            request.session['last_activity'] = timezone.now().isoformat()
            request.session.set_expiry(settings.SESSION_COOKIE_AGE)
            request.session['user_id'] = user.id
            request.session['username'] = user.username
            request.session['user_email'] = user.email
            
            if hasattr(user, 'profile'):
                request.session['profile_id'] = user.profile.id
                request.session['company_id'] = user.profile.com_id_id if user.profile.com_id else None
            
            request.session['login_time'] = timezone.now().isoformat()
            request.session['login_count'] = request.session.get('login_count', 0) + 1
            
            messages.success(request, f"Welcome {user.username}!")
            
            # ✅ Redirect to next parameter if exists
            next_url = request.GET.get('next')
            if next_url:
                # ✅ Ensure next URL is safe
                from django.urls import resolve
                try:
                    resolve(next_url)  # Check if URL exists
                    return redirect(next_url)
                except:
                    return redirect('account:dashboard')
            
            return redirect('account:dashboard')
        else:
            messages.error(request, "Invalid username or password")
    
    return render(request, 'account/login.html')


# def user_login(request):
#     """User login view."""
#     if request.method == 'POST':
#         username = request.POST.get('username')
#         password = request.POST.get('password')
#         user = authenticate(request, username=username, password=password)
        
#         if user:
#             login(request, user)
#             messages.success(request, f"Welcome {user.username}!")
#             return redirect('account:dashboard')
#         else:
#             messages.error(request, "Invalid username or password")
    
#     return render(request, 'account/login.html')

# account/views.py

from django.http import JsonResponse
from django.utils import timezone
from django.contrib.auth.decorators import login_required

@login_required
def ping_session(request):
    """
    AJAX endpoint to keep session alive.
    This prevents auto-logout while user is active.
    """
    if request.method == 'GET':
        # Update last activity time
        request.session['last_activity'] = timezone.now().isoformat()
        
        # Extend session expiry
        request.session.set_expiry(600)  # 10 minutes
        
        return JsonResponse({
            'status': 'success',
            'message': 'Session extended',
            'expiry': request.session.get_expiry_age(),
        })
    
    return JsonResponse({
        'status': 'error',
        'message': 'Invalid request method'
    }, status=400)


@login_required
def employee_permission_status(request):
    """
    Get employee permission status.
    """
    try:
        from .models import UserProfile, EmpPermition, Byear
        
        profile = UserProfile.objects.select_related('login_emp', 'byear', 'com_id').get(user=request.user)
        permission = EmpPermition.objects.select_related('byear', 'employee_id__login_emp').filter(employee_id=profile).first()
        
        if not permission:
            return JsonResponse({
                'active': False,
                'message': 'No permission found'
            })
        
        now = timezone.now()
        
        if permission.end_time <= now:
            return JsonResponse({
                'active': False,
                'expired': True,
                'message': 'Permission expired'
            })
        
        if permission.start_time > now:
            return JsonResponse({
                'active': False,
                'upcoming': True,
                'start_time': permission.start_time.isoformat(),
                'message': 'Permission not started yet'
            })
        
        employee_name = str(profile.login_emp) if profile.login_emp else (request.user.get_full_name() or request.user.username)
        current_byear = permission.byear.byear if permission.byear else '-'
        
        active_byear = Byear.objects.filter(com_id=profile.com_id, current_status='ON').order_by('byear').first()
        next_byear = active_byear.byear if active_byear else '-'
        
        return JsonResponse({
            'active': True,
            'employee_id': permission.employee_id.pk,
            'employee_name': employee_name,
            'current_byear': current_byear,
            'next_byear': next_byear,
            'end_time': permission.end_time.isoformat(),
            'time_remaining': (permission.end_time - now).total_seconds(),
        })
        
    except Exception as e:
        return JsonResponse({
            'active': False,
            'error': str(e)
        }, status=500)


@login_required
def user_logout(request):
    """User logout view."""
    logout(request)
    messages.success(request, "Logged out successfully!")
    return redirect('account:user_login')


@login_required
def change_password(request):
    """Change user password."""
    if request.method == 'POST':
        form = PasswordChangeForm(request.user, request.POST)
        if form.is_valid():
            user = form.save()
            update_session_auth_hash(request, user)
            messages.success(request, 'Password successfully changed!')
            return redirect('account:userprofile_list')
    else:
        form = PasswordChangeForm(request.user)
    
    return render(request, 'account/change_password.html', {'form': form})


@login_required
def change_email(request):
    """Change user email."""
    if request.method == 'POST':
        new_email = request.POST.get('email')
        if not new_email:
            messages.error(request, 'Email is required.')
            return redirect('account:change_email')
        
        if User.objects.filter(email=new_email).exclude(id=request.user.id).exists():
            messages.error(request, 'This email is already in use.')
            return redirect('account:change_email')
        
        request.user.email = new_email
        request.user.save()
        messages.success(request, 'Email successfully updated!')
        return redirect('account:change_email')
    
    return render(request, 'account/change_email.html')


@login_required
def privacy_settings(request):
    """Privacy settings view."""
    privacy, created = PrivacySettings.objects.get_or_create(user=request.user)
    
    if request.method == 'POST':
        privacy.show_email = 'show_email' in request.POST
        privacy.show_mobile = 'show_mobile' in request.POST
        privacy.show_profile = 'show_profile' in request.POST
        privacy.save()
        messages.success(request, 'Privacy settings updated successfully!')
        return redirect('account:privacy_settings')
    
    return render(request, 'account/privacy_settings.html', {'privacy': privacy})


@login_required
def delete_account(request):
    """Delete user account."""
    if request.method == 'POST':
        password = request.POST.get('password')
        if not check_password(password, request.user.password):
            messages.error(request, 'Incorrect password.')
            return redirect('account:delete_account')
        
        user = request.user
        logout(request)
        user.delete()
        messages.success(request, 'Your account has been deleted.')
        return redirect('user_login')
    
    return render(request, 'account/delete_account.html')


# ============================================================================
# ROLE-BASED HOME VIEWS
# ============================================================================

@login_required
def manager_home(request):
    """Manager home page."""
    profile = getattr(request.user, 'profile', None)
    if not profile or profile.app_page != 'manager_home':
        return HttpResponseForbidden("Access Denied, update app-page.")
    return render(request, 'account/manager_home.html', {'profile': profile})


@login_required
def sales_home(request):
    """Sales home page."""
    profile = getattr(request.user, 'profile', None)
    if not profile or profile.app_page != 'sales_home':
        return HttpResponseForbidden("Access Denied, update app-page.")
    return render(request, 'account/sales_home.html', {'profile': profile})


# ============================================================================
# USER PROFILE VIEWS
# ============================================================================

@login_required
def profile_view(request):
    """User profile view."""
    profile = get_user_profile(request)
    return render(request, 'account/profile.html', {'profile': profile})


@login_required
def profile_update(request):
    """Update user profile."""
    profile = get_user_profile(request)
    
    if request.method == 'POST':
        user_form = UserUpdateForm(request.POST, instance=request.user)
        profile_form = UserProfileForm2(request.POST, instance=profile)
        
        if user_form.is_valid() and profile_form.is_valid():
            user_form.save()
            profile_form.save()
            messages.success(request, 'Profile updated successfully!')
            return redirect('account:profile_update')
    else:
        user_form = UserUpdateForm(instance=request.user)
        profile_form = UserProfileForm2(instance=profile)
    
    return render(request, 'account/profile_update.html', {
        'user_form': user_form,
        'profile_form': profile_form
    })


# ============================================================================
# USER MANAGEMENT VIEWS
# ============================================================================

@login_required
def user_list(request):
    """List all users."""
    search_query = request.GET.get('search', '')
    users = User.objects.all().order_by('-date_joined')
    
    if search_query:
        users = users.filter(
            Q(username__icontains=search_query) |
            Q(email__icontains=search_query) |
            Q(first_name__icontains=search_query) |
            Q(last_name__icontains=search_query)
        )
    
    page_obj = get_paginated_queryset(users, request)
    
    return render(request, 'account/user/user_list.html', {
        'page_obj': page_obj,
        'search_query': search_query,
        'total_users': users.count(),
    })


@login_required
def user_create(request):
    """Create new user."""
    if request.method == 'POST':
        form = UserCreateForm(request.POST)
        if form.is_valid():
            user = form.save(commit=False)
            user.password = make_password(form.cleaned_data['password'])
            user.save()
            messages.success(request, f'User "{user.username}" created successfully!')
            return redirect('account:user_list')
        else:
            messages.error(request, 'Please correct the errors below.')
    else:
        form = UserCreateForm()
    
    return render(request, 'account/user/user_form.html', {
        'form': form,
        'title': 'Create User',
        'is_edit': False
    })


@login_required
def user_detail(request, pk):
    """User detail view."""
    user = get_object_or_404(User, pk=pk)
    return render(request, 'account/user/user_detail.html', {'user': user})


@login_required
def user_update(request, pk):
    """Update user."""
    user = get_object_or_404(User, pk=pk)
    
    if request.user != user and not request.user.is_superuser:
        messages.error(request, 'You can only update your own profile!')
        return redirect('account:user_list')
    
    if request.method == 'POST':
        form = UserUpdateForm1(request.POST, instance=user)
        if form.is_valid():
            user = form.save(commit=False)
            if 'password' in form.cleaned_data and form.cleaned_data['password']:
                user.password = make_password(form.cleaned_data['password'])
            user.save()
            messages.success(request, f'User "{user.username}" updated successfully!')
            return redirect('account:user_detail', pk=user.pk)
        else:
            messages.error(request, 'Please correct the errors below.')
    else:
        form = UserUpdateForm1(instance=user)
    
    return render(request, 'account/user/user_form.html', {
        'form': form,
        'user': user,
        'title': 'Update User',
        'is_edit': True
    })


@login_required
def user_delete(request, pk):
    """Delete user."""
    user = get_object_or_404(User, pk=pk)
    
    if request.user == user:
        messages.error(request, 'You cannot delete your own account!')
        return redirect('account:user_list')
    
    if not request.user.is_superuser:
        messages.error(request, 'Only super users can delete accounts!')
        return redirect('account:user_list')
    
    if request.method == 'POST':
        username = user.username
        user.delete()
        messages.success(request, f'User "{username}" deleted successfully!')
        return redirect('account:user_list')
    
    return render(request, 'account/user/user_confirm_delete.html', {'user': user})


@login_required
def user_change_password(request, pk):
    """Change user password."""
    user = get_object_or_404(User, pk=pk)
    
    if request.user != user and not request.user.is_superuser:
        messages.error(request, 'You can only change your own password!')
        return redirect('account:user_list')
    
    if request.method == 'POST':
        password = request.POST.get('password')
        confirm_password = request.POST.get('confirm_password')
        
        if password != confirm_password:
            messages.error(request, 'Passwords do not match!')
        elif len(password) < 8:
            messages.error(request, 'Password must be at least 8 characters long!')
        else:
            user.password = make_password(password)
            user.save()
            messages.success(request, 'Password changed successfully!')
            return redirect('account:user_detail', pk=user.pk)
    
    return render(request, 'account/user/user_change_password.html', {'user': user})


# ============================================================================
# USER PROFILE MANAGEMENT
# ============================================================================

@login_required
def userprofile_list(request):
    """List all user profiles."""
    ctx = get_company_context(request)
    profiles = UserProfile.objects.filter(com_id=ctx['com_id']).order_by('-created_at')
    return render(request, 'account/block/userprofile_list.html', {'profiles': profiles})


@login_required
def add_user_with_profile(request):
    """Add user with profile."""
    profile = get_user_profile(request)
    
    if request.method == 'POST':
        user_form = UserForm(request.POST)
        profile_form = UserProfileForm(request.POST)
        
        if user_form.is_valid() and profile_form.is_valid():
            try:
                user = user_form.save()
                role_groups = profile_form.cleaned_data.get('role_groups', [])
                
                profile_obj = profile_form.save(commit=False)
                profile_obj.user = user
                profile_obj.com_id = profile.com_id
                profile_obj.save()
                
                if role_groups and role_groups.exists():
                    profile_obj.role_groups.set(role_groups)
                else:
                    profile_obj.role_groups.clear()
                
                messages.success(request, "User and profile created successfully!")
                return redirect('account:userprofile_list')
            except Exception as e:
                messages.error(request, f"Error: {str(e)}")
        else:
            messages.error(request, "Please correct the errors below")
    else:
        user_form = UserForm()
        profile_form = UserProfileForm()
    
    return render(request, 'account/block/add_user_profile.html', {
        'user_form': user_form,
        'profile_form': profile_form
    })


@login_required
def update_user_profile(request, pk):
    """Update user profile."""
    profile = get_object_or_404(UserProfile, pk=pk)
    
    if request.method == 'POST':
        user_form = UserUpdateForm(request.POST, instance=profile.user)
        profile_form = UserProfileUpdateForm(request.POST, instance=profile)
        
        if user_form.is_valid() and profile_form.is_valid():
            user_form.save()
            profile_form.save()
            messages.success(request, "User profile updated successfully!")
            return redirect('account:userprofile_list')
        else:
            messages.error(request, "Please correct the errors below")
    else:
        user_form = UserUpdateForm(instance=profile.user)
        profile_form = UserProfileUpdateForm(instance=profile)
    
    return render(request, 'account/block/update_user_profile.html', {
        'user_form': user_form,
        'profile_form': profile_form,
        'profile': profile,
        'title': 'Edit UserProfile'
    })


@login_required
def userprofile_delete(request, pk):
    """Delete user profile."""
    user = get_object_or_404(User, pk=pk)
    if request.method == 'POST':
        user.delete()
        messages.success(request, "User profile deleted successfully!")
        return redirect('account:userprofile_list')
    return render(request, 'account/block/userprofile_confirm_delete.html', {'profile': user})


# ============================================================================
# PERSON/LANDLORD VIEWS
# ============================================================================

@login_required
def person_list(request):
    """List all persons/landlords."""
    ctx = get_company_context(request)
    
    landlords = Landlord.objects.filter(com_id=ctx['com_id']).select_related('b_id', 'catagory')
    
    # Search
    search = request.GET.get('search', '').strip()
    if search:
        landlords = landlords.filter(
            Q(LLordID__icontains=search) |
            Q(FName__icontains=search) |
            Q(LName__icontains=search) |
            Q(LMobile__icontains=search) |
            Q(Address__icontains=search)
        )
    
    # Block filter
    block_id = request.GET.get('block', '').strip()
    if block_id:
        landlords = landlords.filter(b_id_id=block_id)
    
    # Category filter
    category_id = request.GET.get('category', '').strip()
    if category_id:
        landlords = landlords.filter(catagory_id=category_id)
    
    # Status filter
    status = request.GET.get('status', '').strip()
    if status in ['ON', 'OFF']:
        landlords = landlords.filter(status=status)
    
    # Sorting
    sort = request.GET.get('sort', 'LLordID')
    allowed_sort = ['LLordID', '-LLordID', 'FName', '-FName', 'LName', '-LName', 'LMobile', '-LMobile', 'status', '-status']
    if sort in allowed_sort:
        landlords = landlords.order_by(sort)
    else:
        landlords = landlords.order_by('LLordID')
    
    # Pagination
    page_obj = get_paginated_queryset(landlords, request)
    
    context = {
        'landlords': landlords,
        'page_obj': page_obj,
        'blocks': BlockName.objects.all(),
        'categories': Category.objects.all(),
        'per_page': page_obj.paginator.per_page,
        'rows_per_page': ROWS_PER_PAGE_OPTIONS,
    }
    
    return render(request, 'account/landlord/person_list.html', context)


def generate_LLordID(com_id, b_id, catagory_id):
    """Generate landlord ID."""
    prefix = f"{com_id}{b_id}{catagory_id}"
    count = Landlord.objects.filter(LLordID__startswith=prefix).count()
    serial = str(count + 1).zfill(4)
    return f"{prefix}{serial}"


@login_required
def add_landlord(request):
    """Add new landlord."""
    ctx = get_company_context(request)
    
    if not ctx['profile'].blockid:
        return render(request, 'account/landlord/error.html', {'message': 'Block ID not set for your profile.'})
    
    if request.method == 'POST':
        form = LandlordForm(request.POST, request.FILES, user=request.user)
        if form.is_valid():
            landlord = form.save(commit=False)
            catagory_obj = form.cleaned_data.get('catagory')
            cat_id = catagory_obj.catagory_id if catagory_obj else '00'
            
            landlord.LLordID = generate_LLordID(ctx['com_id'], ctx['profile'].blockid, cat_id)
            landlord.com_id = ctx['com_id']
            landlord.b_id = ctx['profile'].blockid
            landlord.save()
            return redirect('account:landlord_list')
    else:
        form = LandlordForm(user=request.user)
    
    return render(request, 'account/landlord/add_edit_landlord.html', {
        'form': form,
        'title': 'Add Person'
    })


@login_required
def edit_landlord(request, pk):
    """Edit landlord."""
    landlord = get_object_or_404(Landlord, LLordID=pk)
    ctx = get_company_context(request)

    if request.method == 'POST':
        form = LandlordForm(
            request.POST, request.FILES,
            instance=landlord,
            user=request.user,
        )
        if form.is_valid():
            updated_landlord = form.save(commit=False)
            updated_landlord.com_id = ctx['com_id']   # ensure this is a Company instance
            # photo already applied by form.save(commit=False) — do NOT reassign
            updated_landlord.save()
            return redirect('account:person_list')
    else:
        form = LandlordForm(instance=landlord, user=request.user)

    return render(request, 'account/landlord/add_edit_landlord.html', {
        'form': form,
        'title': 'Edit Person',
    })

@login_required
def person_edit(request, LLordID):
    """Edit person."""
    ctx = get_company_context(request)
    landlord = get_object_or_404(Landlord, LLordID=LLordID, com_id=ctx['com_id'])
    
    if request.method == 'POST':
        form = LandlordForm(request.POST, request.FILES, instance=landlord, user=request.user)
        if form.is_valid():
            instance = form.save(commit=False)
            instance.com_id = ctx['com_id']
            instance.save()
            messages.success(request, 'Landlord updated successfully!')
            return redirect('account:person_list')
        else:
            messages.error(request, 'Please correct the errors below.')
    else:
        form = LandlordForm(instance=landlord, user=request.user)
    
    return render(request, 'account/landlord/person_edit.html', {
        'form': form,
        'landlord': landlord,
    })


@login_required
def landlord_list(request):
    """List landlords."""
    ctx = get_company_context(request)
    landlords = Landlord.objects.filter(com_id=ctx['com_id']).order_by('LLordID')
    return render(request, 'account/landlord/landlord_list.html', {'landlords': landlords})


@login_required
def landlord_detail(request, id):
    """Landlord detail view."""
    landlord = get_object_or_404(Landlord, LLordID=id)
    return render(request, 'account/landlord/landlord_detail.html', {'landlord': landlord})


@login_required
def delete_landlord(request, id):
    """Delete landlord."""
    ctx = get_company_context(request)
    landlord = get_object_or_404(Landlord, LLordID=id, com_id=ctx['com_id'])
    landlord.delete()
    return redirect('account:landlord_list')


# ============================================================================
# CATEGORY VIEWS
# ============================================================================

@login_required
def category_list(request):
    """List all categories."""
    ctx = get_company_context(request)
    categories = Category.objects.filter(com_id=ctx['com_id']).order_by('id')
    
    context = {
        'categories': categories,
        'total_categories': categories.count(),
        'company_name': getattr(ctx['com_id'], 'cname', 'Your Company')
    }
    return render(request, 'account/person/category_list.html', context)


@login_required
def category_create(request):
    """Create new category."""
    ctx = get_company_context(request)
    
    if request.method == 'POST':
        form = CategoryForm(request.POST, user=request.user)
        if form.is_valid():
            try:
                category = form.save(commit=False)
                category.com_id = ctx['com_id']
                
                if not category.catagory_id and category.catagory:
                    import re
                    cleaned_name = re.sub(r'[^\w\s]', '', category.catagory)
                    words = cleaned_name.split()
                    initials = ''.join(word[0].upper() for word in words if word)
                    if len(initials) < 2:
                        initials = cleaned_name[:3].upper()
                    category.catagory_id = f"{ctx['com_id']}_{initials}"
                
                if Category.objects.filter(catagory=category.catagory, com_id=category.com_id).exists():
                    messages.error(request, f'A category with name "{category.catagory}" already exists.')
                    return render(request, 'account/person/category_form.html', {'form': form})
                
                category.save()
                messages.success(request, f'Category "{category.catagory}" created successfully!')
                
                if 'save_and_add_another' in request.POST:
                    form = CategoryForm(user=request.user)
                    messages.info(request, 'Previous category created. Add another one.')
                else:
                    return redirect('account:category_list')
            except Exception as e:
                messages.error(request, f'Error creating category: {str(e)}')
    else:
        form = CategoryForm(user=request.user)
    
    return render(request, 'account/person/category_form.html', {
        'form': form,
        'action': 'Create'
    })


@login_required
def category_update(request, pk):
    """Update category."""
    category = get_object_or_404(Category, pk=pk)
    ctx = get_company_context(request)
    
    if category.com_id != ctx['com_id']:
        messages.error(request, 'You do not have permission to edit this category.')
        return redirect('account:category_list')
    
    if request.method == 'POST':
        form = CategoryForm(request.POST, instance=category, user=request.user)
        if form.is_valid():
            try:
                updated_category = form.save(commit=False)
                updated_category.com_id = ctx['com_id']
                updated_category.save()
                messages.success(request, f'Category "{updated_category.catagory}" updated successfully!')
                
                if 'save_and_continue' in request.POST:
                    form = CategoryForm(instance=updated_category, user=request.user)
                    return render(request, 'account/person/category_form.html', {
                        'form': form,
                        'action': 'Edit',
                        'category': updated_category,
                    })
                return redirect('account:category_list')
            except Exception as e:
                messages.error(request, f'Error updating category: {str(e)}')
    else:
        form = CategoryForm(instance=category, user=request.user)
    
    return render(request, 'account/person/category_form.html', {
        'form': form,
        'action': 'Edit',
        'category': category
    })


@login_required
def category_delete(request, pk):
    """Delete category."""
    category = get_object_or_404(Category, pk=pk)
    ctx = get_company_context(request)
    
    if category.com_id != ctx['com_id']:
        messages.error(request, 'You do not have permission to delete this category.')
        return redirect('account:category_list')
    
    if request.method == "POST":
        category_name = category.catagory
        category.delete()
        messages.success(request, f'Category "{category_name}" deleted successfully!')
        return redirect('account:category_list')
    
    return render(request, 'account/person/category_confirm_delete.html', {'category': category})


@login_required
def category_detail(request, pk):
    """Category detail view."""
    category = get_object_or_404(Category, pk=pk)
    ctx = get_company_context(request)
    
    if category.com_id != ctx['com_id']:
        messages.error(request, 'You do not have permission to view this category.')
        return redirect('account:category_list')
    
    return render(request, 'account/person/category_detail.html', {'category': category})


@login_required
def category_bulk_delete(request):
    """Bulk delete categories."""
    if request.method == 'POST':
        category_ids = request.POST.getlist('category_ids[]')
        if not category_ids:
            messages.warning(request, 'No categories selected for deletion.')
            return redirect('account:category_list')
        
        ctx = get_company_context(request)
        categories_to_delete = Category.objects.filter(pk__in=category_ids, com_id=ctx['com_id'])
        deleted_count = categories_to_delete.count()
        
        if deleted_count > 0:
            categories_to_delete.delete()
            messages.success(request, f'{deleted_count} categories deleted successfully.')
        else:
            messages.warning(request, 'No valid categories found for deletion.')
    
    return redirect('account:category_list')


@login_required
def category_export(request):
    """Category মডেলের সব ডেটা CSV ফাইলে export করে।"""
    
    response = HttpResponse(content_type='text/csv')
    response['Content-Disposition'] = 'attachment; filename="categories.csv"'
    
    writer = csv.writer(response)
    
    # Header row
    writer.writerow(['Category ID', 'Category Name'])
    
    # Data rows
    categories = Category.objects.all()
    for category in categories:
        writer.writerow([
            category.catagory_id or '',
            category.catagory,
        ])
    
    return response  


# ============================================================================
# BLOCK VIEWS
# ============================================================================

@login_required
def block_list(request):
    """List all blocks."""
    ctx = get_company_context(request)
    blocks = BlockName.objects.filter(com_id=ctx['com_id'])
    return render(request, 'account/person/block_list.html', {'blocks': blocks})


@login_required
def block_create(request):
    """Create new block."""
    ctx = get_company_context(request)
    
    if request.method == 'POST':
        form = BlockNameForm(request.POST, user=request.user)
        if form.is_valid():
            block = form.save(commit=False)
            last_block = BlockName.objects.filter(com_id=ctx['com_id']).order_by('-b_id').first()
            new_num = int(last_block.b_id[1:]) + 1 if last_block and last_block.b_id.startswith('B') else 1
            block.b_id = f"B{new_num:04d}"
            block.save()
            messages.success(request, f"Block added successfully with ID {block.b_id}.")
            return redirect('account:block_list')
    else:
        form = BlockNameForm(user=request.user)
    
    return render(request, 'account/person/block_form.html', {'form': form, 'title': 'Add Block'})


@login_required
def block_edit(request, pk):
    """Edit block."""
    block = get_object_or_404(BlockName, b_id=pk)
    
    if request.method == 'POST':
        form = BlockNameForm(request.POST, instance=block, user=request.user)
        if form.is_valid():
            form.save()
            messages.success(request, "Block updated successfully.")
            return redirect('account:block_list')
    else:
        form = BlockNameForm(instance=block, user=request.user)
    
    return render(request, 'account/person/block_form.html', {'form': form, 'title': 'Edit Block'})


@login_required
def block_delete(request, pk):
    """Delete block."""
    block = get_object_or_404(BlockName, pk=pk)
    if request.method == 'POST':
        block.delete()
        messages.success(request, "Block deleted successfully!")
        return redirect('account:block_list')
    return render(request, 'account/person/block_confirm_delete.html', {'block': block})


# ============================================================================
# BYEAR VIEWS
# ============================================================================

@login_required
def byear_list(request):
    """List all business years."""
    ctx = get_company_context(request)
    years = Byear.objects.filter(com_id=ctx['com_id']).order_by('byear')
    return render(request, 'account/block/byear_list.html', {'years': years})


@login_required
def byear_add(request):
    """Add new business year."""
    ctx = get_company_context(request)
    
    if request.method == 'POST':
        form = ByearForm(request.POST, user=request.user)
        if form.is_valid():
            byear = form.save(commit=False)
            byear.com_id = ctx['com_id']
            byear.save()
            messages.success(request, "Year created successfully.")
            return redirect('account:byear_list')
    else:
        form = ByearForm(user=request.user)
    
    return render(request, 'account/block/byear_form.html', {'form': form})


@login_required
def byear_edit(request, pk):
    """Edit business year."""
    ctx = get_company_context(request)
    byear_obj = get_object_or_404(Byear, byear__iexact=pk, com_id=ctx['com_id'])
    
    if request.method == "POST":
        form = ByearForm(request.POST, instance=byear_obj, user=request.user)
        if form.is_valid():
            updated_byear = form.save(commit=False)
            updated_byear.com_id = ctx['com_id']
            updated_byear.save()
            UserProfile.objects.filter(com_id=ctx['com_id']).update(byear=updated_byear)
            messages.success(request, f"Financial year updated and all users switched to {updated_byear.byear}.")
            return redirect('account:byear_list')
    else:
        form = ByearForm(instance=byear_obj, user=request.user)
    
    return render(request, 'account/block/byear_form.html', {'form': form, 'object': byear_obj})


@login_required
def byear_delete(request, byear):
    """Delete business year."""
    obj = get_object_or_404(Byear, byear=byear)
    if request.method == 'POST':
        obj.delete()
        messages.success(request, "Year deleted.")
        return redirect('account:byear_list')
    return render(request, 'account/block/byear_confirm_delete.html', {'item': obj})


# ============================================================================
# EMPLOYEE VIEWS
# ============================================================================

@login_required
def employee_list(request):
    """List all employees."""
    ctx = get_company_context(request)
    employees = Employee_Info.objects.filter(com_id=ctx['com_id']).order_by('em_Name')
    return render(request, 'account/employee/employee_list.html', {'employees': employees})


@login_required
def add_employee_form(request, pk=None):
    """Add or edit employee."""
    is_edit = pk is not None
    employee = None
    
    if is_edit:
        employee = get_object_or_404(Employee_Info, pk=pk)
        if employee.com_id != request.user.profile.com_id:
            messages.error(request, "You don't have permission to edit this employee.")
            return redirect('account:employee_list')
    
    if request.method == 'POST':
        form = EmployeeInfoForm(request.POST, request.FILES, instance=employee, user=request.user)
        if form.is_valid():
            emp = form.save(commit=False)
            emp.com_id = request.user.profile.com_id
            
            if not is_edit:
                last_emp = Employee_Info.objects.filter(com_id=request.user.profile.com_id).aggregate(
                    max_id=Max('em_Id')
                )['max_id']
                new_number = int(last_emp[1:]) + 1 if last_emp else 1
                emp.em_Id = f"E{new_number:04d}"
            
            emp.save()
            messages.success(request, f"Employee {'updated' if is_edit else 'added'} successfully!")
            return redirect('account:employee_list')
    else:
        form = EmployeeInfoForm(instance=employee, user=request.user)
    
    return render(request, 'account/employee/employee_form.html', {
        'form': form,
        'is_edit': is_edit,
        'employee': employee,
    })


@login_required
def employee_edit(request, pk):
    """Edit employee (legacy)."""
    return add_employee_form(request, pk)


@login_required
def employee_delete(request, pk):
    """Delete employee."""
    employee = get_object_or_404(Employee_Info, pk=pk)
    
    if employee.com_id != request.user.profile.com_id:
        messages.error(request, "You don't have permission to delete this employee.")
        return redirect('account:employee_list')
    
    if request.method == 'POST':
        employee_name = employee.em_Name
        employee.delete()
        messages.success(request, f"Employee '{employee_name}' deleted successfully.")
        return redirect('account:employee_list')
    
    return render(request, 'account/employee/employee_confirm_delete.html', {'employee': employee})


# ============================================================================
# HEAD VIEWS
# ============================================================================

@login_required
def head_list(request):
    """List all heads."""
    ctx = get_company_context(request)
    heads = Head.objects.filter(com_id=ctx['com_id']).order_by('h_code')
    return render(request, 'account/head/head_list.html', {'heads': heads})


@login_required
def head_create(request):
    """Create new head."""
    ctx = get_company_context(request)
    
    if request.method == 'POST':
        form = HeadForm(request.POST)
        if form.is_valid():
            head = form.save(commit=False)
            head.com_id = ctx['com_id']
            
            last_head = Head.objects.filter(com_id=ctx['com_id']).order_by('-h_code').first()
            if last_head and last_head.h_code.isdigit():
                head.h_code = str(int(last_head.h_code) + 1).zfill(3)
            else:
                head.h_code = '101'
            
            head.save()
            return redirect('account:head_list')
    else:
        form = HeadForm()
    
    return render(request, 'account/head/head_form.html', {'form': form})


@login_required
def head_update(request, pk):
    """Update head."""
    head = get_object_or_404(Head, pk=pk)
    ctx = get_company_context(request)
    
    if head.com_id != ctx['com_id']:
        messages.error(request, "You are not allowed to edit this head.")
        return redirect('account:head_list')
    
    if request.method == 'POST':
        form = HeadForm(request.POST, instance=head, user=request.user)
        if form.is_valid():
            updated_head = form.save(commit=False)
            updated_head.com_id = head.com_id
            updated_head.save()
            messages.success(request, f"Head '{updated_head.h_name}' updated successfully.")
            return redirect('account:head_list')
    else:
        form = HeadForm(instance=head, user=request.user)
    
    return render(request, 'account/head/head_form.html', {'form': form, 'head': head})


@login_required
def head_delete(request, pk):
    """Delete head."""
    head = get_object_or_404(Head, pk=pk)
    ctx = get_company_context(request)
    
    if head.com_id != ctx['com_id']:
        messages.error(request, "You are not allowed to delete this head.")
        return redirect('account:head_list')
    
    if request.method == 'POST':
        head_name = head.h_name
        head.delete()
        messages.success(request, f"Head '{head_name}' deleted successfully.")
        return redirect('account:head_list')
    
    return render(request, 'account/head/head_confirm_delete.html', {'head': head})


# ============================================================================
# SUBHEAD VIEWS
# ============================================================================

def subhead_list(request):
    """List all subheads."""
    ctx = get_company_context(request)
    subhead_list = SubHead.objects.filter(com_id=ctx['com_id']).select_related('head_code').order_by('id')
    page_obj = get_paginated_queryset(subhead_list, request)
    return render(request, 'account/head/subhead_list.html', {'subheads': page_obj})


def subhead_add(request):
    """Add new subhead."""
    ctx = get_company_context(request)
    
    if request.method == 'POST':
        form = SubHeadForm(request.POST, com_id=ctx['com_id'])
        if form.is_valid():
            subhead = form.save(commit=False)
            subhead.com_id = ctx['com_id']
            
            head = subhead.head_code
            head_code = head.h_code
            
            last_subhead = SubHead.objects.filter(com_id=ctx['com_id'], head_code=head).order_by('-sub_code').first()
            if last_subhead:
                last_serial = int(last_subhead.sub_code[-2:])
                new_serial = last_serial + 1
            else:
                new_serial = 1
            
            subhead.sub_code = f"{head_code}{str(new_serial).zfill(2)}"
            subhead.save()
            return redirect('account:subhead_list')
    else:
        form = SubHeadForm(com_id=ctx['com_id'])
    
    return render(request, 'account/head/subhead_form.html', {'form': form, 'action': 'Add'})


def subhead_edit(request, pk):
    """Edit subhead."""
    subhead = get_object_or_404(SubHead, pk=pk)
    ctx = get_company_context(request)
    
    if request.method == 'POST':
        form = SubHeadForm(request.POST, instance=subhead, com_id=ctx['com_id'])
        if form.is_valid():
            subhead = form.save(commit=False)
            subhead.com_id = ctx['com_id']
            subhead.save()
            return redirect('account:subhead_list')
    else:
        form = SubHeadForm(instance=subhead, com_id=ctx['com_id'])
    
    return render(request, 'account/head/subhead_form.html', {'form': form, 'action': 'Edit'})


def subhead_delete(request, pk):
    """Delete subhead."""
    subhead = get_object_or_404(SubHead, pk=pk, com_id=request.user.profile.com_id)
    if request.method == 'POST':
        subhead.delete()
        return redirect('account:subhead_list')
    return render(request, 'account/head/subhead_confirm_delete.html', {'subhead': subhead})


# ============================================================================
# COMMON EXPENSE VIEWS
# ============================================================================

logger = logging.getLogger(__name__)

@login_required(login_url='account:login')  # ← login_required যোগ করুন
def add_common_expense(request):
    """Add common expense with duplicate check and proper error handling."""
    
    # ১. পারমিশন চেক (প্রয়োজন অনুযায়ী)
    if not request.user.has_perm('account.add_commonexpense'):
        messages.error(request, "You don't have permission to add expenses.")
        return redirect('account:common_expense_list')
    
    if request.method == "POST":
        # ২. ফাইল হ্যান্ডলিং - শুধু প্রয়োজন হলে
        form = CommonExpenseForm(request.POST, request.FILES or None)
        
        if form.is_valid():
            try:
                # ৩. ক্লিন ডেটা নেওয়া
                head = form.cleaned_data['head']
                subhead = form.cleaned_data['subhead']
                b_id = form.cleaned_data['b_id']
                expense_date = form.cleaned_data['expense_date']
                amount = form.cleaned_data['amount']
                remarks = form.cleaned_data.get('remarks', '').strip()
                invoice_no = form.cleaned_data.get('invoice_no', '').strip()
                
                # ৪. উন্নত ডুপ্লিকেট চেক
                duplicate_check = Q(
                    head=head,  # কেস-ইনসেনসিটিভ
                    subhead=subhead,
                    b_id=b_id,
                    expense_date=expense_date,
                    amount=amount
                )
                
                # রিমার্কস চেক (খালি থাকলে উপেক্ষা করবে)
                if remarks:
                    duplicate_check &= Q(remarks__iexact=remarks)
                else:
                    duplicate_check &= Q(remarks__isnull=True) | Q(remarks='')
                
                # ইনভয়েস নম্বর চেক (খালি থাকলে উপেক্ষা করবে)
                if invoice_no:
                    duplicate_check &= Q(invoice_no__iexact=invoice_no)
                else:
                    duplicate_check &= Q(invoice_no__isnull=True) | Q(invoice_no='')
                
                # ৫. ডুপ্লিকেট চেক এক্সিকিউট
                exists = CommonExpense.objects.filter(duplicate_check).exists()
                
                if exists:
                    messages.warning(request, "⚠️ Duplicate expense entry not allowed. An identical expense already exists.")
                    return render(request, 'account/expense/common_expense.html', {'form': form})
                
                # ৬. ট্রানজেকশনে সেভ (ডাটা ইন্টিগ্রিটি নিশ্চিত)
                with transaction.atomic():
                    expense = form.save(commit=False)
                    
                    # ৭. প্রোফাইল চেক (profile exists কিনা)
                    if hasattr(request.user, 'profile'):
                        expense.emp_id = request.user.profile.login_emp
                        expense.com_id = request.user.profile.com_id
                        expense.byear = request.user.profile.byear
                    else:
                        messages.error(request, "User profile not found. Please contact admin.")
                        return render(request, 'account/expense/common_expense.html', {'form': form})
                    
                    expense.save()
                    
                    # ৮. অডিট লগ (ঐচ্ছিক)
                    logger.info(f"Expense added by {request.user.username}: {expense.id} - {amount}")
                    
                messages.success(request, "✅ Expense saved successfully.")
                return redirect('account:common_expense_list')
                
            except Exception as e:
                # ৯. এরর হ্যান্ডলিং
                logger.error(f"Error saving expense: {str(e)}", exc_info=True)
                messages.error(request, f"An error occurred: {str(e)}")
                return render(request, 'account/expense/common_expense.html', {'form': form})
        else:
            # ১০. ফর্ম ইনভ্যালিড হলে
            messages.error(request, "Please correct the errors below.")
            
    else:
        # ১১. GET রিকোয়েস্ট
        form = CommonExpenseForm()
    
    return render(request, 'account/expense/common_expense.html', {'form': form})


def ajax_load_subheads(request):
    """AJAX view to load subheads for a head."""
    head_id = request.GET.get('head_id')
    subheads = SubHead.objects.filter(head_code_id=head_id)
    return JsonResponse(list(subheads.values('id', 'sub_name', 'sub_code')), safe=False)


from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.shortcuts import render, get_object_or_404, redirect  # ← redirect যোগ করুন
from django.db.models import Sum, Count, Q
from django.core.paginator import Paginator, EmptyPage, PageNotAnInteger
import logging

from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.shortcuts import render, get_object_or_404, redirect
from django.db.models import Sum, Count, Q
from django.core.paginator import Paginator, EmptyPage, PageNotAnInteger
import logging

logger = logging.getLogger(__name__)

@login_required(login_url='account:login')
def common_expense_list(request):
    """Common expense list with filters, search, pagination and summary."""
    try:
        # ১. ইউজার প্রোফাইল চেক
        if not hasattr(request.user, 'profile'):
            messages.error(request, "User profile not found.")
            return redirect('account:dashboard')
        
        # ২. প্রোফাইল ডেটা নেওয়া
        com_id = request.user.profile.com_id
        byear = request.user.profile.byear
        
        # ৩. কোয়েরি তৈরি
        expenses = CommonExpense.objects.filter(
            com_id=com_id,
            byear=byear
        ).select_related('head', 'subhead', 'b_id', 'emp_id')
        
        # ৪. সার্চ ফিল্টার
        search = request.GET.get('search', '')
        if search:
            expenses = expenses.filter(
                Q(head__head_name__icontains=search) |
                Q(subhead__subhead_name__icontains=search) |
                Q(b_id__b_name__icontains=search) |
                Q(remarks__icontains=search) |
                Q(invoice_no__icontains=search)
            )
        
        # ৫. অন্যান্য ফিল্টার (ঐচ্ছিক)
        head = request.GET.get('head')
        if head:
            expenses = expenses.filter(head__id=head)
        
        subhead = request.GET.get('subhead')
        if subhead:
            expenses = expenses.filter(subhead__id=subhead)
        
        from_date = request.GET.get('from_date')
        if from_date:
            expenses = expenses.filter(expense_date__gte=from_date)
        
        to_date = request.GET.get('to_date')
        if to_date:
            expenses = expenses.filter(expense_date__lte=to_date)
        
        # ৬. অর্ডার করা
        expenses = expenses.order_by('-expense_date', '-id')
        
        # ৭. টোটাল অ্যামাউন্ট (সব রেকর্ডের)
        total_amount_all = expenses.aggregate(total=Sum('amount'))['total'] or 0
        total_count_all = expenses.count()
        
        # ৮. পেজিনেশন সেটআপ
        per_page = request.GET.get('per_page', 10)
        try:
            per_page = int(per_page)
        except ValueError:
            per_page = 10
        
        paginator = Paginator(expenses, per_page)
        page_number = request.GET.get('page', 1)
        
        try:
            page_obj = paginator.page(page_number)
        except PageNotAnInteger:
            page_obj = paginator.page(1)
        except EmptyPage:
            page_obj = paginator.page(paginator.num_pages)
        
        # ৯. পেজের জন্য সারাংশ
        page_summary = page_obj.object_list.aggregate(
            total_amount=Sum('amount'),
            total_count=Count('id'),
        )
        
        # ১০. পেজিনেশন কনটেক্সট (pagination.html এর জন্য)
        # GET প্যারামিটারগুলো সংরক্ষণ
        get_params = request.GET.copy()
        if 'page' in get_params:
            del get_params['page']
        query_string = get_params.urlencode()
        
        # ১১. কনটেক্সট
        context = {
            # পেজিনেশনের জন্য (pagination.html এ ব্যবহার হবে)
            'page_obj': page_obj,
            'paginator': paginator,
            'is_paginated': page_obj.has_other_pages(),
            'query_string': query_string,
            'per_page': per_page,
            'search': search,
            
            # ডেটার জন্য
            'expenses': page_obj.object_list,
            
            # টোটালের জন্য
            'total_amount_all': total_amount_all,
            'total_count_all': total_count_all,
            'page_total_amount': page_summary.get('total_amount', 0) or 0,
            'page_total_count': page_summary.get('total_count', 0),
            
            # সামারি
            'summary': {
                'total_amount': total_amount_all,
                'total_count': total_count_all,
            }
        }
        
        return render(request, 'account/expense/common_expense_list.html', context)
        
    except Exception as e:
        logger.error(f"Error in common_expense_list: {str(e)}", exc_info=True)
        messages.error(request, f"An error occurred while loading expenses: {str(e)}")
        context = {
            'page_obj': None,
            'expenses': [],
            'search': '',
            'per_page': 10,
            'total_amount_all': 0,
            'total_count_all': 0,
            'page_total_amount': 0,
            'page_total_count': 0,
            'summary': {
                'total_amount': 0,
                'total_count': 0,
            },
            'is_paginated': False,
            'query_string': '',
        }
        return render(request, 'account/expense/common_expense_list.html', context)


@login_required
def common_expense_update(request, pk):
    """Update common expense."""
    expense = get_object_or_404(CommonExpense, pk=pk)
    
    if request.method == "POST":
        form = CommonExpenseForm(request.POST, request.FILES, instance=expense)
        if form.is_valid():
            form.save()
            messages.success(request, "Common expense updated successfully.")
            return redirect("account:common_expense_list")
    else:
        form = CommonExpenseForm(instance=expense)
    
    return render(request, "account/expense/common_expense_form.html", {
        "form": form,
        "expense": expense,
    })


@login_required
def common_expense_detail(request, pk):
    """Common expense detail view."""
    expense = get_object_or_404(CommonExpense, pk=pk)
    return render(request, 'account/expense/common_expense_detail.html', {'expense': expense})


@login_required
def common_expense_delete(request, pk):
    """Delete common expense."""
    expense = get_object_or_404(CommonExpense, pk=pk)
    if request.method == "POST":
        expense.delete()
        messages.success(request, "Common expense deleted successfully.")
        return redirect("account:common_expense_list")
    return render(request, "account/expense/common_expense_confirm_delete.html", {"object": expense})


@login_required
def common_expense_head(request):
    """Common expense head summary."""
    ctx = get_company_context(request)
    search = request.GET.get('search', '').strip()
    
    qs = CommonExpense.objects.filter(com_id=ctx['com_id'], byear=ctx['byear'])
    
    if search:
        qs = qs.filter(Q(head__h_name__icontains=search) | Q(head__h_code__icontains=search))
    
    common_expense_head = qs.values('head__h_name', 'head__h_code').annotate(
        total_amount=Sum('amount')
    ).order_by('head__h_name')
    
    total_amount_all = qs.aggregate(total_amount=Sum('amount'))['total_amount'] or 0
    
    return render(request, 'account/expense/common_expense_head.html', {
        'common_expense_head': common_expense_head,
        'total_amount_all': total_amount_all,
        'search': search,
    })


def common_expense_subhead_perblock(request):
    """Common expense subhead per block."""
    search_block = request.GET.get('search_block', '').strip()
    block = request.GET.get('block', '').strip()
    
    ctx = get_company_context(request)
    qs = CommonExpense.objects.filter(com_id=ctx['com_id'], byear=ctx['byear'])
    
    if search_block:
        qs = qs.filter(b_id__icontains=search_block)
    if block:
        qs = qs.filter(b_id=block)
    
    block_land_subquery = BlockName.objects.filter(b_name=OuterRef('b_id')).values('b_land_Ac')[:1]
    
    qs = qs.annotate(
        land=Coalesce(Cast(Subquery(block_land_subquery), FloatField()), Value(0.0))
    ).annotate(
        per_acre=Case(
            When(land__gt=0, then=F('amount') / F('land')),
            default=Value(0.0),
            output_field=FloatField()
        )
    ).order_by('-id')
    
    return get_paginated_queryset(qs, request)


def common_expense_page(request):
    """Common expense page."""
    paginated_qs = common_expense_subhead_perblock(request)
    ctx = get_company_context(request)
    
    user_block = CommonExpense.objects.filter(
        com_id=ctx['com_id'], byear=ctx['byear']
    ).values_list('b_id', flat=True).distinct().order_by('b_id')
    
    return render(request, 'account/expense/common_expense/common_expense.html', {
        'paginated_qs': paginated_qs,
        'logged_user': ctx['profile'],
        'block': user_block,
    })


def common_expense_ajax(request):
    """AJAX view for common expense."""
    paginated_qs = common_expense_subhead_perblock(request)
    html = render_to_string('account/expense/common_expense/common_expense_list.html', 
                           {'paginated_qs': paginated_qs}, request=request)
    return JsonResponse({'html': html})


# ============================================================================
# BASIC EXPENSE VIEWS
# ============================================================================

def basic_expense_list(request):
    """List basic expenses."""
    ctx = get_company_context(request)
    
    basic_expenses_qs = BasicExpanseOffice.objects.filter(com_id=ctx['com_id'], byear=ctx['byear']).order_by('-id')
    total_amount = basic_expenses_qs.aggregate(total=Sum('amount'))['total'] or Decimal('0')
    
    business_share_investments = BussinessShareInvest.objects.filter(
        landlord__landlord__com_id=ctx['com_id'], byear=ctx['byear']
    ).select_related('landlord')
    total_interest = business_share_investments.aggregate(total=Sum('total_interest'))['total'] or 0
    
    landlords = Landlord.objects.filter(com_id=ctx['com_id'], catagory_id=4)
    infos = SeedProductionInfo.objects.filter(person__in=landlords, byear=ctx['byear']).order_by('-id')
    total_quantity = infos.aggregate(total=Sum('quantity'))['total'] or 0
    
    total_amount_all = total_amount + total_interest
    perkg_expense = (total_amount_all / Decimal(total_quantity)) if total_quantity > 0 else Decimal('0')
    
    return render(request, 'account/expense/basic_expense_list.html', {
        'basic_expenses_qs': basic_expenses_qs,
        'total_amount': total_amount,
        'total_interest': total_interest,
        'total_quantity': total_quantity,
        'perkg_expense': perkg_expense,
    })


def basic_expense_office_add(request):
    """Add basic office expense."""
    ctx = get_company_context(request)
    
    if request.method == "POST":
        form = BasicExpanseOfficeForm(request.POST)
        if form.is_valid():
            BasicExpanseOffice.objects.create(
                subhead=form.cleaned_data.get("subhead"),
                amount=form.cleaned_data.get("amount"),
                remarks=form.cleaned_data.get("remarks"),
                com_id=ctx['com_id'],
                byear=ctx['byear'],
                emp_id=ctx['login_emp'],
            )
            messages.success(request, "Basic expense added successfully!")
            return redirect("account:basic_expense_list")
    else:
        form = BasicExpanseOfficeForm()
    
    return render(request, "account/expense/basic_expense_form.html", {"form": form})


def basic_expanse_office_edit(request, pk):
    """Edit basic office expense."""
    expense = get_object_or_404(BasicExpanseOffice, id=pk)
    
    if request.method == "POST":
        form = BasicExpanseOfficeForm(request.POST)
        if form.is_valid():
            expense.subhead = form.cleaned_data.get("subhead")
            expense.amount = form.cleaned_data.get("amount")
            expense.remarks = form.cleaned_data.get("remarks")
            expense.save()
            messages.success(request, "Basic expense updated successfully!")
            return redirect("account:basic_expense_list")
    else:
        form = BasicExpanseOfficeForm(initial={
            "subhead": expense.subhead,
            "amount": expense.amount,
            "remarks": expense.remarks,
        })
    
    return render(request, "account/expense/basic_expense_form.html", {
        "form": form,
        "expense": expense
    })


def basic_expanse_office_delete(request, pk):
    """Delete basic office expense."""
    basic_expense = get_object_or_404(BasicExpanseOffice, pk=pk)
    if request.method == 'POST':
        basic_expense.delete()
        messages.success(request, "Basic expense deleted successfully!")
        return redirect('account:basic_expense_list')
    return render(request, 'account/expense/basic_expense_confirm_delete.html', {'basic_expense': basic_expense})


# ============================================================================
# IMMEDIATE DUE BILL VIEWS
# ============================================================================

def immediate_duebill_list(request):
    """List immediate due bills."""
    bills = ImediateDueBill.objects.filter(status='pending').order_by('-id')
    company_total = bills.filter(category="COM").aggregate(total=Sum("amount"))["total"] or 0
    cg_total = bills.filter(category="CG").aggregate(total=Sum("amount"))["total"] or 0
    grand_total = company_total + cg_total
    
    return render(request, 'account/expense/immedite/list.html', {
        "bills": bills,
        "company_total": company_total,
        "cg_total": cg_total,
        "grand_total": grand_total,
    })


def immedite_duebill_create(request):
    """Create immediate due bill."""
    if request.method == "POST":
        form = ImediateDueBillForm(request.POST)
        if form.is_valid():
            form.save()
            return redirect('account:immediate_duebill_list')
    else:
        form = ImediateDueBillForm()
    
    return render(request, 'account/expense/immedite/create.html', {'form': form})


def immedite_duebill_update(request, id):
    """Update immediate due bill."""
    bill = get_object_or_404(ImediateDueBill, id=id)
    if request.method == "POST":
        form = ImediateDueBillFormUpdate(request.POST, instance=bill)
        if form.is_valid():
            form.save()
            messages.success(request, "Immediate Due Bill updated successfully.")
            return redirect('account:immediate_duebill_list')
    else:
        form = ImediateDueBillFormUpdate(instance=bill)
    
    return render(request, 'account/expense/immedite/update.html', {'form': form})


def immedite_duebill_delete(request, id):
    """Delete immediate due bill."""
    bill = get_object_or_404(ImediateDueBill, id=id)
    if request.method == "POST":
        bill.delete()
        return redirect('account:immediate_duebill_list')
    return render(request, 'account/expense/immedite/delete.html', {'bill': bill})


def immediate_duebill_report(request):
    """Generate report for immediate due bills."""
    queryset = ImediateDueBill.objects.all()
    
    start_date = request.GET.get('start_date')
    end_date = request.GET.get('end_date')
    vendor = request.GET.get('vendor')
    
    if start_date:
        queryset = queryset.filter(payable_date__gte=start_date)
    if end_date:
        queryset = queryset.filter(payable_date__lte=end_date)
    if vendor:
        queryset = queryset.filter(vendor__icontains=vendor)
    
    total_bills = queryset.count()
    total_amount = queryset.aggregate(Sum('amount'))['amount__sum'] or 0
    average_amount = queryset.aggregate(Avg('amount'))['amount__avg'] or 0
    highest_amount = queryset.aggregate(Max('amount'))['amount__max'] or 0
    
    date_groups = queryset.values('payable_date').annotate(
        total=Sum('amount')
    ).order_by('payable_date')
    
    dates = [str(item['payable_date']) for item in date_groups]
    amounts = [float(item['total']) for item in date_groups]
    
    context = {
        'bill_data': queryset.order_by('-payable_date'),
        'dates': dates,
        'amounts': amounts,
        'total_bills': total_bills,
        'total_amount': total_amount,
        'average_amount': average_amount,
        'highest_amount': highest_amount,
    }
    
    return render(request, 'account/expense/immedite/immediate_duebill_report.html', context)


# ============================================================================
# CURRENT BLOCK (USER PROFILE) VIEWS
# ============================================================================

@login_required
def current_block_list(request):
    """List current blocks."""
    items = UserProfile.objects.all().order_by('-created_at')
    return render(request, 'account/block/current_block_list.html', {'items': items})


@login_required
def current_block_edit(request, pk):
    """Edit current block."""
    item = get_object_or_404(UserProfile, pk=pk)
    if request.method == 'POST':
        form = UserProfileForm(request.POST, instance=item, user=request.user)
        if form.is_valid():
            form.save()
            messages.success(request, "Record updated successfully!")
            return redirect('account:current_block_list')
    else:
        form = UserProfileForm(instance=item, user=request.user)
    
    return render(request, 'account/block/current_block_form.html', {'form': form})


@login_required
def current_block_delete(request, pk):
    """Delete current block."""
    item = get_object_or_404(UserProfile, pk=pk)
    if request.method == 'POST':
        item.delete()
        messages.success(request, "Record deleted successfully!")
        return redirect('account:current_block_list')
    return render(request, 'account/block/current_block_confirm_delete.html', {'item': item})


# ============================================================================
# PRODUCT DELIVERY VIEWS
# ============================================================================

from decimal import Decimal
from datetime import datetime

from django.db.models import Q, Sum, Avg
from django.shortcuts import render


def com_product_delivery_list(request):
    """List product deliveries with search, date filter and pagination."""

    ctx = get_company_context(request)

    search = request.GET.get("q", "").strip()
    start_date = request.GET.get("start_date", "").strip()
    end_date = request.GET.get("end_date", "").strip()

    # ---------------------------------------------------------
    # Base QuerySet
    # ---------------------------------------------------------
    deliveries_qs = ComProductDelivery.objects.filter(
        landlord__com_id=ctx["com_id"],
        byear=ctx["byear"]
    ).select_related(
        "subhead",
        "landlord"
    )

    # ---------------------------------------------------------
    # Search
    # ---------------------------------------------------------
    if search:
        deliveries_qs = deliveries_qs.filter(
            Q(subhead__sub_name__icontains=search) |
            Q(subhead__sub_code__icontains=search) |
            Q(landlord__LLordID__icontains=search) |
            Q(landlord__LName__icontains=search) |
            Q(landlord__FName__icontains=search) |
            Q(delivery_invoice_no__icontains=search) |
            Q(remarks__icontains=search) |
            Q(delivery_date__icontains=search) |
            Q(rate_product__icontains=search) |
            Q(quantity__icontains=search)
        )

    # ---------------------------------------------------------
    # Start Date
    # ---------------------------------------------------------
    if start_date:
        try:
            start_date_obj = datetime.strptime(
                start_date,
                "%Y-%m-%d"
            ).date()

            deliveries_qs = deliveries_qs.filter(
                delivery_date__gte=start_date_obj
            )

        except ValueError:
            start_date = ""

    # ---------------------------------------------------------
    # End Date
    # ---------------------------------------------------------
    if end_date:
        try:
            end_date_obj = datetime.strptime(
                end_date,
                "%Y-%m-%d"
            ).date()

            deliveries_qs = deliveries_qs.filter(
                delivery_date__lte=end_date_obj
            )

        except ValueError:
            end_date = ""

    # ---------------------------------------------------------
    # GRAND TOTAL
    #
    # IMPORTANT:
    # এই calculation pagination-এর আগে হবে।
    # তাই পুরো filtered result-এর total দেখাবে।
    # ---------------------------------------------------------
    totals = deliveries_qs.aggregate(
        total_quantity=Sum("quantity"),
        total_amount=Sum("amount"),
        avg_rate=Avg("rate_product")
    )

    grand_totals = {
        "quantity": totals["total_quantity"] or Decimal("0"),
        "amount": totals["total_amount"] or Decimal("0"),
        "avg_rate": totals["avg_rate"] or Decimal("0"),
    }

    # ---------------------------------------------------------
    # Order
    # ---------------------------------------------------------
    deliveries_qs = deliveries_qs.order_by("-id")

    # ---------------------------------------------------------
    # PAGINATION
    # ---------------------------------------------------------
    try:
        per_page = int(request.GET.get("per_page", 10))
    except (TypeError, ValueError):
        per_page = 10

    # Allowed rows per page
    allowed_per_page = [10, 20, 50, 100]

    if per_page not in allowed_per_page:
        per_page = 10

    try:
        page_number = int(request.GET.get("page", 1))
    except (TypeError, ValueError):
        page_number = 1

    if page_number < 1:
        page_number = 1

    paginator = Paginator(deliveries_qs, per_page)

    # If page number is too high, go to last page
    if page_number > paginator.num_pages and paginator.num_pages > 0:
        page_number = paginator.num_pages

    page_obj = paginator.get_page(page_number)

    # ---------------------------------------------------------
    # Pagination range
    #
    # Example:
    # 1 2 3 4 5
    # ---------------------------------------------------------
    current_page = page_obj.number
    total_pages = paginator.num_pages

    if total_pages <= 7:

        page_range = range(1, total_pages + 1)

    elif current_page <= 4:

        page_range = range(1, 8)

    elif current_page >= total_pages - 3:

        page_range = range(total_pages - 6, total_pages + 1)

    else:

        page_range = range(
            current_page - 3,
            current_page + 4
        )

    # ---------------------------------------------------------
    # Showing X - Y of Z
    # ---------------------------------------------------------
    total_records = paginator.count

    if total_records > 0:

        start_index = page_obj.start_index()
        end_index = page_obj.end_index()

    else:

        start_index = 0
        end_index = 0

    return render(
        request,
        "account/com_product/deliveries/delivery_list.html",
        {
            "deliveries": page_obj,

            # Pagination
            "page_obj": page_obj,
            "paginator": paginator,
            "page_range": page_range,
            "per_page": per_page,
            "allowed_per_page": allowed_per_page,
            "total_records": total_records,
            "start_index": start_index,
            "end_index": end_index,

            # Search / Filters
            "search": search,
            "start_date": start_date,
            "end_date": end_date,

            # Totals
            "grand_totals": grand_totals,

            # Context
            "byear": ctx["byear"],
        }
    )


def com_product_delivery_create(request):
    """Create product delivery."""
    if request.method == "POST":
        form = ComProductDeliveryForm(request.POST, user=request.user)
        if form.is_valid():
            obj = form.save(commit=False)
            obj.byear = request.user.profile.byear
            obj.save()
            return redirect("account:com_product_delivery_list")
    else:
        form = ComProductDeliveryForm(user=request.user)
    
    return render(request, "account/com_product/deliveries/delivery_form.html", {
        "form": form,
        "title": "Add Product Delivery"
    })


# ============================================================================
# DELIVERY INVOICE DETAIL + PDF
# ============================================================================

def com_product_delivery_detail(request, delivery_invoice_no):
    """Display complete delivery invoice with all product rows and PDF export."""

    # ========================================================================
    # GET ALL RECORDS FOR THIS INVOICE
    # ========================================================================

    deliveries = (
        ComProductDelivery.objects
        .select_related(
            'subhead',
            'landlord',
            'byear'
        )
        .filter(
            delivery_invoice_no=delivery_invoice_no
        )
        .order_by('id')
    )

    if not deliveries.exists():
        return HttpResponse(
            "Delivery invoice not found.",
            status=404
        )

    # First record contains common invoice information
    first_delivery = deliveries.first()

    # ========================================================================
    # CALCULATE TOTALS
    # ========================================================================

    total_quantity = sum(
        (item.quantity or 0)
        for item in deliveries
    )

    total_amount = sum(
        (item.amount or 0)
        for item in deliveries
    )
    from num2words import num2words

    total_amount_words = num2words(
        total_amount,
        lang='en'
    ).title() + " Tk. Only"
    # ========================================================================
    # PDF EXPORT
    # ========================================================================

    if request.GET.get('pdf'):

        response = HttpResponse(
            content_type='application/pdf'
        )

        response['Content-Disposition'] = (
            f'attachment; '
            f'filename="Delivery_{delivery_invoice_no}.pdf"'
        )

        doc = SimpleDocTemplate(
            response,
            pagesize=A4,
            rightMargin=30,
            leftMargin=30,
            topMargin=40,
            bottomMargin=40
        )

        elements = []
        styles = getSampleStyleSheet()

        # --------------------------------------------------------------------
        # HEADER
        # --------------------------------------------------------------------

        elements.append(
            Paragraph(
                '<b>Sonali Agro Firm</b>',
                styles['Title']
            )
        )

        elements.append(
            Paragraph(
                'PRODUCT DELIVERY INVOICE',
                styles['Heading2']
            )
        )

        elements.append(
            Spacer(1, 15)
        )

        # --------------------------------------------------------------------
        # INVOICE INFORMATION
        # --------------------------------------------------------------------

        landlord_name = ''

        landlord_id = ''

        if first_delivery.landlord:

            landlord_name = getattr(
                first_delivery.landlord,
                'LName',
                ''
            )

            landlord_id = getattr(
                first_delivery.landlord,
                'LLordID',
                ''
            )

        delivery_date = ''

        if first_delivery.delivery_date:

            delivery_date = (
                first_delivery.delivery_date
                .strftime('%Y-%m-%d')
            )

        byear_name = ''

        if first_delivery.byear:
            byear_name = str(first_delivery.byear)

        invoice_info = [
            [
                'Invoice No.',
                str(delivery_invoice_no)
            ],

            [
                'Delivery Date',
                delivery_date
            ],

            [
                'Deliver For',
                landlord_name
            ],

            [
                'Landlord ID',
                landlord_id
            ],

            [
                'Business Year',
                byear_name
            ],

            [
                'Remarks',
                first_delivery.remarks or ''
            ],
        ]

        invoice_table = Table(
            invoice_info,
            colWidths=[
                1.8 * inch,
                5.0 * inch
            ]
        )

        invoice_table.setStyle(
            TableStyle([
                (
                    'GRID',
                    (0, 0),
                    (-1, -1),
                    0.5,
                    colors.black
                ),

                (
                    'BACKGROUND',
                    (0, 0),
                    (0, -1),
                    colors.lightgrey
                ),

                (
                    'FONTNAME',
                    (0, 0),
                    (0, -1),
                    'Helvetica-Bold'
                ),

                (
                    'VALIGN',
                    (0, 0),
                    (-1, -1),
                    'TOP'
                ),

                (
                    'LEFTPADDING',
                    (0, 0),
                    (-1, -1),
                    6
                ),

                (
                    'RIGHTPADDING',
                    (0, 0),
                    (-1, -1),
                    6
                ),

                (
                    'TOPPADDING',
                    (0, 0),
                    (-1, -1),
                    5
                ),

                (
                    'BOTTOMPADDING',
                    (0, 0),
                    (-1, -1),
                    5
                ),
            ])
        )

        elements.append(invoice_table)

        elements.append(
            Spacer(1, 20)
        )

        # --------------------------------------------------------------------
        # ALL PRODUCTS
        # --------------------------------------------------------------------

        product_data = [
            [
                '#',
                'Product Code',
                'Product Name',
                'Qty',
                'Rate',
                'Amount'
            ]
        ]

        for index, item in enumerate(
            deliveries,
            start=1
        ):

            product_code = ''

            product_name = ''

            if item.subhead:

                product_code = getattr(
                    item.subhead,
                    'sub_code',
                    ''
                )

                product_name = getattr(
                    item.subhead,
                    'sub_name',
                    ''
                )

            product_data.append([
                str(index),

                product_code,

                product_name,

                f'{item.quantity or 0:.2f}',

                f'{item.rate_product or 0:.2f}',

                f'{item.amount or 0:.2f}',
            ])

        # --------------------------------------------------------------------
        # TOTAL ROW
        # --------------------------------------------------------------------

        product_data.append([
            '',
            '',
            'TOTAL',
            f'{total_quantity:.2f}',
            '',
            f'{total_amount:,.2f}',
        ])

        # --------------------------------------------------------------------
        # TOTAL AMOUNT IN WORDS ROW
        # --------------------------------------------------------------------

        product_data.append([
            total_amount_words,
            '',
            '',
            '',
            '',
            '',
        ])

        product_table = Table(
            product_data,
            colWidths=[
                0.4 * inch,
                1.25 * inch,
                2.45 * inch,
                0.8 * inch,
                0.9 * inch,
                1.0 * inch,
            ],
            repeatRows=1
        )

        product_table.setStyle(
            TableStyle([
                # ------------------------------------------------------------
                # HEADER
                # ------------------------------------------------------------
                (
                    'BACKGROUND',
                    (0, 0),
                    (-1, 0),
                    colors.darkblue
                ),

                (
                    'TEXTCOLOR',
                    (0, 0),
                    (-1, 0),
                    colors.white
                ),

                (
                    'FONTNAME',
                    (0, 0),
                    (-1, 0),
                    'Helvetica-Bold'
                ),

                # ------------------------------------------------------------
                # GRID
                # ------------------------------------------------------------
                (
                    'GRID',
                    (0, 0),
                    (-1, -1),
                    0.5,
                    colors.black
                ),

                # ------------------------------------------------------------
                # ALIGNMENT
                # ------------------------------------------------------------
                (
                    'ALIGN',
                    (0, 1),
                    (0, -1),
                    'CENTER'
                ),

                (
                    'ALIGN',
                    (3, 1),
                    (-1, -1),
                    'RIGHT'
                ),

                # ------------------------------------------------------------
                # TOTAL ROW
                # ------------------------------------------------------------
                (
                    'BACKGROUND',
                    (0, -2),
                    (-1, -2),
                    colors.lightgrey
                ),

                (
                    'FONTNAME',
                    (0, -2),
                    (-1, -2),
                    'Helvetica-Bold'
                ),

                # ------------------------------------------------------------
                # TOTAL AMOUNT IN WORDS
                # ------------------------------------------------------------
                (
                    'SPAN',
                    (0, -1),
                    (-1, -1)
                ),

                (
                    'ALIGN',
                    (0, -1),
                    (-1, -1),
                    'RIGHT'
                ),

                (
                    'FONTSIZE',
                    (0, -1),
                    (-1, -1),
                    8
                ),

                (
                    'FONTNAME',
                    (0, -1),
                    (-1, -1),
                    'Helvetica'
                ),

                (
                    'VALIGN',
                    (0, 0),
                    (-1, -1),
                    'MIDDLE'
                ),
            ])
        )

        elements.append(product_table)

        elements.append(
            Spacer(1, 30)
        )

        # --------------------------------------------------------------------
        # SIGNATURE
        # --------------------------------------------------------------------

        signature_data = [            

            [
                '________________',
                '________________',
                '________________'
            ],
            [
                'Prepared By',
                'Checked By',
                'Authorized Signature'
            ]
        ]

        signature_table = Table(
            signature_data,
            colWidths=[
                2.2 * inch,
                2.2 * inch,
                2.2 * inch
            ]
        )

        signature_table.setStyle(
            TableStyle([
                (
                    'ALIGN',
                    (0, 0),
                    (-1, -1),
                    'CENTER'
                ),

                (
                    'FONTNAME',
                    (0, 0),
                    (-1, 0),
                    'Helvetica-Bold'
                ),
            ])
        )

        elements.append(signature_table)

        elements.append(
            Spacer(1, 20)
        )

        elements.append(
            Paragraph(
                f'Generated On: '
                f'{datetime.now().strftime("%Y-%m-%d %H:%M")}',
                styles['Normal']
            )
        )

        doc.build(elements)

        return response

    # ========================================================================
    # HTML DETAIL PAGE
    # ========================================================================

    return render(
        request,
        'account/com_product/deliveries/com_product_delivery_detail.html',
        {
            'delivery': first_delivery,
            'deliveries': deliveries,
            'total_quantity': total_quantity,
            'total_amount': total_amount,
        }
    )


def com_product_delivery_update(request, pk):
    """Update product delivery."""
    ctx = get_company_context(request)
    delivery = get_object_or_404(ComProductDelivery, pk=pk)
    
    if request.method == "POST":
        form = ComProductDeliveryForm(request.POST, instance=delivery, user=request.user)
        if form.is_valid():
            obj = form.save(commit=False)
            obj.byear = ctx['byear']
            obj.save()
            return redirect("account:com_product_delivery_list")
    else:
        form = ComProductDeliveryForm(instance=delivery, user=request.user)
    
    return render(request, "account/com_product/deliveries/delivery_form.html", {
        "form": form,
        "title": "Edit Product Delivery"
    })


def com_product_delivery_delete(request, pk):
    """Delete product delivery."""
    delivery = get_object_or_404(ComProductDelivery, pk=pk)
    if request.method == "POST":
        delivery.delete()
        return redirect("account:com_product_delivery_list")
    return render(request, "account/com_product/deliveries/delivery_confirm_delete.html", {"delivery": delivery})





def com_product_delivery_total_bill(request):
    """
    Product delivery total bill summary.

    Shows:
    - Grand total quantity
    - Grand total amount
    - Average product rate
    - Summary by product/subhead
    - Summary by landlord
    """

    # ------------------------------------------------------------
    # Company / Business Year Context
    # ------------------------------------------------------------
    ctx = get_company_context(request)

    com_id = ctx["com_id"]
    byear = ctx["byear"]

    # ------------------------------------------------------------
    # Base QuerySet
    # ------------------------------------------------------------
    deliveries_qs = (
        ComProductDelivery.objects
        .filter(
            landlord__com_id=com_id,
            byear=byear,
        )
        .select_related(
            "subhead",
            "landlord",
            "byear",
        )
        .order_by("-delivery_date", "-id")
    )

    # ------------------------------------------------------------
    # Grand Totals
    # ------------------------------------------------------------
    totals = deliveries_qs.aggregate(
        total_quantity=Sum("quantity"),
        total_amount=Sum("amount"),
        avg_rate=Avg("rate_product"),
    )

    grand_totals = {
        "quantity": totals["total_quantity"] or Decimal("0.00"),
        "amount": totals["total_amount"] or Decimal("0.00"),
        "avg_rate": totals["avg_rate"] or Decimal("0.00"),
    }

    # ------------------------------------------------------------
    # Total Records
    # ------------------------------------------------------------
    total_records = deliveries_qs.count()

    # ------------------------------------------------------------
    # Total Unique Invoices
    # ------------------------------------------------------------
    total_invoices = (
        deliveries_qs
        .values("delivery_invoice_no")
        .distinct()
        .count()
    )

    # ------------------------------------------------------------
    # Summary by Product / Subhead
    # ------------------------------------------------------------
    subhead_summary = (
        deliveries_qs
        .values(
            "subhead_id",
            "subhead__sub_code",
            "subhead__sub_name",
        )
        .annotate(
            total_quantity=Sum("quantity"),
            total_amount=Sum("amount"),
            avg_rate=Avg("rate_product"),
            item_count=Count("id"),
        )
        .order_by(
            "subhead__sub_code",
            "subhead__sub_name",
        )
    )

    # ------------------------------------------------------------
    # Percentage Calculation
    # ------------------------------------------------------------
    total_amount = grand_totals["amount"]

    for item in subhead_summary:

        item_total = item["total_amount"] or Decimal("0.00")

        if total_amount > 0:
            item["percentage"] = (
                item_total / total_amount
            ) * Decimal("100")
        else:
            item["percentage"] = Decimal("0.00")

    # ------------------------------------------------------------
    # Summary by Landlord
    # ------------------------------------------------------------
    landlord_summary = (
        deliveries_qs
        .values(
            "landlord_id",
            "landlord__LLordID",
            "landlord__LName",
            "landlord__FName",
        )
        .annotate(
            total_quantity=Sum("quantity"),
            total_amount=Sum("amount"),

            # Number of product delivery rows
            delivery_count=Count("id"),

            # Number of unique invoices
            invoice_count=Count(
                "delivery_invoice_no",
                distinct=True,
            ),
        )
        .order_by(
            "landlord__LName",
            "landlord__FName",
        )
    )

    # ------------------------------------------------------------
    # Context
    # ------------------------------------------------------------
    context = {
        "title": "Product Delivery Total Bill",
        "byear": byear,

        "grand_totals": grand_totals,

        "subhead_summary": subhead_summary,

        "landlord_summary": landlord_summary,

        "total_records": total_records,
        "total_invoices": total_invoices,
    }

    return render(
        request,
        "account/com_product/deliveries/delivery_total_bill.html",
        context,
    )


# ============================================================================
# H VARIETY VIEWS
# ============================================================================

def add_hvariety(request):
    """Add new variety."""
    ctx = get_company_context(request)
    
    if request.method == 'POST':
        form = HVarietyForm(request.POST)
        if form.is_valid():
            obj = form.save(commit=False)
            
            last_obj = HVariety.objects.order_by('-variety_id').first()
            if last_obj and last_obj.variety_id.startswith("VC"):
                try:
                    last_num = int(last_obj.variety_id.replace("VC", ""))
                    new_num = last_num + 1
                except:
                    new_num = 1
            else:
                new_num = 1
            
            obj.variety_id = f"VC{new_num}"
            obj.company = ctx['com_id']
            obj.save()
            return redirect('account:hvariety_list')
    else:
        form = HVarietyForm()
    
    return render(request, 'account/hvariety/hvariety_form.html', {'form': form})


def hvariety_list(request):
    """List varieties."""
    varieties = HVariety.objects.all()
    return render(request, 'account/hvariety/hvariety_list.html', {'varieties': varieties})


def edit_hvariety(request, pk):
    """Edit variety."""
    variety = get_object_or_404(HVariety, pk=pk)
    if request.method == 'POST':
        form = HVarietyForm(request.POST, instance=variety)
        if form.is_valid():
            form.save()
            return redirect('account:hvariety_list')
    else:
        form = HVarietyForm(instance=variety)
    return render(request, 'account/hvariety/hvariety_form.html', {'form': form, 'variety': variety})


def delete_hvariety(request, pk):
    """Delete variety."""
    variety = get_object_or_404(HVariety, pk=pk)
    if request.method == 'POST':
        variety.delete()
        return redirect('account:hvariety_list')
    return render(request, 'account/hvariety/hvariety_confirm_delete.html', {'variety': variety})


# ============================================================================
# MRR VIEWS
# ============================================================================

def mrr_create(request):
    """Create MRR."""
    if request.method == 'POST':
        form = MRRForm(request.POST)
        if form.is_valid():
            mrr = form.save(commit=False)
            
            last_mrr = MRR.objects.order_by('-mrr_no').first()
            if last_mrr and last_mrr.mrr_no.startswith("MRR"):
                try:
                    last_num = int(last_mrr.mrr_no.replace("MRR", ""))
                    new_num = last_num + 1
                except:
                    new_num = 1
            else:
                new_num = 1
            
            mrr.mrr_no = f"MRR{new_num}"
            mrr.save()
            return redirect('account:mrr_list')
    else:
        form = MRRForm()
    return render(request, 'account/mrr/mrr_form.html', {'form': form})


def mrr_calc_ajax(request):
    """AJAX view for MRR calculation."""
    try:
        qty = Decimal(request.GET.get('qty', 0))
        rate = Decimal(request.GET.get('rate', 0))
    except:
        qty = Decimal(0)
        rate = Decimal(0)
    
    total = qty * rate
    return JsonResponse({'total_price': float(total)})


def mrr_list(request):
    """List MRRs."""
    mrrs = MRR.objects.all()
    return render(request, 'account/mrr/mrr_list.html', {'mrrs': mrrs})


# ============================================================================
# EMPLOYEE PERMISSION VIEWS
# ============================================================================

@login_required
def emp_permition_create(request):
    """Create employee permission."""
    ctx = get_company_context(request)
    now = timezone.now()
    
    employees = UserProfile.objects.filter(com_id=ctx['com_id']).select_related('login_emp', 'byear', 'user').order_by('login_emp')
    b_years = Byear.objects.filter(com_id=ctx['com_id']).order_by('byear')
    
    if request.method == 'POST':
        try:
            employee = get_object_or_404(UserProfile, pk=request.POST.get('employee'), com_id=ctx['com_id'])
            byear = get_object_or_404(Byear, pk=request.POST.get('b_year'), com_id=ctx['com_id'])
            
            start_time = timezone.datetime.fromisoformat(request.POST.get('start_time').replace('T', ' '))
            end_time = timezone.datetime.fromisoformat(request.POST.get('end_time').replace('T', ' '))
            
            if not timezone.is_aware(start_time):
                start_time = timezone.make_aware(start_time)
            if not timezone.is_aware(end_time):
                end_time = timezone.make_aware(end_time)
            
            if end_time <= start_time:
                raise ValueError("End time must be greater than start time.")
            
            time_duration = end_time - start_time
            
            permission, created = EmpPermition.objects.update_or_create(
                employee_id=employee,
                defaults={'byear': byear, 'start_time': start_time, 'end_time': end_time, 'time_duration': time_duration}
            )
            
            messages.success(request, f"Permission {'created' if created else 'updated'} successfully for {employee}.")
            return redirect('account:emp_permition_create')
        except Exception as e:
            messages.error(request, f"Error: {str(e)}")
    
    timeDuration = EmpPermition.objects.filter(employee_id__com_id=ctx['com_id']).select_related(
        'employee_id__login_emp', 'employee_id__user', 'employee_id__byear', 'byear'
    ).order_by('-start_time')[:20]
    
    return render(request, "account/block/emp_byear_permit.html", {
        'employees': employees,
        'b_years': b_years,
        'user_byear': ctx['byear'],
        'timeDuration': timeDuration,
        'now': now,
        'start_value': now,
        'end_value': now + timedelta(hours=1),
        'user': request.user,
    })


@login_required
def update_employee_to_current_byear(request):
    """Update employee to current business year."""
    if request.method != "POST":
        return JsonResponse({"success": False, "message": "POST request required."}, status=405)
    
    employee_id = request.POST.get("employee_id")
    if not employee_id:
        return JsonResponse({"success": False, "message": "employee_id missing."}, status=400)
    
    try:
        company_id = request.user.profile.com_id_id
        employee = UserProfile.objects.filter(pk=employee_id, com_id_id=company_id).first()
        
        if not employee:
            return JsonResponse({"success": False, "message": "Employee not found."}, status=404)
        
        active_byear = Byear.objects.filter(com_id_id=company_id, current_status="ON").first()
        if not active_byear:
            return JsonResponse({"success": False, "message": "No active Business Year found."}, status=400)
        
        employee.byear_id = active_byear.pk
        employee.save(update_fields=["byear"])
        employee.refresh_from_db()
        
        return JsonResponse({
            "success": True,
            "message": "Business Year updated successfully.",
            "employee_id": employee.pk,
            "byear": employee.byear_id,
        })
    except Exception as e:
        return JsonResponse({"success": False, "message": str(e)}, status=500)


@login_required
def employee_permission_status(request):
    """Get employee permission status."""
    try:
        profile = UserProfile.objects.select_related('login_emp', 'byear', 'com_id').get(user=request.user)
    except UserProfile.DoesNotExist:
        return JsonResponse({'active': False, 'message': 'User profile not found.'})
    
    permission = EmpPermition.objects.select_related('byear', 'employee_id__login_emp').filter(employee_id=profile).first()
    
    if not permission:
        return JsonResponse({'active': False})
    
    now = timezone.now()
    
    if permission.end_time <= now:
        return JsonResponse({'active': False, 'expired': True})
    
    if permission.start_time > now:
        return JsonResponse({
            'active': False,
            'upcoming': True,
            'start_time': permission.start_time.isoformat(),
        })
    
    employee_name = str(profile.login_emp) if profile.login_emp else (request.user.get_full_name() or request.user.username)
    current_byear = permission.byear.byear if permission.byear else '-'
    
    active_byear = Byear.objects.filter(com_id=profile.com_id, current_status='ON').order_by('byear').first()
    next_byear = active_byear.byear if active_byear else '-'
    
    return JsonResponse({
        "active": True,
        "employee_id": permission.employee_id.pk,
        "employee_name": employee_name,
        "current_byear": permission.employee_id.byear.byear if permission.employee_id.byear else None,
        "next_byear": next_byear,
        "end_time": permission.end_time.isoformat(),
    })


from django.shortcuts import render, redirect
from django.contrib import messages
from .forms import DailyDriveReportForm, DailyDriveReportSearchForm
from .models import DailyDriveReport

def create_report(request):
    user_profile = request.user.profile  # Assuming the user has a related profile
    user_byear = user_profile.byear  # Get the user's business year
    user_com_id = user_profile.com_id  # Get the user's company ID
    if request.method == 'POST':
        form = DailyDriveReportForm(request.POST)
        if form.is_valid():
            report = form.save(commit=False)
            report.byear = user_byear
            report.entry_by = user_profile
            report.com_id = user_com_id
            report.save()
            messages.success(request, 'ড্রাইভ রিপোর্ট সফলভাবে তৈরি হয়েছে!')
            return redirect('account:report_list')
        else:
            messages.error(request, 'ফর্মটি সঠিকভাবে পূরণ করুন।')
    else:
        form = DailyDriveReportForm()
    
    return render(request, 'account/car/report_form.html', {'form': form})

def search_reports(request):
    form = DailyDriveReportSearchForm(request.GET or None)
    reports = DailyDriveReport.objects.filter(
        com_id=request.user.profile.com_id, 
        byear=request.user.profile.byear
        ).order_by('-drive_day', '-id')
    
    if form.is_valid():
        if form.cleaned_data.get('start_date'):
            reports = reports.filter(drive_day__gte=form.cleaned_data['start_date'])
        if form.cleaned_data.get('end_date'):
            reports = reports.filter(drive_day__lte=form.cleaned_data['end_date'])
        if form.cleaned_data.get('min_amount'):
            reports = reports.filter(deposited_amount__gte=form.cleaned_data['min_amount'])
        if form.cleaned_data.get('max_amount'):
            reports = reports.filter(deposited_amount__lte=form.cleaned_data['max_amount'])
    
    return render(request, 'account/car/report_list.html', {'reports': reports, 'form': form})

from django.shortcuts import render, get_object_or_404, redirect
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator, EmptyPage, PageNotAnInteger
from django.db.models import Sum, Q
from django.http import HttpResponse, JsonResponse
from django.utils import timezone
from django.db.models.functions import TruncMonth, TruncYear
import csv
import openpyxl
from openpyxl.styles import Font, Alignment, PatternFill, Border, Side
from datetime import datetime
from decimal import Decimal

from .models import DailyDriveReport
from .forms import DailyDriveReportForm, DailyDriveReportSearchForm, DailyDriveReportBulkUploadForm

# @login_required
# def ping_session(request):
#     """ Keeps the authenticated user's session active and provides a simple response for AJAX/session heartbeat requests. """
#     return JsonResponse({ 'status': 'ok', 'authenticated': True, })





@login_required
def report_list_info(request):
    """
    ড্রাইভ রিপোর্টের লিস্ট এবং মোট হিসাব দেখানোর ভিউ।
    """

    # কোম্পানি এবং business year অনুযায়ী সব রিপোর্ট
    reports = DailyDriveReport.objects.filter(
        com_id=request.user.profile.com_id,
        byear=request.user.profile.byear
    ).order_by('-drive_day', '-id')

    # Database থেকে মূল Total হিসাব
    total_summary = reports.aggregate(
        total_deposited=Sum('deposited_amount'),
        total_drive_km=Sum('drive_km'),

        total_fuel_lpg=Sum('fuel_LPG'),
        total_fuel_petrol=Sum('fuel_petrol'),
        total_motor_others=Sum('motor_others'),

        total_trol=Sum('trol'),
        total_tour_bill=Sum('tour_bill'),
        total_daily_allowances=Sum('daily_allowances'),
        total_driver_salary=Sum('driver_salary'),
        total_others=Sum('others'),
    )

    # None হলে 0 করার জন্য
    total_deposited = total_summary.get('total_deposited') or 0
    total_drive_km = total_summary.get('total_drive_km') or 0

    total_fuel_lpg = total_summary.get('total_fuel_lpg') or 0
    total_fuel_petrol = total_summary.get('total_fuel_petrol') or 0
    total_motor_others = total_summary.get('total_motor_others') or 0

    total_trol = total_summary.get('total_trol') or 0
    total_tour_bill = total_summary.get('total_tour_bill') or 0
    total_daily_allowances = total_summary.get('total_daily_allowances') or 0
    total_driver_salary = total_summary.get('total_driver_salary') or 0
    total_others = total_summary.get('total_others') or 0

    # ---------------------------------------------------------
    # মোট Fuel
    # ---------------------------------------------------------
    total_fuel = (
        total_fuel_lpg
        + total_fuel_petrol
        + total_motor_others
    )

    # ---------------------------------------------------------
    # মোট Driver Bill
    # Salary + Allowance + Tour
    # ---------------------------------------------------------
    total_driver_bill = (
        total_driver_salary
        + total_daily_allowances
        + total_tour_bill
    )
    # ---------------------------------------------------------
    # মোট Others Cost
    # ---------------------------------------------------------
    total_others_cost = total_others + total_trol


    # ---------------------------------------------------------
    # মোট Expenses
    # ---------------------------------------------------------
    total_expenses = (
        total_fuel
        + total_trol
        + total_tour_bill
        + total_daily_allowances
        + total_driver_salary
        + total_others
    )

    # ---------------------------------------------------------
    # Net
    # ---------------------------------------------------------
    total_net = total_deposited - total_expenses

    # ---------------------------------------------------------
    # Per KM Driver Bill
    # ---------------------------------------------------------
    if total_drive_km:
        per_km_driver_bill = total_driver_bill / total_drive_km
    else:
        per_km_driver_bill = 0

    per_km_driver_bill = round(per_km_driver_bill, 2)

    # ---------------------------------------------------------
    # Per KM Total Cost
    # ---------------------------------------------------------
    if total_drive_km:
        per_km_cost = total_expenses / total_drive_km
    else:
        per_km_cost = 0

    per_km_cost = round(per_km_cost, 2)

    # ---------------------------------------------------------
    # Per KM Fuel Cost
    # ---------------------------------------------------------
    if total_drive_km:
        per_total_fuel_cost = total_fuel / total_drive_km
    else:
        per_total_fuel_cost = 0

    per_total_fuel_cost = round(per_total_fuel_cost, 2)
    if total_drive_km:
        per_total_others_cost = total_others_cost / total_drive_km 
    else: 
        per_total_others_cost=0      
    per_total_others_cost = round(per_total_others_cost, 2)

    # Negative value না দেখানোর জন্য
    per_km_cost = max(per_km_cost, 0)
    per_total_fuel_cost = max(per_total_fuel_cost, 0)
    per_km_driver_bill = max(per_km_driver_bill, 0)
    per_total_others_cost = max(per_total_others_cost, 0)

    # ---------------------------------------------------------
    # Summary dictionary update
    # ---------------------------------------------------------
    total_summary.update({
        'total_fuel': total_fuel,
        'total_expenses': total_expenses,
        'total_net': total_net,
        'total_trol': total_trol,
        'total_others': total_others,
        'total_others_cost': total_others_cost,
        'total_tour_bill': total_tour_bill,

        'total_driver_bill': total_driver_bill,

        'Per_km_cost': per_km_cost,
        'Per_total_fuel_cost': per_total_fuel_cost,
        'Per_km_driver_bill': per_km_driver_bill,
        'Per_total_others_cost': per_total_others_cost,

        'total_count': reports.count(),
    })

    # ---------------------------------------------------------
    # Context
    # ---------------------------------------------------------
    context = {
        'reports': reports,
        'total_summary': total_summary,

        # HTML-এ সরাসরি ব্যবহার করার জন্য
        'total_fuel': total_fuel,
        'total_expenses': total_expenses,
        'total_driver_bill': total_driver_bill,
        'total_others_cost': total_others_cost,
        'total_trol': total_trol,
        'total_others': total_others,

        'per_km_cost': per_km_cost,
        'per_total_fuel_cost': per_total_fuel_cost,
        'per_km_driver_bill': per_km_driver_bill,
        'per_total_others_cost': per_total_others_cost,

        'total_net': total_net,
    }

    return render(
        request,
        'account/car/report_list_info.html',
        context
    )


@login_required
def report_list_info_search(request, month):
    """
    ড্রাইভ রিপোর্টের লিস্ট এবং মোট হিসাব দেখানোর ভিউ।
    """

    # ---------------------------------------------------------
    # Decimal Field
    # ---------------------------------------------------------
    money_field = DecimalField(
        max_digits=18,
        decimal_places=2
    )

    # ---------------------------------------------------------
    # Reports
    # ---------------------------------------------------------
    reports = DailyDriveReport.objects.filter(
        com_id=request.user.profile.com_id,
        byear=request.user.profile.byear,
        drive_day__month=month
    ).annotate(

        # -----------------------------------------------------
        # Row Total Fuel
        # LPG + Petrol + Motor
        # -----------------------------------------------------
        row_total_fuel=ExpressionWrapper(
            Coalesce(
                F('fuel_LPG'),
                Value(0, output_field=money_field)
            )
            + Coalesce(
                F('fuel_petrol'),
                Value(0, output_field=money_field)
            )
            + Coalesce(
                F('motor_others'),
                Value(0, output_field=money_field)
            ),
            output_field=money_field
        ),

        # -----------------------------------------------------
        # Per KM Fuel
        # Row Total Fuel / Drive KM
        # -----------------------------------------------------
        per_km_fuel=Case(
            When(
                drive_km__gt=0,
                then=ExpressionWrapper(
                    (
                        Coalesce(
                            F('fuel_LPG'),
                            Value(0, output_field=money_field)
                        )
                        + Coalesce(
                            F('fuel_petrol'),
                            Value(0, output_field=money_field)
                        )
                        + Coalesce(
                            F('motor_others'),
                            Value(0, output_field=money_field)
                        )
                    ) / F('drive_km'),
                    output_field=money_field
                )
            ),
            default=Value(
                0,
                output_field=money_field
            ),
            output_field=money_field
        ),

        # -----------------------------------------------------
        # Row Total Expenses
        # -----------------------------------------------------
        row_total_expenses=ExpressionWrapper(
            Coalesce(
                F('fuel_LPG'),
                Value(0, output_field=money_field)
            )
            + Coalesce(
                F('fuel_petrol'),
                Value(0, output_field=money_field)
            )
            + Coalesce(
                F('motor_others'),
                Value(0, output_field=money_field)
            )
            + Coalesce(
                F('trol'),
                Value(0, output_field=money_field)
            )
            + Coalesce(
                F('tour_bill'),
                Value(0, output_field=money_field)
            )
            + Coalesce(
                F('daily_allowances'),
                Value(0, output_field=money_field)
            )
            + Coalesce(
                F('driver_salary'),
                Value(0, output_field=money_field)
            )
            + Coalesce(
                F('others'),
                Value(0, output_field=money_field)
            ),
            output_field=money_field
        )

    ).order_by(
        '-drive_day',
        '-id'
    )

    # ---------------------------------------------------------
    # Database থেকে মূল Total হিসাব
    # ---------------------------------------------------------
    total_summary = reports.aggregate(
        total_deposited=Sum('deposited_amount'),
        total_drive_km=Sum('drive_km'),

        total_fuel_lpg=Sum('fuel_LPG'),
        total_fuel_petrol=Sum('fuel_petrol'),
        total_motor_others=Sum('motor_others'),

        total_trol=Sum('trol'),
        total_tour_bill=Sum('tour_bill'),
        total_daily_allowances=Sum('daily_allowances'),
        total_driver_salary=Sum('driver_salary'),
        total_others=Sum('others'),
    )

    # ---------------------------------------------------------
    # None হলে 0
    # ---------------------------------------------------------
    total_deposited = total_summary.get('total_deposited') or 0
    total_drive_km = total_summary.get('total_drive_km') or 0

    total_fuel_lpg = total_summary.get('total_fuel_lpg') or 0
    total_fuel_petrol = total_summary.get('total_fuel_petrol') or 0
    total_motor_others = total_summary.get('total_motor_others') or 0

    total_trol = total_summary.get('total_trol') or 0
    total_tour_bill = total_summary.get('total_tour_bill') or 0
    total_daily_allowances = total_summary.get('total_daily_allowances') or 0
    total_driver_salary = total_summary.get('total_driver_salary') or 0
    total_others = total_summary.get('total_others') or 0

    # ---------------------------------------------------------
    # মোট Fuel
    # ---------------------------------------------------------
    total_fuel = (
        total_fuel_lpg
        + total_fuel_petrol
        + total_motor_others
    )

    # ---------------------------------------------------------
    # মোট Driver Bill
    # Salary + Allowance + Tour
    # ---------------------------------------------------------
    total_driver_bill = (
        total_driver_salary
        + total_daily_allowances
        + total_tour_bill
    )

    # ---------------------------------------------------------
    # Fuel ছাড়া Other Expenses
    # Trol + Tour + Allowance + Salary + Others
    # ---------------------------------------------------------
    total_other_bill = (
        total_trol        
        + total_others
    )

    # ---------------------------------------------------------
    # মোট Expenses
    # ---------------------------------------------------------
    total_expenses = (
        total_fuel
        + total_driver_bill
        + total_other_bill
    )

    # ---------------------------------------------------------
    # Net
    # ---------------------------------------------------------
    total_net = (
        total_deposited
        - total_expenses
    )

    # ---------------------------------------------------------
    # Per KM Driver Bill
    # ---------------------------------------------------------
    if total_drive_km:
        per_km_driver_bill = (
            total_driver_bill / total_drive_km
        )
    else:
        per_km_driver_bill = 0

    per_km_driver_bill = round(
        per_km_driver_bill,
        2
    )

    per_km_driver_bill = max(
        per_km_driver_bill,
        0
    )

    # ---------------------------------------------------------
    # Per KM Total Cost
    # ---------------------------------------------------------
    if total_drive_km:
        per_km_cost = (
            total_expenses / total_drive_km
        )
    else:
        per_km_cost = 0

    per_km_cost = round(
        per_km_cost,
        2
    )

    per_km_cost = max(
        per_km_cost,
        0
    )

    # ---------------------------------------------------------
    # Per KM Fuel
    # Total Fuel / Total Drive KM
    # ---------------------------------------------------------
    if total_drive_km:
        per_km_fuel = (
            total_fuel / total_drive_km
        )
    else:
        per_km_fuel = 0

    per_km_fuel = round(
        per_km_fuel,
        2
    )

    per_km_fuel = max(
        per_km_fuel,
        0
    )

    # ---------------------------------------------------------
    # Per KM Other Bill
    # Fuel ছাড়া অন্যান্য Expense / Total Drive KM
    # ---------------------------------------------------------
    if total_drive_km:
        per_km_other_bill = (
            total_other_bill / total_drive_km
        )
    else:
        per_km_other_bill = 0

    per_km_other_bill = round(
        per_km_other_bill,
        2
    )

    per_km_other_bill = max(
        per_km_other_bill,
        0
    )

    # ---------------------------------------------------------
    # Summary dictionary update
    # ---------------------------------------------------------
    total_summary.update({
        'total_fuel': total_fuel,
        'total_other_bill': total_other_bill,
        'total_expenses': total_expenses,
        'total_net': total_net,

        'total_driver_bill': total_driver_bill,

        'Per_km_cost': per_km_cost,
        'Per_km_driver_bill': per_km_driver_bill,
        'Per_km_fuel': per_km_fuel,
        'per_km_driver_bill': per_km_driver_bill,
        'per_km_other_bill': per_km_other_bill,

        'total_count': reports.count(),
    })

    # ---------------------------------------------------------
    # Context
    # ---------------------------------------------------------
    context = {
        'reports': reports,
        'total_summary': total_summary,

        'total_fuel': total_fuel,
        'total_other_bill': total_other_bill,
        'total_expenses': total_expenses,
        'total_driver_bill': total_driver_bill,

        'per_km_cost': per_km_cost,
        'per_km_driver_bill': per_km_driver_bill,
        'per_km_fuel': per_km_fuel,
        'per_km_other_bill': per_km_other_bill,

        'total_net': total_net,
    }

    return render(
        request,
        'account/car/report_list_info_search.html',
        context
    )



@login_required
def report_list(request):
    """
    ড্রাইভ রিপোর্টের লিস্ট দেখানোর ভিউ
    """

    # Get all reports
    reports = DailyDriveReport.objects.filter(
        com_id=request.user.profile.com_id,
        byear=request.user.profile.byear
    )

    # Initialize search form
    search_form = DailyDriveReportSearchForm(request.GET or None)

    # Apply filters
    if search_form.is_valid():
        cleaned_data = search_form.cleaned_data

        if cleaned_data.get('start_date'):
            reports = reports.filter(
                drive_day__gte=cleaned_data['start_date']
            )

        if cleaned_data.get('end_date'):
            reports = reports.filter(
                drive_day__lte=cleaned_data['end_date']
            )

        if cleaned_data.get('min_amount'):
            reports = reports.filter(
                deposited_amount__gte=cleaned_data['min_amount']
            )

        if cleaned_data.get('max_amount'):
            reports = reports.filter(
                deposited_amount__lte=cleaned_data['max_amount']
            )

    # Search by keyword
    search_query = request.GET.get('q', '').strip()

    if search_query:
        reports = reports.filter(
            Q(drive_day__icontains=search_query) |
            Q(driver_salary__icontains=search_query) |
            Q(deposited_amount__icontains=search_query)
        )

    # ---------------------------------------------------------
    # Per Report / Row Total Expense
    # ---------------------------------------------------------

    money_field = DecimalField(
        max_digits=18,
        decimal_places=2
    )

    reports = reports.annotate(
        row_total_expenses=ExpressionWrapper(
            Coalesce(
                F('fuel_LPG'),
                Value(0, output_field=money_field)
            )
            + Coalesce(
                F('fuel_petrol'),
                Value(0, output_field=money_field)
            )
            + Coalesce(
                F('motor_others'),
                Value(0, output_field=money_field)
            )
            + Coalesce(
                F('trol'),
                Value(0, output_field=money_field)
            )
            + Coalesce(
                F('tour_bill'),
                Value(0, output_field=money_field)
            )
            + Coalesce(
                F('daily_allowances'),
                Value(0, output_field=money_field)
            )
            + Coalesce(
                F('driver_salary'),
                Value(0, output_field=money_field)
            )
            + Coalesce(
                F('others'),
                Value(0, output_field=money_field)
            ),
            output_field=money_field
        )
    )

    # ---------------------------------------------------------
    # Per KM Cost for EACH REPORT
    # ---------------------------------------------------------

    reports = reports.annotate(
        row_per_km_cost=Case(
            When(
                drive_km__gt=0,
                then=ExpressionWrapper(
                    F('row_total_expenses') / F('drive_km'),
                    output_field=money_field
                )
            ),
            default=Value(0, output_field=money_field),
            output_field=money_field
        )
    )

    # Round Per KM Cost to 2 decimal
    reports = reports.annotate(
        row_per_km_cost=Round(
            'row_per_km_cost',
            2,
            output_field=money_field
        )
    )

    # Latest first
    reports = reports.order_by('-drive_day', '-id')

    month = request.GET.get('month', '').strip()

    # ---------------------------------------------------------
    # Calculate GRAND TOTAL
    # ---------------------------------------------------------

    total_summary = reports.aggregate(
        total_deposited=Sum('deposited_amount'),
        total_drive_km=Sum('drive_km'),
        total_fuel_lpg=Sum('fuel_LPG'),
        total_fuel_petrol=Sum('fuel_petrol'),
        total_motor_others=Sum('motor_others'),
        total_trol=Sum('trol'),
        total_tour_bill=Sum('tour_bill'),
        total_daily_allowances=Sum('daily_allowances'),
        total_driver_salary=Sum('driver_salary'),
        total_others=Sum('others'),
        total_count=Sum('id'),
    )

    # ---------------------------------------------------------
    # Total Fuel
    # ---------------------------------------------------------

    total_fuel = (
        (total_summary.get('total_fuel_lpg') or 0)
        + (total_summary.get('total_fuel_petrol') or 0) + (total_summary.get('total_motor_others') or 0)
    )

    # ---------------------------------------------------------
    # Total Others Bill
    # ---------------------------------------------------------
    
    total_others_bill = (
        (total_summary.get('total_trol') or 0)
        + (total_summary.get('total_others') or 0)

    )

    # ---------------------------------------------------------
    # Total Expenses
    # ---------------------------------------------------------

    total_expenses = (
        (total_summary.get('total_fuel_lpg') or 0)
        + (total_summary.get('total_fuel_petrol') or 0)
        + (total_summary.get('total_motor_others') or 0)
        + (total_summary.get('total_trol') or 0)
        + (total_summary.get('total_tour_bill') or 0)
        + (total_summary.get('total_daily_allowances') or 0)
        + (total_summary.get('total_driver_salary') or 0)
        + (total_summary.get('total_others') or 0)
    )

    # ---------------------------------------------------------
    # Total Net
    # ---------------------------------------------------------

    total_net = (
        (total_summary.get('total_deposited') or 0)
        - total_expenses
    )

    # ---------------------------------------------------------
    # GRAND TOTAL Per KM Cost
    # ---------------------------------------------------------

    total_drive_km = total_summary.get('total_drive_km') or 0

    if total_drive_km:
        per_km_cost = total_expenses / total_drive_km
    else:
        per_km_cost = 0

    per_km_cost = round(per_km_cost, 2)
    per_km_cost = max(per_km_cost, 0)

    # ---------------------------------------------------------
    # GRAND TOTAL others Per KM Cost
    # ---------------------------------------------------------
    if total_drive_km:
            per_km_others_cost = total_others_bill / total_drive_km
    else:
        per_km_others_cost = 0

    per_km_others_cost = round(per_km_others_cost, 2)
    per_km_others_cost = max(per_km_others_cost, 0)    
     
    # ---------------------------------------------------------
    # Update Summary
    # ---------------------------------------------------------

    total_summary['total_fuel'] = total_fuel
    total_summary['total_expenses'] = total_expenses
    total_summary['total_net'] = total_net

    # This is GRAND TOTAL per KM
    total_summary['per_km_cost'] = per_km_cost
    total_summary['per_km_others_cost'] = per_km_others_cost
    total_summary['total_count'] = reports.count()

    # ---------------------------------------------------------
    # Pagination
    # ---------------------------------------------------------

    page = request.GET.get('page', 1)

    paginator = Paginator(reports, 20)

    try:
        reports = paginator.page(page)
    except PageNotAnInteger:
        reports = paginator.page(1)
    except EmptyPage:
        reports = paginator.page(paginator.num_pages)

    # ---------------------------------------------------------
    # Context
    # ---------------------------------------------------------

    context = {
        'reports': reports,
        'search_form': search_form,
        'search_query': search_query,
        'total_summary': total_summary,
        'paginator': paginator,
        'page': page,
        'month': month,
        'today': timezone.now().date(),
    }

    return render(
        request,
        'account/car/report_list.html',
        context
    )


@login_required
def report_create(request):
    """নতুন ড্রাইভ রিপোর্ট তৈরি করার ভিউ"""
    if request.method == 'POST':
        form = DailyDriveReportForm(request.POST)
        if form.is_valid():
            report = form.save(commit=False)  # ← commit=False যোগ করুন
            
            # ইউজারের প্রোফাইল থেকে ডেটা নিন
            user_profile = request.user.profile
            report.com_id = user_profile.com_id
            report.byear = user_profile.byear
            report.entry_by = user_profile
            
            report.save()  # ← এখন সেভ করুন
            
            messages.success(request, f'✅ ড্রাইভ রিপোর্ট সফলভাবে তৈরি হয়েছে!')
            return redirect('account:report_list')
        else:
            messages.error(request, '❌ ফর্মটি সঠিকভাবে পূরণ করুন।')
    else:
        form = DailyDriveReportForm(initial={'drive_day': timezone.now().date()})
    
    context = {
        'form': form,
        'title': 'নতুন ড্রাইভ রিপোর্ট তৈরি',
        'button_text': 'সংরক্ষণ করুন',
        'nav_active': 'car_report',
    }
    
    return render(request, 'account/car/report_form.html', context)
    

@login_required
def report_update(request, pk):
    """ড্রাইভ রিপোর্ট আপডেট করার ভিউ"""
    report = get_object_or_404(DailyDriveReport, pk=pk)
    
    if request.method == 'POST':
        form = DailyDriveReportForm(request.POST, instance=report)
        if form.is_valid():
            updated_report = form.save(commit=False)
            # com_id, byear, entry_by আপডেট করবেন না (এগুলো অপরিবর্তিত থাকবে)
            updated_report.save()
            messages.success(request, f'✅ ড্রাইভ রিপোর্ট সফলভাবে আপডেট হয়েছে!')
            return redirect('account:report_list')
        else:
            messages.error(request, '❌ ফর্মটি সঠিকভাবে পূরণ করুন।')
    else:
        form = DailyDriveReportForm(instance=report)
    
    context = {
        'form': form,
        'report': report,
        'title': 'ড্রাইভ রিপোর্ট সম্পাদনা',
        'button_text': 'আপডেট করুন',
    }
    return render(request, 'account/car/report_form.html', context)


@login_required
def report_delete(request, pk):
    """
    ড্রাইভ রিপোর্ট ডিলিট করার ভিউ
    """
    report = get_object_or_404(DailyDriveReport, pk=pk)
    
    if request.method == 'POST':
        drive_day = report.drive_day
        report.delete()
        messages.success(request, f'✅ ড্রাইভ রিপোর্ট ডিলিট করা হয়েছে! তারিখ: {drive_day}')
        return redirect('account:report_list')
    
    context = {
        'report': report,
        'title': 'ড্রাইভ রিপোর্ট ডিলিট করুন',
    }
    return render(request, 'account/car/report_confirm_delete.html', context)


# account/views.py
@login_required
def report_detail(request, pk):
    """ড্রাইভ রিপোর্টের বিস্তারিত দেখানোর ভিউ"""
    report = get_object_or_404(DailyDriveReport, pk=pk)
    
    total_fuel = report.fuel_LPG + report.fuel_petrol
    total_expenses = (
        report.fuel_LPG + report.fuel_petrol + report.motor_others +
        report.trol + report.tour_bill + report.daily_allowances + report.driver_salary +
        report.others
    )
    net_amount = report.deposited_amount - total_expenses
    
    # Calculate estimated fuel cost
    estimated_fuel = (report.fuel_LPG / 80 + report.fuel_petrol / 130)
    estimated_fuel_cost = total_fuel
    
    context = {
        'report': report,
        'total_fuel': total_fuel,
        'total_expenses': total_expenses,
        'net_amount': net_amount,
        'estimated_fuel': estimated_fuel,
        'estimated_fuel_cost': estimated_fuel_cost,  # Add this
        'nav_active': 'car_report',
    }
    return render(request, 'account/car/report_detail.html', context)


@login_required
def report_bulk_upload(request):
    """এক্সেল/সিএসভি ফাইলের মাধ্যমে বাল্ক আপলোড ভিউ"""
    if request.method == 'POST':
        form = DailyDriveReportBulkUploadForm(request.POST, request.FILES)
        if form.is_valid():
            file = request.FILES['file']
            
            try:
                if file.name.endswith('.csv'):
                    data = process_csv_file(file)
                else:
                    data = process_excel_file(file)
                
                reports_to_create = []
                success_count = 0
                error_rows = []
                
                # ইউজার প্রোফাইল ডেটা একবার নিন
                user_profile = request.user.profile
                
                for index, row in enumerate(data, start=2):
                    try:
                        report = DailyDriveReport(
                            drive_day=row.get('drive_day'),
                            deposited_amount=row.get('deposited_amount', 0),
                            drive_km=row.get('drive_km', 0),
                            fuel_LPG=row.get('fuel_LPG', 0),
                            fuel_petrol=row.get('fuel_petrol', 0),
                            motor_others=row.get('motor_others', 0),
                            trol=row.get('trol', 0),
                            tour_bill=row.get('tour_bill', 0),
                            daily_allowances=row.get('daily_allowances', 0),
                            driver_salary=row.get('driver_salary', 0),
                            others=row.get('others', 0),
                            byear=user_profile.byear,  # ← যোগ করুন
                            entry_by=user_profile,       # ← যোগ করুন
                            com_id=user_profile.com_id   # ← যোগ করুন
                        )
                        reports_to_create.append(report)
                        success_count += 1
                    except Exception as e:
                        error_rows.append({
                            'row': index,
                            'error': str(e)
                        })
                
                if reports_to_create:
                    DailyDriveReport.objects.bulk_create(reports_to_create)
                
                messages.success(
                    request,
                    f'✅ {success_count} টি রিপোর্ট সফলভাবে আপলোড হয়েছে!'
                )
                
                if error_rows:
                    messages.warning(
                        request,
                        f'⚠️ {len(error_rows)} টি রোডে ত্রুটি পাওয়া গেছে।'
                    )
                
                return redirect('account:report_list')  # ← URL ঠিক করুন
                
            except Exception as e:
                messages.error(request, f'❌ ফাইল প্রক্রিয়াকরণে ত্রুটি: {str(e)}')
    else:
        form = DailyDriveReportBulkUploadForm()
    
    context = {
        'form': form,
        'title': 'বাল্ক আপলোড',
        'button_text': 'আপলোড করুন',
    }
    return render(request, 'account/car/report_bulk_upload.html', context)


def process_csv_file(file):
    """
    CSV ফাইল প্রক্রিয়াকরণ
    """
    import csv
    import io
    
    data = []
    file_content = file.read().decode('utf-8')
    csv_file = io.StringIO(file_content)
    csv_reader = csv.DictReader(csv_file)
    
    for row in csv_reader:
        processed_row = {}
        for key, value in row.items():
            # Clean and convert data
            key_clean = key.strip().lower().replace(' ', '_')
            if value:
                try:
                    if key_clean in ['drive_day']:
                        processed_row[key_clean] = datetime.strptime(value.strip(), '%Y-%m-%d').date()
                    elif key_clean in ['deposited_amount', 'drive_km', 'fuel_LPG', 'fuel_petrol',
                                      'motor_others', 'trol', 'tour_bill', 'daily_allowances', 'driver_salary', 'others']:
                        processed_row[key_clean] = Decimal(str(value).strip()) if value else Decimal('0')
                except Exception:
                    processed_row[key_clean] = None
        data.append(processed_row)
    
    return data


def process_excel_file(file):
    """
    Excel ফাইল প্রক্রিয়াকরণ
    """
    import openpyxl
    
    wb = openpyxl.load_workbook(file, data_only=True)
    ws = wb.active
    
    # Get headers from first row
    headers = [cell.value for cell in ws[1]]
    data = []
    
    for row in ws.iter_rows(min_row=2, values_only=True):
        if all(cell is None for cell in row):
            continue
        
        row_data = {}
        for idx, value in enumerate(row):
            if idx < len(headers):
                key = headers[idx].lower().replace(' ', '_') if headers[idx] else f'col_{idx}'
                if key in ['drive_day']:
                    row_data[key] = value.date() if hasattr(value, 'date') else value
                else:
                    row_data[key] = Decimal(str(value)) if value not in [None, ''] else Decimal('0')
        data.append(row_data)
    
    return data


@login_required
def report_export_csv(request):
    """
    CSV ফাইলে রিপোর্ট এক্সপোর্ট
    """
    reports = DailyDriveReport.objects.all().order_by('-drive_day')
    
    # Apply filters if any
    search_form = DailyDriveReportSearchForm(request.GET or None)
    if search_form.is_valid():
        cleaned_data = search_form.cleaned_data
        if cleaned_data.get('start_date'):
            reports = reports.filter(drive_day__gte=cleaned_data['start_date'])
        if cleaned_data.get('end_date'):
            reports = reports.filter(drive_day__lte=cleaned_data['end_date'])
    
    # Create response
    response = HttpResponse(content_type='text/csv')
    response['Content-Disposition'] = f'attachment; filename="drive_reports_{datetime.now().strftime("%Y%m%d")}.csv"'
    
    writer = csv.writer(response)
    writer.writerow([
        'ID', 'ড্রাইভের দিন', 'জমা করা অর্থ', 'ড্রাইভ কিমি',
        'এলপিজি', 'পেট্রোল', 'মোটর অন্যান্য', 'ট্রল', 'ভ্রমণ বিল',
        'দৈনিক ভাতা', 'চালকের বেতন', 'অন্যান্য'
    ])
    
    for report in reports:
        writer.writerow([
            report.id,
            report.drive_day,
            report.deposited_amount,
            report.drive_km,
            report.fuel_LPG,
            report.fuel_petrol,
            report.motor_others,
            report.trol,
            report.tour_bill,
            report.daily_allowances,
            report.driver_salary,
            report.others,
        ])
    
    return response


@login_required
def report_export_excel(request):
    """
    Excel ফাইলে রিপোর্ট এক্সপোর্ট
    """
    from openpyxl import Workbook
    from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
    from openpyxl.utils import get_column_letter
    import io
    
    reports = DailyDriveReport.objects.all().order_by('-drive_day')
    
    # Apply filters
    search_form = DailyDriveReportSearchForm(request.GET or None)
    if search_form.is_valid():
        cleaned_data = search_form.cleaned_data
        if cleaned_data.get('start_date'):
            reports = reports.filter(drive_day__gte=cleaned_data['start_date'])
        if cleaned_data.get('end_date'):
            reports = reports.filter(drive_day__lte=cleaned_data['end_date'])
    
    wb = Workbook()
    ws = wb.active
    ws.title = 'ড্রাইভ রিপোর্ট'
    
    # Define styles
    header_font = Font(bold=True, color='FFFFFF')
    header_fill = PatternFill(start_color='2C3E50', end_color='2C3E50', fill_type='solid')
    header_alignment = Alignment(horizontal='center', vertical='center')
    border = Border(
        left=Side(style='thin'),
        right=Side(style='thin'),
        top=Side(style='thin'),
        bottom=Side(style='thin')
    )
    
    # Headers
    headers = [
        'SL', 'ড্রাইভের দিন', 'জমা করা অর্থ', 'ড্রাইভ কিমি',
        'এলপিজি', 'পেট্রোল', 'মোটর অন্যান্য', 'ট্রল', 'ভ্রমণ বিল',
        'দৈনিক ভাতা', 'চালকের বেতন', 'অন্যান্য'
    ]
    
    for col, header in enumerate(headers, 1):
        cell = ws.cell(row=1, column=col, value=header)
        cell.font = header_font
        cell.fill = header_fill
        cell.alignment = header_alignment
        cell.border = border
    
    # Data rows
    for row_num, report in enumerate(reports, 2):
        ws.cell(row=row_num, column=1, value=row_num - 1)
        ws.cell(row=row_num, column=2, value=report.drive_day)
        ws.cell(row=row_num, column=3, value=float(report.deposited_amount))
        ws.cell(row=row_num, column=4, value=float(report.drive_km))
        ws.cell(row=row_num, column=5, value=float(report.fuel_LPG))
        ws.cell(row=row_num, column=6, value=float(report.fuel_petrol))
        ws.cell(row=row_num, column=7, value=float(report.motor_others))
        ws.cell(row=row_num, column=8, value=float(report.trol))
        ws.cell(row=row_num, column=9, value=float(report.tour_bill))
        ws.cell(row=row_num, column=10, value=float(report.daily_allowances))
        ws.cell(row=row_num, column=11, value=float(report.driver_salary))
        ws.cell(row=row_num, column=12, value=float(report.others))
        
        # Apply border and alignment to all cells in the row
        for col in range(1, 13):
            cell = ws.cell(row=row_num, column=col)
            cell.border = border
            cell.alignment = Alignment(horizontal='center', vertical='center')
    
    # Auto-adjust column width
    for col in range(1, 13):
        column_letter = get_column_letter(col)
        ws.column_dimensions[column_letter].width = 15
        
        # Special width for date column
        if col == 2:
            ws.column_dimensions[column_letter].width = 18
    
    # Create response
    response = HttpResponse(content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
    response['Content-Disposition'] = f'attachment; filename="drive_reports_{datetime.now().strftime("%Y%m%d")}.xlsx"'
    
    wb.save(response)
    return response


@login_required
def report_chart_data(request):
    """
    চার্টের জন্য ডেটা প্রদান
    """
    from django.db.models import Sum
    
    # Get last 30 days data
    end_date = timezone.now().date()
    start_date = end_date - timezone.timedelta(days=30)
    
    reports = DailyDriveReport.objects.filter(
        drive_day__gte=start_date,
        drive_day__lte=end_date
    ).order_by('drive_day')
    
    chart_data = {
        'dates': [],
        'deposited': [],
        'expenses': [],
        'net': [],
        'fuel_lpg': [],
        'fuel_petrol': [],
        'driver_salary': [],
    }
    
    for report in reports:
        chart_data['dates'].append(report.drive_day.strftime('%Y-%m-%d'))
        chart_data['deposited'].append(float(report.deposited_amount))
        
        total_expenses = (
            report.fuel_LPG + report.fuel_petrol + report.motor_others +
            report.trol + report.tour_bill + report.daily_allowances + report.driver_salary +
            report.others
        )
        chart_data['expenses'].append(float(total_expenses))
        chart_data['net'].append(float(report.deposited_amount - total_expenses))
        chart_data['fuel_lpg'].append(float(report.fuel_LPG))
        chart_data['fuel_petrol'].append(float(report.fuel_petrol))
        chart_data['driver_salary'].append(float(report.driver_salary))
    
    return JsonResponse(chart_data)

# reports/views.py
from django.http import HttpResponse
import csv
import openpyxl
from openpyxl.styles import Font, PatternFill, Alignment
from io import BytesIO


def download_template_csv(request):
    """সিএসভি টেমপ্লেট ডাউনলোড"""
    response = HttpResponse(content_type='text/csv')
    response['Content-Disposition'] = 'attachment; filename="report_template.csv"'
    
    writer = csv.writer(response)
    
    # Headers
    headers = [
        'drive_day', 'deposited_amount', 'drive_km', 'fuel_LPG', 'fuel_petrol',
        'motor_others', 'trol', 'tour_bill', 'daily_allowances', 'driver_salary', 'others'
    ]
    writer.writerow(headers)
    
    # Sample data
    sample_data = [
        '2026-09-01', '5000.00', '150.50', '20.00', '30.00',
        '1000.00', '500.00', '1000.00', '200.00', '1500.00', '300.00'
    ]
    writer.writerow(sample_data)
    
    return response


def download_template_excel(request):
    """এক্সেল টেমপ্লেট ডাউনলোড"""
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = 'রিপোর্ট টেমপ্লেট'
    
    # Headers
    headers = [
        'drive_day', 'deposited_amount', 'drive_km', 'fuel_LPG', 'fuel_petrol',
        'motor_others', 'trol', 'tour_bill', 'daily_allowances', 'driver_salary', 'others'
    ]
    
    # Style headers
    header_font = Font(bold=True, color='FFFFFF')
    header_fill = PatternFill(start_color='2C3E50', end_color='2C3E50', fill_type='solid')
    
    for col, header in enumerate(headers, 1):
        cell = ws.cell(row=1, column=col, value=header)
        cell.font = header_font
        cell.fill = header_fill
        cell.alignment = Alignment(horizontal='center')
    
    # Sample data
    sample_data = [
        '2026-09-01', 5000.00, 150.50, 20.00, 30.00,
        1000.00, 500.00, 1000.00, 200.00, 1500.00, 300.00
    ]
    
    for col, value in enumerate(sample_data, 1):
        ws.cell(row=2, column=col, value=value)
    
    # Auto-adjust column width
    for col in range(1, 13):
        ws.column_dimensions[chr(64 + col)].width = 18
    
    # Save to response
    response = HttpResponse(content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
    response['Content-Disposition'] = 'attachment; filename="report_template.xlsx"'
    
    wb.save(response)
    return response

# account/views.py
from django.http import HttpResponse
from reportlab.lib.pagesizes import letter
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib import colors
from reportlab.lib.units import inch
import io


@login_required
def report_pdf(request, pk):
    """পিডিএফ ডাউনলোড"""
    report = get_object_or_404(DailyDriveReport, pk=pk)
    
    total_fuel = report.fuel_LPG + report.fuel_petrol
    total_expenses = (
        report.fuel_LPG + report.fuel_petrol + report.motor_others +
        report.trol + report.tour_bill + report.daily_allowances + report.driver_salary +
        report.others
    )
    net_amount = report.deposited_amount - total_expenses
    
    # Create PDF
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=letter)
    styles = getSampleStyleSheet()
    
    # Custom styles
    title_style = ParagraphStyle(
        'CustomTitle',
        parent=styles['Title'],
        fontSize=24,
        textColor=colors.HexColor('#2C3E50'),
        spaceAfter=30,
        alignment=1  # Center
    )
    
    heading_style = ParagraphStyle(
        'CustomHeading',
        parent=styles['Heading2'],
        fontSize=14,
        textColor=colors.HexColor('#667eea'),
        spaceAfter=12,
        spaceBefore=20
    )
    
    elements = []
    
    # Title
    elements.append(Paragraph(f"ড্রাইভ রিপোর্ট - {report.drive_day}", title_style))
    elements.append(Spacer(1, 12))
    
    # Report data table
    data = [
        ['বিবরণ', 'পরিমাণ'],
        ['তারিখ', str(report.drive_day)],
        ['জমা করা অর্থ', f"৳{report.deposited_amount:.2f}"],
        ['ড্রাইভ কিলোমিটার', f"{report.drive_km:.2f} কিমি"],
        ['এলপিজি জ্বালানি', f"{report.fuel_LPG:.2f} লিটার"],
        ['পেট্রোল জ্বালানি', f"{report.fuel_petrol:.2f} লিটার"],
        ['মোটর অন্যান্য খরচ', f"৳{report.motor_others:.2f}"],
        ['ট্যুর খরচ', f"৳{report.trol:.2f}"],
        ['ভ্রমণ বিল', f"৳{report.tour_bill:.2f}"],
        ['দৈনিক ভাতা', f"৳{report.daily_allowances:.2f}"],
        ['চালকের বেতন', f"৳{report.driver_salary:.2f}"],
        ['অন্যান্য খরচ', f"৳{report.others:.2f}"],
        ['মোট খরচ', f"৳{total_expenses:.2f}"],
        ['নেট পরিমাণ', f"৳{net_amount:.2f}"],
    ]
    
    table = Table(data, colWidths=[2.5*inch, 2.5*inch])
    table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#667eea')),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
        ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, 0), 12),
        ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
        ('BACKGROUND', (0, 1), (-1, -2), colors.beige),
        ('BACKGROUND', (0, -1), (-1, -1), colors.HexColor('#ff6b6b')),
        ('TEXTCOLOR', (0, -1), (-1, -1), colors.whitesmoke),
        ('GRID', (0, 0), (-1, -1), 1, colors.black),
        ('FONTSIZE', (0, 1), (-1, -1), 10),
        ('TOPPADDING', (0, 0), (-1, -1), 6),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 6),
    ]))
    
    elements.append(table)
    
    # Build PDF
    doc.build(elements)
    buffer.seek(0)
    
    response = HttpResponse(buffer, content_type='application/pdf')
    response['Content-Disposition'] = f'attachment; filename="report_{report.drive_day}.pdf"'
    return response