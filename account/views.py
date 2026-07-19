from datetime import date, datetime
from multiprocessing import context
import profile
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.db.models import Max
from django.contrib.auth.models import User

from account.models import (
    Category, BlockName, Byear, Employee_Info,
     Head, UserProfile, Landlord
)
from account.forms import (
    CustomRegisterForm, HeadForm, UserProfileForm, CategoryForm,
    BlockNameForm, ByearForm, EmployeeInfoForm,
    LandlordForm,BasicExpanseOfficeForm
)


from django.contrib.admin.views.decorators import staff_member_required
from django.apps import apps
from django.shortcuts import render, redirect
from django.contrib import messages
from django.conf import settings
from django.db import connection
import os
from django.core import serializers


# gimine 
# import google.generativeai as genai

from django.conf import settings
from django.shortcuts import render

from investment.models import Expense
from product.models import ProductBill
from seed_growers.models import CgBill
from seedbuyer.models import SBCBill
from .models import  MRR, BasicExpanseOffice, ComProductDelivery, CommonExpense, HVariety, Knowledge



from django.shortcuts import render
from django.db.models import Sum
from decimal import Decimal

def main_dashboard(request):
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
    
    # Convert None to Decimal
    total_sbb_credit = total_seedbuyerbill['total_credit'] or Decimal('0.00')
    total_sbb_debt = total_seedbuyerbill['total_debt'] or Decimal('0.00')    
    total_expense = total_common_expense['total_amount'] or Decimal('0.00')
    total_cgb_debt = total_growerbill['total_credit'] or Decimal('0.00')
    total_cgb_credit = total_growerbill['total_debt'] or Decimal('0.00')
    total_product_debt = total_ProductBill['total_debt'] or Decimal('0.00')
    total_product_credit = total_ProductBill['total_credit'] or Decimal('0.00')
    
    total_income = total_cgb_credit + total_sbb_credit + total_product_credit or Decimal('0.00')
    total_expenses = total_expense + total_sbb_debt + total_cgb_debt +total_product_debt or Decimal('0.00')
    
    net_profit= Decimal('0.00')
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
        'total_product_due':  total_product_credit - total_product_debt,
        
        'total_income': total_income,
        'total_expenses': total_expenses,
        'total_dues': total_income - total_expenses,
        'net_profit': net_profit,
    }

    return render(request, 'account/dashboard/main_dashboard.html', context)

# Create client
# genai.configure(api_key=settings.GEMINI_API_KEY)
# model = genai.GenerativeModel("gemini-1.5-flash")


# def ask_question(request):
#     question = request.GET.get("q")
#     answer = None
#     source = None

#     if question:
#         clean_q = question.strip().lower()

#         # 1️⃣ Database check
#         data = Knowledge.objects.filter(
#             question__iexact=clean_q
#         ).first()

#         if data:
#             answer = data.answer
#             source = "Database"
#         else:
#             try:
#                 # 2️⃣ Gemini AI
#                 response = model.generate_content(
#                     f"প্রশ্নটি সহজ বাংলায় উত্তর দাও:\n{question}"
#                 )

#                 answer = response.text.strip()
#                 source = "Gemini AI"

#                 # 3️⃣ Auto save
#                 Knowledge.objects.create(
#                     question=clean_q,
#                     answer=answer,
#                     source="AI"
#                 )

#             except Exception as e:
#                 answer = "এই মুহূর্তে উত্তর দেওয়া যাচ্ছে না।"
#                 source = "Error"
#                 print("Gemini Error:", e)

#     return render(request, "account/ask_question.html", {
#         "question": question,
#         "answer": answer,
#         "source": source
#     })



    


#========================
# Birth day Employees
#========================
from common.utils import birth_day

def emp_birthday(request):
    birthdays = birth_day()
     # Debug: check count in console
    print("Today's Birthday Count:", birthdays.count())
    return render(request,'account/person/today_emp_birthday.html',{
                  'birthdays' : birthdays
    }
    )
    

# -------------------------------
# RESET AUTO-INCREMENT FIXED
# -------------------------------
def reset_auto_increment(table_name, model):
    vendor = connection.vendor

    with connection.cursor() as cursor:

        if vendor == 'mysql':
            cursor.execute(f"ALTER TABLE `{table_name}` AUTO_INCREMENT = 1;")

        elif vendor == 'sqlite':
            cursor.execute(f"DELETE FROM sqlite_sequence WHERE name='{table_name}';")

        elif vendor == 'postgresql':
            # Dynamic sequence name based on primary key field
            pk_field = model._meta.pk.name
            seq_name = f"{table_name}_{pk_field}_seq"
            cursor.execute(f"ALTER SEQUENCE {seq_name} RESTART WITH 1;")



# -------------------------------
# AUTO BACKUP FUNCTION
# -------------------------------
def backup_table(model):
    table_name = model._meta.db_table

    # Correct project root dir
    BASE_DIR = settings.BASE_DIR

    backup_dir = os.path.join(BASE_DIR, 'backups')
    os.makedirs(backup_dir, exist_ok=True)

    backup_file = os.path.join(backup_dir, f"{table_name}.json")

    data = serializers.serialize("json", model.objects.all())

    with open(backup_file, "w", encoding="utf-8") as f:
        f.write(data)

    return backup_file



# -------------------------------
# DANGEROUS TOOLS PAGE
# -------------------------------
@staff_member_required
def dangerous_tools(request):

    app_models = apps.get_app_config('account').get_models()
    model_names = [model.__name__ for model in app_models]

    if request.method == 'POST':

        input_pin = request.POST.get("pin")
        model_name = request.POST.get("model_name")

        # PIN CHECK
        if input_pin != str(settings.DANGEROUS_TOOLS_PIN):
            messages.error(request, "❌ Wrong PIN! Action blocked.")
            return redirect('account:dangerous_tools')

        Model = apps.get_model('account', model_name)

        # AUTO BACKUP
        backup_file = backup_table(Model)

        # DELETE ALL
        deleted_count, _ = Model.objects.all().delete()

        # RESET PK
        reset_auto_increment(Model._meta.db_table, Model)

        messages.warning(
            request,
            f"⚠️ Deleted {deleted_count} rows from {model_name}. Backup saved at: {backup_file}"
        )

        return redirect('account:dangerous_tools')

    return render(request, 'account/dangerous_tools.html', {
        'model_list': model_names
    })

from django.shortcuts import render
from django.contrib.auth.decorators import login_required
from django.db.models import Sum
from django.contrib import messages
from django.views.decorators.cache import cache_page
from django.conf import settings
from django.core.cache import cache
from django.db.models.functions import Coalesce
from datetime import datetime

from .models import Company, Employee_Info, UserProfile
from myapp.models import Budget
from seed_growers.models import CgBill
from seedbuyer.models import SBCBill
from django.shortcuts import render
from django.db.models import Sum
from decimal import Decimal
from django.contrib import messages
from django.contrib.auth.decorators import login_required


@login_required(login_url='account:user_login')


def dashboard(request):
    """
    Main dashboard view showing overview statistics and charts
    """    

    # Get or create user profile
    user_profile, created = UserProfile.objects.get_or_create(user=request.user)
    
    # --- CG Bill Totals ---
    cg_agg = CgBill.objects.aggregate(
        total_debt=Sum('debt_bill'),
        total_credit=Sum('credit_bill')
    )
    total_CG_bill_debt = cg_agg['total_debt'] or Decimal('0.00')
    total_CG_bill_credit = cg_agg['total_credit'] or Decimal('0.00')
    
    total_CG_bill_credit_percent = ( 0 if total_CG_bill_debt == 0
    else (total_CG_bill_credit / total_CG_bill_debt) * 100 )
    
    total_CG_bill_due = total_CG_bill_debt - total_CG_bill_credit

    # --- SBC Bill Totals ---
    sbc_agg = SBCBill.objects.aggregate(
        total_debt=Sum('debt_bill'),
        total_credit=Sum('credit_bill')
    )
    total_SBC_bill_debt = sbc_agg['total_debt'] or Decimal('0.00')
    total_SBC_bill_credit = sbc_agg['total_credit'] or Decimal('0.00')
    
    total_SBC_bill_credit_percent = ( 0 if total_SBC_bill_debt == 0
    else (total_SBC_bill_credit / total_SBC_bill_debt) * 100 )
    
    total_SBC_bill_due = total_SBC_bill_debt - total_SBC_bill_credit
    
    # rest in hand cash
    total_rest_amount =  total_SBC_bill_debt - total_CG_bill_debt


    # --- Budget, Company, Employee Stats ---
    total_budget = Budget.objects.aggregate(total=Sum('amount'))['total'] or Decimal('0.00')
    total_company = Company.objects.count()    
    total_employee = Employee_Info.objects.count()

    # --- Context ---
    context = {
        'user_profile': user_profile,

        'total_budget': total_budget,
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
        
        'total_rest_amount' : total_rest_amount,

        'monthly_data': get_monthly_summary(),
        'recent_companies': Company.objects.order_by('-cname')[:5],
        'recent_employees': Employee_Info.objects.order_by('-em_Name')[:5],

        'page_title': 'Dashboard',
        'dashboard_active': True,
    }

    return render(request, 'account/dashboard/dashboard.html', context)

def get_monthly_summary():
    """
    Temporary chart data
    Replace with real aggregation later
    """
    return {
        'labels': ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul'],
        'companies_data': [12, 19, 15, 25, 22, 30, 40],
        'employees_data': [10, 15, 13, 20, 18, 25, 35],
        'budget_data': [10000, 12000, 15000, 18000, 20000, 22000, 25000],
    }

@cache_page(300 if not settings.DEBUG else 0)
def public_dashboard(request):
    """
    Public dashboard (no login)
    """

    # Visitor counter
    visitor_count = cache.get('visitor_count', 0) + 1
    cache.set('visitor_count', visitor_count, 60 * 60 * 24)

    context = {
        'total_company': Company.objects.filter(is_public=True).count(),
        'total_employee': Employee_Info.objects.filter(
            company__is_public=True
        ).count(),

        'visitor_count': visitor_count,
        'current_year': datetime.now().year,
        'is_public': True,
        'page_title': 'Public Dashboard',
    }

    return render(request, 'account/dashboard/dashboard_public.html', context)



# Optional: AJAX endpoint for dashboard data
from django.http import JsonResponse
from django.views.decorators.http import require_GET

@require_GET

def dashboard_data_api(request):
    """
    API endpoint for AJAX dashboard data updates
    """
    try:
        data = {
            'total_budget': float(Budget.objects.aggregate(total=Sum('amount'))['total'] or 0),
            'total_company': Company.objects.count(),
            'total_employee': Employee_Info.objects.count(),
            'monthly_summary': get_monthly_summary(),
            'status': 'success'
        }
        return JsonResponse(data)
    except Exception as e:
        return JsonResponse({'status': 'error', 'message': str(e)}, status=500)
    
 #===============================================
 # manager_home for manager page access control
 #==============================================
from django.contrib.auth.decorators import login_required
from django.http import HttpResponseForbidden
from django.shortcuts import render

@login_required
def manager_home(request):

    profile = getattr(request.user, 'profile', None)

    if not profile or profile.app_page != 'manager_home':
        return HttpResponseForbidden("Access Denied")

    return render(
        request,
        'account/manager_home.html',
        {'profile': profile}
    )
#=====================
# Person list & search
#=====================
from django.shortcuts import render
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db.models import Q
from django.http import JsonResponse
from django.template.loader import render_to_string

from .models import Landlord, Category

@login_required
def person_list(request):
    user_profile = request.user.profile
    user_com_id=user_profile.com_id

    q = request.GET.get('q', '').strip()
    category_id = request.GET.get('category', '')
    page_number = request.GET.get('page')

    landlords = Landlord.objects.filter(com_id=user_com_id).select_related('category')

    # 🔎 Search
    if q:
        landlords = landlords.filter(
            Q(LLordID__icontains=q) |
            Q(LName__icontains=q) |
            Q(LMobile__icontains=q) |
            Q(category__catagory__icontains=q)
        )

    # 🔽 Category filter (FIXED)
    if category_id:
        landlords = landlords.filter(
            category__catagory_id=category_id
        )

    paginator = Paginator(landlords.order_by('LName'), 10)
    page_obj = paginator.get_page(page_number)

    context = {
        'page_obj': page_obj,
        'categories': Category.objects.all(),
        'query': q,
        'selected_category': category_id,
    }

    if request.headers.get('x-requested-with') == 'XMLHttpRequest':
        html = render_to_string(
            'account/landlord/person_table.html',
            context,
            request=request
        )
        return JsonResponse({'html': html})

    return render(
        request,
        'account/landlord/person_list.html',
        context
    )

@login_required
def person_edit(request, LLordID):
    user_profile = getattr(request.user, 'profile', None)
    if not user_profile:
        messages.error(request, "User profile not found.")
        return redirect('account:person_list')

    profile_com_id = user_profile.com_id
    landlord = get_object_or_404(Landlord, LLordID=LLordID)

    if request.method == 'POST':
        form = LandlordForm(request.POST, instance=landlord)
        if form.is_valid():
            # Save instance but don't commit yet
            instance = form.save(commit=False)
            # Assign company ID to prevent IntegrityError
            instance.com_id = profile_com_id
            instance.save()

            messages.success(request, 'Landlord updated successfully!')
            return redirect('account:person_list')
        else:
            messages.error(request, 'Please correct the errors below.')

    else:
        form = LandlordForm(instance=landlord)

    return render(request, 'account/landlord/person_edit.html', {
        'form': form,
        'landlord': landlord,
    })
    
    




# -----------------------
# Registration & Login
# -----------------------
def register(request):
    if request.method == 'POST':
        form = CustomRegisterForm(request.POST, request.FILES)
        if form.is_valid():
            user = form.save()
            profile = UserProfile.objects.get(user=user)
            profile.save()
            messages.success(request, "Account created successfully! Please login.")
            return redirect('account:user_login')
    else:
        form = CustomRegisterForm()
    return render(request, 'account/register.html', {'form': form})

# def user_login(request):
#     if request.method == 'POST':
#         username = request.POST.get('username')
#         password = request.POST.get('password')
#         user = authenticate(request, username=username, password=password)
#         if user:
#             login(request, user)
#             messages.success(request, f"Welcome {user.username}!")
#             return redirect('account:dashboard')
#             # return redirect('account:common_dashboard')
#         else:
#             messages.error(request, "Invalid username or password")
#     return render(request, 'account/login.html')

# def common_dashboard(request):
#     profile = getattr(request.user, 'profile', None)
#     return render(request, 'account/common.html', {'profile': profile})

from django.contrib.auth import authenticate, login
from django.contrib import messages
from django.shortcuts import render, redirect

def user_login(request):
    if request.method == 'POST':
        username = request.POST.get('username')
        password = request.POST.get('password')

        user = authenticate(request, username=username, password=password)

        if user:
            login(request, user)
            messages.success(request, f"Welcome {user.username}!")

            profile = getattr(user, 'profile', None)

            # 🧠 ROLE + APP PAGE LOGIC
            if profile:

                # 1. ROLE BASED CONTROL (optional safety layer)
                if profile.role == 'admin':
                    return redirect('account:dashboard')

                elif profile.role == 'manager':
                    return redirect('account:manager_home')

                #elif profile.role == 'sales':
                #    return redirect('account:sales_home')

                # 2. DATABASE CONTROLLED PAGE (fallback dynamic)
                if profile.app_page:
                    return redirect(f"account:{profile.app_page}")

            # default fallback
            return redirect('account:dashboard')

        else:
            messages.error(request, "Invalid username or password")

    return render(request, 'account/login.html')


@login_required
def user_logout(request):
    logout(request)
    messages.success(request, "Logged out successfully!")
    return redirect('account:user_login')
#=================
# Password Change
#=================
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import PasswordChangeForm
from django.contrib.auth import update_session_auth_hash
from django.shortcuts import render, redirect
from django.contrib import messages

@login_required
def change_password(request):
    if request.method == 'POST':
        form = PasswordChangeForm(request.user, request.POST)
        if form.is_valid():
            user = form.save()
            update_session_auth_hash(request, user)  # session logout হওয়া আটকায়
            messages.success(request, 'Password successfully changed!')
            return redirect('account:userprofile_list')  # নিজের dashboard url দিন
    else:
        form = PasswordChangeForm(request.user)

    return render(request, 'account/change_password.html', {'form': form})


#==================
# Email Change
#=================
@login_required
def change_email(request):
    if request.method == 'POST':
        new_email = request.POST.get('email')

        if not new_email:
            messages.error(request, 'Email is required.')
            return redirect('account:change_email')

        # Optional: email uniqueness check
        if User.objects.filter(email=new_email).exclude(id=request.user.id).exists():
            messages.error(request, 'This email is already in use.')
            return redirect('account:change_email')

        request.user.email = new_email
        request.user.save()

        messages.success(request, 'Email successfully updated!')
        return redirect('account:change_email')

    return render(request, 'account/change_email.html')

#====================
# privacy_settings
#====================
from django.contrib.auth.decorators import login_required
from django.shortcuts import render, redirect
from django.contrib import messages
from .models import PrivacySettings

@login_required
def privacy_settings(request):
    privacy, created = PrivacySettings.objects.get_or_create(
        user=request.user
    )

    if request.method == 'POST':
        privacy.show_email = 'show_email' in request.POST
        privacy.show_mobile = 'show_mobile' in request.POST
        privacy.show_profile = 'show_profile' in request.POST
        privacy.save()

        messages.success(request, 'Privacy settings updated successfully!')
        return redirect('account:privacy_settings')

    return render(
        request,
        'account/privacy_settings.html',
        {'privacy': privacy}
    )

#==================
#delete_account
#=================
from django.contrib.auth.decorators import login_required
from django.contrib.auth import logout
from django.contrib import messages
from django.shortcuts import render, redirect
from django.contrib.auth.hashers import check_password

@login_required
def delete_account(request):
    if request.method == 'POST':
        password = request.POST.get('password')

        if not check_password(password, request.user.password):
            messages.error(request, 'Incorrect password.')
            return redirect('account:delete_account')

        user = request.user
        logout(request)        # session destroy
        user.delete()          # delete user

        messages.success(request, 'Your account has been deleted.')
        return redirect('user_login')   # আপনার login URL দিন

    return render(request, 'account/delete_account.html')



# -----------------------
# Profile Views
# -----------------------
@login_required
def profile_view(request):
    profile, _ = UserProfile.objects.get_or_create(user=request.user)
    
    return render(request, 'account/profile.html', {
        'profile': profile
        })


    
from django.contrib.auth.decorators import login_required
from django.shortcuts import render, redirect
from django.contrib import messages
from .models import UserProfile
from .forms import  ComProductDeliveryForm, CommonExpenseForm, ImediateDueBillFormUpdate,  UserForm,  UserUpdateForm, UserProfileForm

@login_required
def profile_update(request):
    profile, created = UserProfile.objects.get_or_create(
        user=request.user
    )

    if request.method == 'POST':
        user_form = UserUpdateForm(
            request.POST,
            instance=request.user
        )
        profile_form = UserProfileForm(
            request.POST,
            instance=profile
        )

        if user_form.is_valid() and profile_form.is_valid():
            user_form.save()
            profile_form.save()
            messages.success(request, 'Profile updated successfully!')
            return redirect('account:profile_update')
    else:
        user_form = UserUpdateForm(instance=request.user)
        profile_form = UserProfileForm(instance=profile)

    context = {
        'user_form': user_form,
        'profile_form': profile_form
    }

    return render(
        request,
        'account/profile_update.html',
        context
    )

# -----------------------
# Category Views
# -----------------------
@login_required
def category_list(request):
    """
    Display list of all categories for the user's company
    """
    try:
        # Get user's company from their profile
        user_profile, created = UserProfile.objects.get_or_create(user=request.user)
        
        company_id = user_profile.com_id
                
        # Filter categories by company
        categories = Category.objects.filter(com_id=company_id).order_by('id')
        
        # Get statistics for dashboard
        total_categories = categories.count()
        
        # Get unique category counts by first letter for analytics
        category_stats = {
            'total': total_categories,
            'by_first_letter': {}
        }
        
        for category in categories:
            first_letter = category.catagory[0].upper() if category.catagory else 'Other'
            category_stats['by_first_letter'][first_letter] = category_stats['by_first_letter'].get(first_letter, 0) + 1
        
        context = {
            'categories': categories,
            'total_categories': total_categories,
            'category_stats': category_stats,
            'company_name': getattr(user_profile.com_id, 'cname', 'Your Company')
        }
        
    except AttributeError:
        # Handle case where user doesn't have a profile
        categories = Category.objects.none()
        messages.warning(request, 'Please complete your profile to manage categories.')
        context = {
            'categories': categories,
            'total_categories': 0,
            'category_stats': {'total': 0, 'by_first_letter': {}},
            'company_name': 'Unknown Company'
        }
    
    return render(request, 'account/person/category_list.html', context)

@login_required
def category_create(request):
    """
    Create a new category
    """
    success_message = None
    
    if request.method == 'POST':
        form = CategoryForm(request.POST, user=request.user)
        if form.is_valid():
            try:
                category = form.save(commit=False)
                
                # Set company ID from user's profile
                try:
                    user_profile, created = UserProfile.objects.get_or_create(user=request.user)
                    
                    category.com_id = user_profile.com_id
                except AttributeError:
                    messages.error(request, 'User profile not found. Please contact administrator.')
                    return redirect('account:category_list')
                
                # Auto-generate category_id if not provided
                if not category.catagory_id and category.catagory:
                    # Generate from category name initials
                    import re
                    cleaned_name = re.sub(r'[^\w\s]', '', category.catagory)
                    words = cleaned_name.split()
                    initials = ''.join(word[0].upper() for word in words if word)
                    
                    if len(initials) < 2:
                        initials = cleaned_name[:3].upper()
                    
                    category.catagory_id = f"{category.com_id}_{initials}"
                
                # Check for duplicates
                if Category.objects.filter(catagory=category.catagory, com_id=category.com_id).exists():
                    messages.error(request, f'A category with name "{category.catagory}" already exists.')
                    return render(request, 'account/person/category_form.html', {'form': form})
                
                category.save()
                
                # Success message with details
                success_message = f'Category "{category.catagory}" created successfully!'
                messages.success(request, success_message)
                
                # Check if user wants to add another
                if 'save_and_add_another' in request.POST:
                    form = CategoryForm(user=request.user)
                    messages.info(request, f'Previous category created. Add another one.')
                else:
                    return redirect('account:category_list')
                    
            except Exception as e:
                messages.error(request, f'Error creating category: {str(e)}')
    else:
        form = CategoryForm(user=request.user)
    
    context = {
        'form': form,
        'action': 'Create',
        'success_message': success_message
    }
    return render(request, 'account/person/category_form.html', context)

from django.contrib.auth.decorators import login_required
from django.shortcuts import render, get_object_or_404, redirect
from django.contrib import messages
from account.models import Category
from account.forms import CategoryForm

from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render
from django.contrib import messages
from .models import Category, UserProfile
from .forms import CategoryForm

@login_required
def category_update(request, pk):
    """
    Update an existing category
    """
    category = get_object_or_404(Category, pk=pk)
    user_profile, created = UserProfile.objects.get_or_create(user=request.user)
    user_com_id = getattr(user_profile, 'com_id', None)

    # Debug
    print(f"User's Company ID: {user_com_id}")

    if user_com_id is None:
        messages.error(request, 'User profile or company ID not found. You cannot edit this category.')
        return redirect('account:category_list')

    # # Optional: check permission
    if getattr(category, 'com_id', None) != user_com_id:
        messages.error(request, 'You do not have permission to edit this category.')
        return redirect('account:category_list')

    if request.method == 'POST':
        form = CategoryForm(request.POST, instance=category, user=request.user)
        if form.is_valid():
            try:
                updated_category = form.save(commit=False)  # Don't save yet

                # Assign logged-in user's company ID (as string, not instance)
                updated_category.com_id = user_com_id

                # Now save to DB
                updated_category.save()

                # Success message
                success_message = f'Category "{updated_category.catagory}" updated successfully!'
                messages.success(request, success_message)

                # Check where to redirect
                if 'save_and_continue' in request.POST:
                    # Stay on edit page
                    form = CategoryForm(instance=updated_category, user=request.user)
                    context = {
                        'form': form,
                        'action': 'Edit',
                        'category': updated_category,
                        'success_message': success_message
                    }
                    return render(request, 'account/person/category_form.html', context)
                else:
                    return redirect('account:category_list')

            except Exception as e:
                messages.error(request, f'Error updating category: {str(e)}')
    else:
        form = CategoryForm(instance=category, user=request.user)

    context = {
        'form': form,
        'action': 'Edit',
        'category': category
    }
    return render(request, 'account/person/category_form.html', context)


@login_required
def category_delete(request, pk):
    """
    Delete a category with confirmation
    """
    category = get_object_or_404(Category, pk=pk)
    
    # Check if user has permission to delete this category
    try:
        user_profile = request.user.userprofile
        if category.com_id != user_profile.com_id:
            messages.error(request, 'You do not have permission to delete this category.')
            return redirect('account:category_list')
    except AttributeError:
        messages.error(request, 'User profile not found.')
        return redirect('account:category_list')
    
    # Check if category is being used anywhere (optional)
    # You can add checks here if category has related records
    
    if request.method == "POST":
        category_name = category.catagory
        try:
            category.delete()
            messages.success(request, f'Category "{category_name}" deleted successfully!')
            return redirect('account:category_list')
        except Exception as e:
            messages.error(request, f'Error deleting category: {str(e)}')
            return redirect('account:category_list')
    
    context = {
        'category': category,
        'category_name': category.catagory,
        'category_id': category.catagory_id,
        'can_delete': True  # You can add logic to check if deletion is allowed
    }
    return render(request, 'account/person/category_confirm_delete.html', context)

@login_required
def category_detail(request, pk):
    """
    View category details
    """
    category = get_object_or_404(Category, pk=pk)
    
    # Check permission
    try:
        user_profile = request.user.userprofile
        if category.com_id != user_profile.com_id:
            messages.error(request, 'You do not have permission to view this category.')
            return redirect('account:category_list')
    except AttributeError:
        messages.error(request, 'User profile not found.')
        return redirect('account:category_list')
    
    # Get related data if needed
    # related_items = SomeModel.objects.filter(category=category)
    
    context = {
        'category': category,
        # 'related_items': related_items,
        'created_date': category.created_at if hasattr(category, 'created_at') else 'Unknown',
        'last_updated': category.updated_at if hasattr(category, 'updated_at') else 'Unknown'
    }
    
    return render(request, 'account/person/category_detail.html', context)

@login_required
def category_bulk_delete(request):
    """
    Bulk delete categories (optional feature)
    """
    if request.method == 'POST':
        category_ids = request.POST.getlist('category_ids[]')
        
        if not category_ids:
            messages.warning(request, 'No categories selected for deletion.')
            return redirect('account:category_list')
        
        try:
            user_profile = request.user.userprofile
            company_id = user_profile.com_id
            
            # Filter by company and selected IDs
            categories_to_delete = Category.objects.filter(
                pk__in=category_ids,
                com_id=company_id
            )
            
            deleted_count = categories_to_delete.count()
            
            if deleted_count > 0:
                # Store names for success message
                category_names = list(categories_to_delete.values_list('catagory', flat=True))
                categories_to_delete.delete()
                
                if deleted_count == 1:
                    messages.success(request, f'1 category deleted successfully.')
                else:
                    messages.success(request, f'{deleted_count} categories deleted successfully.')
            else:
                messages.warning(request, 'No valid categories found for deletion.')
                
        except Exception as e:
            messages.error(request, f'Error during bulk delete: {str(e)}')
    
    return redirect('account:category_list')

@login_required
def category_export(request):
    """
    Export categories to CSV or Excel (optional feature)
    """
    try:
        user_profile = request.user.userprofile
        company_id = user_profile.com_id
        
        categories = Category.objects.filter(com_id=company_id).order_by('catagory')
        
        # You can implement CSV/Excel export here
        # For now, just show a message
        messages.info(request, f'Export feature would export {categories.count()} categories.')
        
    except Exception as e:
        messages.error(request, f'Error preparing export: {str(e)}')
    
    return redirect('account:category_list')
# -----------------------
# Block Views
# -----------------------
@login_required
def block_list(request):
    user_profile = request.user.profile
    user_com_id = user_profile.com_id
    blocks = BlockName.objects.filter(com_id=user_com_id)
    return render(request, 'account/person/block_list.html', {'blocks': blocks})

@login_required
def block_create(request):
    if request.method == 'POST':
        form = BlockNameForm(request.POST, user=request.user)
        if form.is_valid():
            user_profile = request.user.profile
            user_com_id = user_profile.com_id
            
            block = form.save(commit=False)
            last_block = BlockName.objects.filter(com_id=user_com_id).order_by('-b_id').first()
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
    block = get_object_or_404(BlockName, pk=pk)
    if request.method == 'POST':
        block.delete()
        messages.success(request, "Block deleted successfully!")
        return redirect('account:block_list')
    return render(request, 'account/person/block_confirm_delete.html', {'block': block})

# -----------------------
# CurrentBlockEmployee Views
# -----------------------
@login_required
def current_block_list(request):
    items = UserProfileForm.objects.all().order_by('-created_at')
    return render(request, 'account/block/current_block_list.html', {'items': items})



@login_required
def current_block_edit(request, pk):
    # Get the UserProfile object or return 404 if not found
    item = get_object_or_404(UserProfile, pk=pk)

    if request.method == 'POST':
        # Bind form with POST data and the existing instance
        form = UserProfileForm(request.POST, instance=item, user=request.user)
        if form.is_valid():
            form.save()
            messages.success(request, "Record updated successfully!")
            return redirect('account:current_block_list')
    else:
        # Display form with initial values from the instance
        form = UserProfileForm(instance=item, user=request.user)

    return render(request, 'account/block/current_block_form.html', {'form': form})


@login_required
def current_block_delete(request, pk):
    item = get_object_or_404(UserProfile, pk=pk)
    if request.method == 'POST':
        item.delete()
        messages.success(request, "Record deleted successfully!")
        return redirect('account:current_block_list')
    return render(request, 'account/block/current_block_confirm_delete.html', {'item': item})

# -----------------------
# Byear Views
# -----------------------
@login_required
def byear_list(request):
    user_profile = request.user.profile
    user_com_id = user_profile.com_id
    items = Byear.objects.filter(com_id=user_com_id).order_by('byear')
    
    return render(request, 'account/block/byear_list.html', {'years': items})

@login_required
def byear_add(request):
    if request.method == 'POST':
        form = ByearForm(request.POST, user=request.user)
        if form.is_valid():
            byear = form.save(commit=False)

            # Fix: assign com_id as string, not Company object
            if hasattr(request.user, 'profile') and hasattr(request.user.profile, 'com_id'):
                byear.com_id = request.user.profile.com_id  # ✅ string

            byear.save()
            messages.success(request, "Year created successfully.")
            return redirect('account:byear_list')
    else:
        form = ByearForm(user=request.user)

    return render(request, 'account/block/byear_form.html', {'form': form})


@login_required
def byear_edit(request, pk):
    user_profile = request.user.profile
    user_com_id = user_profile.com_id

    # get the Byear instance
    byear_obj = get_object_or_404(Byear, byear__iexact=pk, com_id=user_com_id)

    if request.method == "POST":
        form = ByearForm(request.POST, instance=byear_obj, user=request.user)
        if form.is_valid():
            updated_byear = form.save(commit=False)
            updated_byear.com_id = user_com_id
            updated_byear.save()

            # ⚡ Auto-switch all users in the same company to this Byear
            UserProfile.objects.filter(com_id=user_com_id).update(byear=updated_byear)

            messages.success(request, f"Financial year updated and all users switched to {updated_byear.byear}.")
            return redirect('account:byear_list')
    else:
        form = ByearForm(instance=byear_obj, user=request.user)

    return render(request, 'account/block/byear_form.html', {'form': form, 'object': byear_obj})


@login_required
def byear_delete(request, byear):
    obj = get_object_or_404(Byear, byear=byear)
    if request.method == 'POST':
        obj.delete()
        messages.success(request, "Year deleted.")
        return redirect('account:byear_list')
    return render(request, 'account/block/byear_confirm_delete.html', {'item': obj})

# -----------------------
# Employee Views
# -----------------------
@login_required
def employee_list(request):
    user_profile = request.user.profile
    user_com_id = user_profile.com_id
    employees = Employee_Info.objects.filter(com_id=user_com_id).order_by('em_Name')
    return render(request, 'account/employee/employee_list.html', {'employees': employees})

from django.db.models import Max
from django.contrib import messages
from django.shortcuts import render, redirect
from django.contrib.auth.decorators import login_required
from .forms import EmployeeInfoForm
from .models import Employee_Info


@login_required
def employee_add(request):
    if request.method == 'POST':
        form = EmployeeInfoForm(request.POST, user=request.user)
        if form.is_valid():
            emp = form.save(commit=False)
            # generate new em_Id if needed
            last_emp = Employee_Info.objects.aggregate(max_id=Max('em_Id'))['max_id']
            new_number = int(last_emp[1:]) + 1 if last_emp else 1
            emp.em_Id = f"E{new_number:04d}"
            emp.save()
            messages.success(request, f"Employee added successfully with ID {emp.em_Id}!")
            return redirect('account:employee_list')
    else:
        form = EmployeeInfoForm(user=request.user)
    return render(request, 'account/employee/employee_form.html', {'form': form})



@login_required
def employee_edit(request, pk):
    employee = get_object_or_404(Employee_Info, pk=pk)
    if request.method == 'POST':
        form = EmployeeInfoForm(request.POST, instance=employee, user=request.user)
        if form.is_valid():
            form.save()
            messages.success(request, "Employee updated successfully!")
            return redirect('account:employee_list')
    else:
        form = EmployeeInfoForm(instance=employee, user=request.user)
    return render(request, 'account/employee/employee_form.html', {'form': form})


@login_required
def add_employee_form(request, pk=None):
    """
    Add or Edit Employee_Info.
    If pk is provided, it edits the existing employee; otherwise, it adds a new one.
    Automatically assigns logged-in user's company ID (com_id).
    """
    if pk:
        # Edit mode
        employee = get_object_or_404(Employee_Info, pk=pk)
    else:
        # Add mode
        employee = None

    if request.method == 'POST':
        form = EmployeeInfoForm(request.POST, request.FILES, instance=employee, user=request.user)
        if form.is_valid():
            emp = form.save(commit=False)

            # Always assign logged-in user's company ID (as string)
            emp.com_id = request.user.profile.com_id

            # If adding new employee, generate new ID
            if not employee:
                last_emp = Employee_Info.objects.aggregate(max_id=Max('em_Id'))['max_id']
                new_number = int(last_emp[1:]) + 1 if last_emp else 1
                emp.em_Id = f"E{new_number:04d}"

            emp.save()

            if employee:
                messages.success(request, "Employee updated successfully!")
            else:
                messages.success(request, f"Employee added successfully with ID {emp.em_Id}!")

            return redirect('account:employee_list')
    else:
        form = EmployeeInfoForm(instance=employee, user=request.user)

    return render(request, 'account/employee/employee_form.html', {'form': form})



@login_required
def employee_delete(request, pk):
    employee = get_object_or_404(Employee_Info, pk=pk)
    if request.method == 'POST':
        employee.delete()
        messages.success(request, "Employee deleted successfully!")
        return redirect('account:employee_list')
    return render(request, 'account/employee/employee_confirm_delete.html', {'employee': employee})

# -----------------------
# UserProfile Views
# -----------------------
#======================
# List all UserProfiles
#======================
@login_required
def userprofile_list(request):
    user_profile = request.user.profile
    user_com_id = user_profile.com_id
    profiles = UserProfile.objects.filter(com_id=user_com_id).order_by('-created_at')
    return render(request, 'account/block/userprofile_list.html', {'profiles': profiles})

#======================
# Add new UserProfile
#======================

from django.shortcuts import render, redirect
from django.contrib.auth.models import User
from django.contrib import messages
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import render, redirect
from django.contrib.auth.models import User
from .forms import UserForm, UserProfileForm

@login_required
@login_required
def add_user_with_profile(request):
    user_profile = get_object_or_404(UserProfile, user=request.user)
    user_com_id = user_profile.com_id
        
    if request.method == 'POST':
        user_form = UserForm(request.POST)
        profile_form = UserProfileForm(request.POST)

        if user_form.is_valid() and profile_form.is_valid():
            # Create User first
            user = user_form.save()

            # Create UserProfile linked to this user
            profile = profile_form.save(commit=False)
            profile.user = user
            profile.com_id = user_com_id            
            profile.save()

            messages.success(request, "User and profile created successfully!")
            return redirect('account:userprofile_list')
        else:
            # Form validation failed
            messages.error(request, "Please correct the errors below")
    
    else:
        user_form = UserForm()
        profile_form = UserProfileForm()

    return render(request, 'account/block/add_user_profile.html', {
        'user_form': user_form,
        'profile_form': profile_form
    })
    

#======================
# Edit existing UserProfile
#======================
from django.contrib.auth.decorators import login_required
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from .forms import UserUpdateForm, UserProfileUpdateForm
from .models import UserProfile

@login_required
def update_user_profile(request, pk):
    # Get the UserProfile instance
    profile = get_object_or_404(UserProfile, pk=pk)
    
    if request.method == 'POST':
        user_form = UserUpdateForm(request.POST, instance=profile.user)
        profile_form = UserProfileUpdateForm(request.POST, instance=profile)
        
        if user_form.is_valid() and profile_form.is_valid():
            user_form.save()
            profile_form.save()
            
            messages.success(request, "User profile updated successfully!")
            return redirect('account:userprofile_list')  # or wherever you want to redirect
        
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



    

#======================
# Delete UserProfile
#======================
@login_required
def userprofile_delete(request, pk):
    profile = get_object_or_404(UserProfile, pk=pk)
    if request.method == 'POST':
        profile.delete()
        messages.success(request, "User profile deleted successfully!")
        return redirect('account:userprofile_list')

    return render(
        request,
        'account/block/userprofile_confirm_delete.html',
        {'profile': profile}
    )
# -----------------------
# Landlord Views
# -----------------------

from django.shortcuts import render, redirect, get_object_or_404
from .models import Landlord
from .forms import LandlordForm

# LLordID generator
def generate_LLordID(com_id, b_id, catagory_id):
    prefix = f"{com_id}{b_id}{catagory_id}"
    count = Landlord.objects.filter(LLordID__startswith=prefix).count()
    serial = str(count + 1).zfill(4)
    return f"{prefix}{serial}"


# Add Landlord
def add_landlord(request):
    user_profile = get_object_or_404(UserProfile, user=request.user)
    user_com_id = user_profile.com_id
    user_b_id = user_profile.blockid
    
    # b_id = getattr(user_profile, 'blockid', None)
    if not user_b_id:
        return render(request, 'account/landlord/error.html', {'message': 'Block ID not set for your profile.'})

    if request.method == 'POST':
        form = LandlordForm(request.POST, request.FILES, user=request.user)
        if form.is_valid():
            landlord = form.save(commit=False)
            category_obj = form.cleaned_data['category']
            cat_id = category_obj.catagory_id if category_obj else '00'
            landlord.LLordID = generate_LLordID(user_com_id, user_b_id, cat_id)
            landlord.com_id = user_com_id
            landlord.b_id = user_b_id
            landlord.save()
            return redirect('account:landlord_list')
    else:
        form = LandlordForm(user=request.user)

    return render(request, 'account/landlord/add_edit_landlord.html', 
                  {'form': form, 'title': 'Add Person'})


# Edit Landlord
def edit_landlord(request, pk):
    landlord = get_object_or_404(Landlord, LLordID=pk)
    user_profile = get_object_or_404(UserProfile, user=request.user)
    x_com_id = user_profile.com_id

    if request.method == 'POST':
        form = LandlordForm(request.POST, request.FILES, instance=landlord, user=request.user)
        if form.is_valid():
            updated_landlord = form.save(commit=False)
            updated_landlord.com_id = x_com_id

            # Assign new photo if uploaded
            if request.FILES.get('photo'):
                updated_landlord.photo = request.FILES['photo']  # assign only

            updated_landlord.save()  # save triggers LLordPhotoPath rename

            # Optional: remove old file manually if different
            # (after save to avoid I/O closed file)
            # old_photo_path = landlord.photo.path
            # if os.path.exists(old_photo_path) and old_photo_path != updated_landlord.photo.path:
            #     os.remove(old_photo_path)

            return redirect('account:landlord_list')
    else:
        form = LandlordForm(instance=landlord, user=request.user)

    return render(request, 'account/landlord/add_edit_landlord.html', {
        'form': form,
        'title': 'Edit Person'
    })




# Landlord list
def landlord_list(request):
    user_profile = UserProfile.objects.get(user=request.user)
    user_com_id = user_profile.com_id

    landlords = Landlord.objects.filter(com_id=user_com_id).order_by('LLordID')
    
    return render(request, 'account/landlord/landlord_list.html', {'landlords': landlords})



# Landlord detail
def landlord_detail(request, id):
    landlord = get_object_or_404(Landlord, LLordID=id)
    return render(request, 'account/landlord/landlord_detail.html', {'landlord': landlord})


@login_required
def delete_landlord(request, id):
    user_profile = UserProfile.objects.get(user=request.user)
    landlord = get_object_or_404(Landlord, LLordID=id, com_id=user_profile.com_id)
    landlord.delete()
    return redirect('account:landlord_list')


#==================
# Head Form view
#==================
@login_required
def head_list(request):
    """
    Show Head list filtered by user's company
    """
    profile = UserProfile.objects.get(user=request.user)

    heads = Head.objects.filter(
        com_id=profile.com_id   # অথবা profile.com_id
    ).order_by('h_code')

    context = {
        'heads': heads
    }
    return render(request, 'account/head/head_list.html', context)

@login_required
def head_create(request):
    profile = UserProfile.objects.get(user=request.user)
    company_id = profile.com_id  # Company instance

    if request.method == 'POST':
        form = HeadForm(request.POST)
        if form.is_valid():
            head = form.save(commit=False)
            head.com_id = company_id

            # 🔹 Auto generate h_code (3 digits)
            last_head = (
                Head.objects
                .filter(com_id=company_id)
                .order_by('-h_code')
                .first()
            )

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
    """
    Update an existing Head object
    """
    # Get the Head object or 404
    head = get_object_or_404(Head, pk=pk)

    # Ensure the Head belongs to the logged-in user's company
    profile = UserProfile.objects.get(user=request.user)
    if head.com_id != profile.com_id:
        messages.error(request, "You are not allowed to edit this head.")
        return redirect('account:head_list')

    if request.method == 'POST':
        form = HeadForm(request.POST, instance=head, user=request.user)
        if form.is_valid():
            updated_head = form.save(commit=False)
            # Optionally, ensure com_id stays the same
            updated_head.com_id = head.com_id
            updated_head.save()
            messages.success(request, f"Head '{updated_head.h_name}' updated successfully.")
            return redirect('account:head_list')
    else:
        form = HeadForm(instance=head, user=request.user)

    context = {
        'form': form,
        'head': head
    }
    return render(request, 'account/head/head_form.html', context)

@login_required
def head_delete(request, pk):
    """
    Delete a Head object
    """
    # Get the Head object or 404
    head = get_object_or_404(Head, pk=pk)

    # Ensure the Head belongs to the logged-in user's company
    profile = UserProfile.objects.get(user=request.user)
    if head.com_id != profile.com_id:
        messages.error(request, "You are not allowed to delete this head.")
        return redirect('account:head_list')

    if request.method == 'POST':
        head_name = head.h_name
        head.delete()
        messages.success(request, f"Head '{head_name}' deleted successfully.")
        return redirect('account:head_list')

    # Optional: show a confirmation page
    return render(request, 'account/head/head_confirm_delete.html', {'head': head})


# account/views.py
#======================
# Sub Head 
#=====================

# account/views.py
from django.shortcuts import render, redirect, get_object_or_404
from account.models import SubHead, Head, Company
from account.forms import SubHeadForm

# List SubHeads of logged-in user's company only
def subhead_list(request):
    profile = UserProfile.objects.get(user=request.user)
    subheads = SubHead.objects.filter(com_id=profile.com_id).select_related('head_code')
    return render(request, 
                  'account/head/subhead_list.html',
                  {
                      'subheads': subheads
                      })

# Add SubHead
def subhead_add(request):
    # Get company from user's profile
    profile = UserProfile.objects.get(user=request.user)
    com_id = profile.com_id

    if request.method == 'POST':
        form = SubHeadForm(request.POST, com_id=com_id)
        if form.is_valid():
            subhead = form.save(commit=False)
            subhead.com_id = profile.com_id  # auto assign
            
            # 🔹 Auto generate sub_code (h_code + 2 digits)
            head = subhead.head_code          # Head instance
            head_code = head.h_code           # e.g. '101'

            # 🔹 Get last subhead under this head
            last_subhead = (
                SubHead.objects
                .filter(com_id=profile.com_id, head_code=head)
                .order_by('-sub_code')
                .first()
            )

            if last_subhead:
                last_serial = int(last_subhead.sub_code[-2:])  # last 2 digits
                new_serial = last_serial + 1
            else:
                new_serial = 1

            # 🔹 Generate sub_code (h_code + 2 digits)
            subhead.sub_code = f"{head_code}{str(new_serial).zfill(2)}"
                    
            subhead.save()
            return redirect('account:subhead_list')
    else:
        form = SubHeadForm(com_id=profile.com_id)
    
    return render(request, 'account/head/subhead_form.html', {'form': form, 'action': 'Add'})


# Edit SubHead
def subhead_edit(request, pk):
    subhead = get_object_or_404(SubHead, pk=pk)
    profile = UserProfile.objects.get(user=request.user)
    com_id = profile.com_id

    if request.method == 'POST':
        form = SubHeadForm(request.POST, instance=subhead, com_id=com_id)
        if form.is_valid():
            subhead = form.save(commit=False)
            subhead.com_id = profile.com_id  # ensure com_id is correct
            subhead.save()
            return redirect('account:subhead_list')
    else:
        form = SubHeadForm(instance=subhead, com_id=com_id)

    return render(request, 'account/head/subhead_form.html', {'form': form, 'action': 'Edit'})


# Delete remains same
def subhead_delete(request, pk):
    subhead = get_object_or_404(SubHead, pk=pk, com_id=request.user.com_id)
    if request.method == 'POST':
        subhead.delete()
        return redirect('account:subhead_list')
    return render(request, 'account/head/subhead_confirm_delete.html', {'subhead': subhead})


# common_expense
from django.shortcuts import render, redirect
from django.contrib import messages
from django.http import JsonResponse
from datetime import date
from .forms import CommonExpenseForm
from .models import SubHead
from account.models import UserProfile

from django.shortcuts import render, redirect
from django.contrib import messages
from .forms import CommonExpenseForm
from .models import CommonExpense
from django.contrib.auth.decorators import login_required

@login_required
def add_common_expense(request):

    if request.method == "POST":
        form = CommonExpenseForm(request.POST, request.FILES)
        if form.is_valid():
            head = form.cleaned_data['head']
            subhead = form.cleaned_data['subhead']
            b_id = form.cleaned_data['b_id']
            expense_date = form.cleaned_data['expense_date']
            invoice_no = form.cleaned_data.get('invoice_no')  # optional
            
            # Duplicate check
            exists = CommonExpense.objects.filter(
                head=head,
                subhead=subhead,
                b_id=b_id,
                expense_date=expense_date,
                invoice_no=invoice_no
            ).exists()
            
            if exists:
                messages.error(request, "Duplicate expense entry not allowed.")
            else:
                expense = form.save(commit=False)
                expense.emp_id = request.user.profile.login_emp
                expense.com_id = request.user.profile.com_id
                expense.byear = request.user.profile.byear
                expense.save()
                messages.success(request, "Expense saved successfully.")
                return redirect('account:common_expense_list')
    else:
        form = CommonExpenseForm()
    
    return render(request, 'account/expense/common_expense.html', {'form': form})
    


def ajax_load_subheads(request):
    head_id = request.GET.get('head_id')
    subheads = SubHead.objects.filter(head_code_id=head_id)
    return JsonResponse(list(subheads.values('id', 'sub_name','sub_code')), safe=False)

from django.core.paginator import Paginator
from django.db.models import Sum, Q

def common_expense_list(request):
    """
    Show common expense list with search + pagination
    """

    Logged_user = UserProfile.objects.get(user=request.user)
    Logged_user_com_id = Logged_user.com_id
    logged_byear = Logged_user.byear

    # 🔍 Search
    search = request.GET.get('search', '').strip()

    # 📄 Per page (default 10)
    per_page = request.GET.get('per_page', '10')
    try:
        per_page = int(per_page)
    except ValueError:
        per_page = 10

    # 📊 Base queryset
    common_expense_qs = CommonExpense.objects.filter(
        com_id=Logged_user_com_id,
        byear=logged_byear
    )

    # 🔎 Apply search filter
    if search:
        common_expense_qs = common_expense_qs.filter(
            Q(subhead__sub_name__icontains=search) |
            Q(subhead__sub_code__icontains=search) |
            Q(expense_date__icontains=search) |
            Q(amount__icontains=search) |
            Q(remarks__icontains=search) |
            Q(b_id__b_name__icontains=search)
        )

    # 💰 Total (before pagination)
    total_amount_all = common_expense_qs.aggregate(
        total=Sum('amount')
    )['total'] or 0

    # 📄 Pagination
    paginator = Paginator(common_expense_qs.order_by('-expense_date'), per_page)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    return render(request, 'account/expense/common_expense_list.html', {
        'page_obj': page_obj,
        'total_amount_all': total_amount_all,
        'search': search,
        'per_page': str(per_page),  # string রাখলে template-এ selected কাজ করবে
    })
    
    
from django.shortcuts import render, get_object_or_404, redirect
from django.contrib import messages

from .models import CommonExpense
from .forms import CommonExpenseForm

@login_required
def common_expense_update(request, pk):
    expense = get_object_or_404(CommonExpense, pk=pk)

    if request.method == "POST":
        form = CommonExpenseForm(request.POST, request.FILES, instance=expense)
        if form.is_valid():
            form.save()
            messages.success(request, "Common expense updated successfully.")
            return redirect("account:common_expense_list")
    else:
        form = CommonExpenseForm(instance=expense)

    return render(
        request,
        "account/expense/common_expense_form.html",
        {
            "form": form,
            "expense": expense,
        },
    )
    
@login_required
def common_expense_detail(request, pk):
    expense = get_object_or_404(CommonExpense, pk=pk)

    return render(request, 'account/expense/common_expense_detail.html', {
        'expense': expense
    })
    
    
    
@login_required
def common_expense_delete(request, pk):
    """
    Delete a common expense
    """
    expense = get_object_or_404(CommonExpense, pk=pk)
    if request.method == "POST":
        expense.delete()
        messages.success(request, "Common expense deleted successfully.")
        return redirect("account:common_expense_list")
    return render(
        request,
        "account/expense/common_expense_confirm_delete.html",
        {"object": expense},)


@login_required
def common_expense_head(request):
    """    
    Show common expense head list filtered by user's company           
    """
    logged_user = UserProfile.objects.get(user=request.user)
    company_id = logged_user.com_id
    logged_byear = logged_user.byear
    search = request.GET.get('search','').strip()
    
    qs = CommonExpense.objects.filter(com_id=company_id,byear=logged_byear)
    
    if search:
        qs = qs.filter(
            Q(head__h_name__icontains=search) |
            Q(head__h_code__icontains=search)      
        )
        
    common_expense_head = (
        qs.values('head__h_name','head__h_code')
        .annotate(total_amount=Sum('amount'))
        .order_by('head__h_name')
    )    
    total_amount_all = qs.aggregate(total_amount=Sum('amount'))['total_amount'] or 0
    return render(
        request,
        'account/expense/common_expense_head.html',
        {'common_expense_head': common_expense_head,
         'total_amount_all': total_amount_all,
         'search': search,
         
         }
    )

from django.core.paginator import Paginator, PageNotAnInteger, EmptyPage
from django.template.loader import render_to_string
from django.http import JsonResponse
from django.shortcuts import render
from django.db.models import Sum
from django.db.models import F, FloatField, Value, OuterRef, Subquery, Case, When
from django.db.models.functions import Coalesce, Cast

from .models import CommonExpense, BlockName, UserProfile


def common_expense_subhead_perblock(request):
    search_block = request.GET.get('search_block', '').strip()
    block = request.GET.get('block', '').strip()
    page = request.GET.get('page', 1)
    per_page = request.GET.get('per_page', 10)

    try:
        per_page = int(per_page)
    except ValueError:
        per_page = 10

    logged_user = UserProfile.objects.get(user=request.user)

    # ✅ Base queryset
    qs = CommonExpense.objects.filter(
        com_id=logged_user.com_id,
        byear=logged_user.byear
    )

    # ✅ Filters
    if search_block:
        qs = qs.filter(b_id__icontains=search_block)

    if block:
        qs = qs.filter(b_id=block)

    # ✅ Join with BlockName using Subquery-like approach
    from django.db.models import OuterRef, Subquery

    block_land_subquery = BlockName.objects.filter(
    b_name=OuterRef('b_id')
    ).values('b_land_Ac')[:1]

    qs = qs.annotate(
        land=Coalesce(
            Cast(Subquery(block_land_subquery), FloatField()),
            Value(0.0)
        )
    ).annotate(
        per_acre=Case(
            When(land__gt=0, then=F('amount') / F('land')),
            default=Value(0.0),
            output_field=FloatField()
        )
    ).order_by('-id')

    # ✅ Pagination
    paginator = Paginator(qs, per_page)

    try:
        paginated_qs = paginator.page(page)
    except PageNotAnInteger:
        paginated_qs = paginator.page(1)
    except EmptyPage:
        paginated_qs = paginator.page(paginator.num_pages)

    return paginated_qs

# ✅ AJAX VIEW
def common_expense_ajax(request):
    paginated_qs = common_expense_subhead_perblock(request)

    html = render_to_string(
        'account/expense/common_expense/common_expense_list.html',
        {'paginated_qs': paginated_qs},
        request=request
    )
    return JsonResponse({'html': html})

# Main page
def common_expense_page(request):
    paginated_qs = common_expense_subhead_perblock(request)

    logged_user = UserProfile.objects.get(user=request.user)

    # ✅ Get distinct block names (clean + ordered)
    user_block = CommonExpense.objects.filter(
        com_id=logged_user.com_id,
        byear=logged_user.byear
    ).values_list('b_id', flat=True).distinct().order_by('b_id')

    return render(
        request,
        'account/expense/common_expense/common_expense.html',
        {
            'paginated_qs': paginated_qs,
            'logged_user': logged_user,
            'block': user_block,
        }
    )

        
    




def dashboard_info(request):
    user_profie = request.user.profile
    user_com_id = user_profie.com_id
    user_byear = user_profie.byear
    
    
    SBCDebtBill = SBCBill.objects.filter(com_id=user_com_id,byear=user_byear)
    total_sbc_debt_bill = SBCDebtBill.aggregate(total=Sum('debt_bill'))['total'] or 0
    
    CgDebtBill = CgBill.objects.filter(com_id=user_com_id,byear=user_byear)
    total_cg_debt_bill = CgDebtBill.aggregate(total=Sum('debt_bill'))['total'] or 0
    
    common_expense = CommonExpense.objects.filter(com_id=user_com_id,byear=user_byear)
    total_common_expense = common_expense.aggregate(total=Sum('amount'))['total'] or 0
    
    
    deff = total_sbc_debt_bill - (total_cg_debt_bill + total_common_expense + 0)
    deff_percent = round(
    (deff / total_sbc_debt_bill) * 100
    if total_sbc_debt_bill > 0
    else 0,
    2
    )
    
    if deff > 0:
        title = 'Profit'
        color_class = 'text-success'   # সবুজ
    elif deff < 0:
        title = 'Loss'
        color_class = 'text-danger'    # লাল
    else:
        title = 'No Profit No Loss'
        color_class = 'text-secondary' # ধূসর

    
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

# Company Products Delivery


from django.core.paginator import Paginator
from django.shortcuts import render
from django.db.models import Q, Sum, Avg
from datetime import datetime
from decimal import Decimal
from .models import ComProductDelivery

def com_product_delivery_list(request):
    # Get search parameters
    search = request.GET.get("q", "")
    start_date = request.GET.get("start_date", "")
    end_date = request.GET.get("end_date", "")
    
    # Base queryset
    deliveries_qs = ComProductDelivery.objects.filter(landlord__com_id=request.user.profile.com_id,
                                                      byear=request.user.profile.byear,
                                                      ).select_related("subhead", "landlord")
    
    # Apply search filter
    if search:
        deliveries_qs = deliveries_qs.filter(
            Q(subhead__sub_name__icontains=search) |
            Q(subhead__sub_code__icontains=search) |
            Q(landlord__LLordID__icontains=search) |
            Q(landlord__LName__icontains=search) |
            Q(delivery_invoice_no__icontains=search) |
            Q(delivery_date__icontains=search) |
            Q(rate_product__icontains=search) |
            Q(quantity__icontains=search)
        )
    
    # Apply date filters
    if start_date:
        try:
            start_date_obj = datetime.strptime(start_date, "%Y-%m-%d").date()
            deliveries_qs = deliveries_qs.filter(delivery_date__gte=start_date_obj)
        except ValueError:
            start_date = ""
    
    if end_date:
        try:
            end_date_obj = datetime.strptime(end_date, "%Y-%m-%d").date()
            deliveries_qs = deliveries_qs.filter(delivery_date__lte=end_date_obj)
        except ValueError:
            end_date = ""
    
    # Calculate grand totals
    totals = deliveries_qs.aggregate(
        total_quantity=Sum('quantity'),
        total_amount=Sum('amount'),
        avg_rate=Avg('rate_product')
    )
    
    # Handle None values
    grand_totals = {
        'quantity': totals['total_quantity'] or Decimal('0'),
        'amount': totals['total_amount'] or Decimal('0'),
        'avg_rate': totals['avg_rate'] or Decimal('0')
    }
    
    # Order and paginate
    deliveries_qs = deliveries_qs.order_by("-id")
    paginator = Paginator(deliveries_qs, 20)
    page_number = request.GET.get("page")
    deliveries_page = paginator.get_page(page_number)
    
    context = {
        "deliveries": deliveries_page,
        "search": search,
        "start_date": start_date,
        "end_date": end_date,
        "grand_totals": grand_totals,
    }
    
    return render(request, 
                  "account/com_product/deliveries/delivery_list.html", 
                  context)
    
def com_product_delivery_create(request):
    if request.method == "POST":
        form = ComProductDeliveryForm(request.POST,user=request.user)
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

# def com_product_delivery_detail(request, pk):
#     delivery = get_object_or_404(
#         ComProductDelivery.objects.select_related('subhead', 'landlord'),
#         pk=pk
#     )

#     return render(
#         request,
#         'account/com_product/deliveries/com_product_delivery_detail.html',
#         {'delivery': delivery}
#     )

from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import inch
from django.http import HttpResponse
from datetime import datetime


def com_product_delivery_detail(request, pk):
    delivery = get_object_or_404(
        ComProductDelivery.objects.select_related('subhead', 'landlord'),
        pk=pk
    )

    # =============================
    # PDF GENERATION
    # =============================
    if request.GET.get("pdf"):

        response = HttpResponse(content_type='application/pdf')
        response['Content-Disposition'] = f'attachment; filename="Delivery_{delivery.delivery_invoice_no}.pdf"'

        doc = SimpleDocTemplate(
            response,
            pagesize=A4,
            rightMargin=40,
            leftMargin=40,
            topMargin=50,
            bottomMargin=50,
        )

        elements = []
        styles = getSampleStyleSheet()

        # Title
        elements.append(Paragraph(
            f"<b>Delivery Invoice #{delivery.delivery_invoice_no}</b>",
            styles["Title"]
        ))
        elements.append(Spacer(1, 20))

        # Delivery Info
        elements.append(Paragraph(
            f"<b>Date:</b> {delivery.delivery_date.strftime('%Y-%m-%d')}",
            styles["Normal"]
        ))
        elements.append(Paragraph(
            f"<b>Deliver For:</b> {delivery.landlord.LName} ({delivery.landlord.LLordID})",
            styles["Normal"]
        ))
        elements.append(Spacer(1, 20))

        # Table
        data = [
            ['Product Code', 'Product Name', 'Qty', 'Rate', 'Amount'],
            [
                delivery.subhead.sub_code,
                delivery.subhead.sub_name,
                f"{delivery.quantity:.2f}",
                f"{delivery.rate_product:.2f}",
                f"{delivery.amount:.2f}",
            ]
        ]

        table = Table(data, colWidths=[1.2*inch, 2*inch, 1*inch, 1*inch, 1*inch])

        table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.grey),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
            ('GRID', (0, 0), (-1, -1), 0.5, colors.black),
            ('ALIGN', (2, 1), (-1, -1), 'RIGHT'),
        ]))

        elements.append(table)
        elements.append(Spacer(1, 30))

        # Generated Date
        elements.append(Paragraph(
            f"Generated On: {datetime.now().strftime('%Y-%m-%d %H:%M')}",
            styles["Normal"]
        ))

        doc.build(elements)

        return response

    return render(
        request,
        'account/com_product/deliveries/com_product_delivery_detail.html',
        {'delivery': delivery}
    )

def com_product_delivery_update(request, pk):
    user_profie = request.user.profile
    user_com_id = user_profie.com_id
    user_byear = user_profie.byear
    
    delivery = get_object_or_404(ComProductDelivery, pk=pk)

    if request.method == "POST":
        form = ComProductDeliveryForm(request.POST, instance=delivery,user=request.user)
        if form.is_valid():
            obj = form.save(commit=False)
            obj.byear = user_byear
            obj.save()  
            return redirect("account:com_product_delivery_list")
    else:
        form = ComProductDeliveryForm(instance=delivery,user=request.user)

    return render(request, "account/com_product/deliveries/delivery_form.html", {
        "form": form,
        "title": "Edit Product Delivery"
    })


def com_product_delivery_delete(request, pk):
    delivery = get_object_or_404(ComProductDelivery, pk=pk)

    if request.method == "POST":
        delivery.delete()
        return redirect("account:com_product_delivery_list")

    return render(request, "account/com_product/deliveries/delivery_confirm_delete.html", {
        "delivery": delivery
    })
    
    
from django.shortcuts import render
from django.db.models import Sum, Avg, Count
from decimal import Decimal
from .models import ComProductDelivery

def com_product_delivery_total_bill(request):
    # Get all deliveries
    deliveries_qs = ComProductDelivery.objects.filter(
        landlord__com_id=request.user.profile.com_id,
        byear=request.user.profile.byear
    ).select_related("subhead", "landlord")
    
    # Calculate overall grand totals
    totals = deliveries_qs.aggregate(
        total_quantity=Sum('quantity'),
        total_amount=Sum('amount'),
        avg_rate=Avg('rate_product')
    )
    
    # Handle None values
    grand_totals = {
        'quantity': totals['total_quantity'] or Decimal('0'),
        'amount': totals['total_amount'] or Decimal('0'),
        'avg_rate': totals['avg_rate'] or Decimal('0')
    }
    
    # Summary by Subhead
    subhead_summary = deliveries_qs.values(
        'subhead__sub_code',
        'subhead__sub_name'
    ).annotate(
        total_quantity=Sum('quantity'),
        total_amount=Sum('amount'),
        avg_rate=Avg('rate_product')
    ).order_by('subhead__sub_code')
    
    # Calculate percentage for each subhead
    total_amount = grand_totals['amount']
    for item in subhead_summary:
        item_total = item['total_amount'] or Decimal('0')
        if total_amount > 0:
            item['percentage'] = (item_total / total_amount) * 100
        else:
            item['percentage'] = Decimal('0')
    
    # Summary by Landlord
    landlord_summary = deliveries_qs.values(
        'landlord__LLordID',
        'landlord__LName'
    ).annotate(
        total_quantity=Sum('quantity'),
        total_amount=Sum('amount'),
        delivery_count=Count('id')
    ).order_by('landlord__LName')
    
    context = {
        "deliveries": deliveries_qs,
        "grand_totals": grand_totals,
        "subhead_summary": subhead_summary,
        "landlord_summary": landlord_summary,
    }    
    
    return render(request, 'account/com_product/deliveries/delivery_total_bill.html', context)

    
    
from django.shortcuts import render, redirect
from django.contrib import messages

from .forms import BasicExpanseOfficeForm
from .models import BasicExpanseOffice
from account.models import UserProfile
from seed_growers.models import SeedProductionInfo
from shareholder.models import BussinessShareInvest
from decimal import Decimal

from decimal import Decimal
from django.db.models import Sum

def basic_expense_list(request):
    user_profile = UserProfile.objects.get(user=request.user)
    user_com_id = user_profile.com_id
    user_byear = user_profile.byear

    # All basic expenses for the company
    basic_expenses_qs = BasicExpanseOffice.objects.filter(com_id=user_com_id,byear=user_byear).order_by('-id')
    
    # Total amount of expenses
    total_amount = basic_expenses_qs.aggregate(total=Sum('amount'))['total'] or Decimal('0')
    
    # BussinessShareInvest 
    
    business_share_investments = BussinessShareInvest.objects.filter(
        landlord__landlord__com_id=user_com_id,byear=user_byear
    ).select_related('landlord')   
    total_interest = business_share_investments.aggregate(total=Sum('total_interest'))['total'] or 0
    

    # Seed production info for landlords in the company
    landlords = Landlord.objects.filter(com_id=user_com_id, category_id=3)
    infos = SeedProductionInfo.objects.filter(person__in=landlords,byear=user_byear).order_by('-id')

    # Total quantity from SeedProductionInfo
    total_quantity = infos.aggregate(total=Sum('quantity'))['total'] or 0
    total_amount_all = total_amount + total_interest
    # Calculate per kg expense safely
    perkg_expense = (total_amount_all / Decimal(total_quantity)) if total_quantity > 0 else Decimal('0')

    
    
    total_amount = basic_expenses_qs.aggregate(total=Sum('amount'))['total'] or 0
    return render(request, 'account/expense/basic_expense_list.html', 
                  {'basic_expenses_qs': basic_expenses_qs,
                   'total_amount': total_amount,
                   'total_interest': total_interest,
                   'total_quantity': total_quantity,
                    'perkg_expense': perkg_expense,
                   })

def basic_expense_office_add(request):
    user_profile = UserProfile.objects.get(user=request.user)
    user_com_id = user_profile.com_id
    user_byear = user_profile.byear
    user_emp_id = user_profile.login_emp

    if request.method == "POST":
        form = BasicExpanseOfficeForm(request.POST)

        if form.is_valid():
            BasicExpanseOffice.objects.create(
                subhead=form.cleaned_data.get("subhead"),
                amount=form.cleaned_data.get("amount"),
                remarks=form.cleaned_data.get("remarks"),
                com_id=user_com_id,
                byear=user_byear,
                emp_id=user_emp_id,
            )

            messages.success(request, "Basic expense added successfully!")
            return redirect("account:basic_expense_list")

    else:
        form = BasicExpanseOfficeForm()

    return render(
        request,
        "account/expense/basic_expense_form.html",
        {"form": form}
    )
     


def basic_expanse_office_edit(request, pk):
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

    return render(
        request,
        "account/expense/basic_expense_form.html",
        {
            "form": form,
            "expense": expense
        }
    )

def basic_expanse_office_delete(request, pk):
    basic_expense = get_object_or_404(BasicExpanseOffice, pk=pk)
    if request.method == 'POST':
        basic_expense.delete()
        messages.success(request, "Basic expense deleted successfully!")
        return redirect('account:basic_expense_list')   
    return render(request, 'account/expense/basic_expense_confirm_delete.html', {'basic_expense': basic_expense}) 


from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.utils import timezone
from django.contrib import messages
from django.db import models
from .models import EmpPermition
from account.models import Byear, UserProfile  # Adjust import based on your actual app structure
from datetime import timedelta
def abc (request):
    return 
    
    
@login_required
def emp_permition_create(request):
    # Get all employees and B years for dropdowns
    user_profile = request.user.profile
    user_com_id = user_profile.com_id
    user_byear = user_profile.byear
    
    employees = UserProfile.objects.filter(com_id=user_com_id).select_related('login_emp')
    b_years = Byear.objects.filter(com_id=user_com_id)
    
    # Get current time
    now = timezone.now()
    
    # Default values for start and end times
    start_value = now
    end_value = now + timedelta(hours=1)  # Default 1 hour from now
    
    # Handle POST request
    if request.method == 'POST':
        employee_id = request.POST.get('employee')
        b_year = request.POST.get('b_year')  # This is the byear string value
        start_time = request.POST.get('start_time')
        end_time = request.POST.get('end_time')
        
        # Convert string to datetime
        try:
            # Handle different datetime formats
            if start_time:
                start_time = timezone.datetime.fromisoformat(start_time.replace('T', ' '))
            if end_time:
                end_time = timezone.datetime.fromisoformat(end_time.replace('T', ' '))
            
            # Make them timezone aware
            start_time = timezone.make_aware(start_time) if not timezone.is_aware(start_time) else start_time
            end_time = timezone.make_aware(end_time) if not timezone.is_aware(end_time) else end_time
            td= end_time - start_time
            # Get the related objects
            employee = get_object_or_404(UserProfile, id=employee_id)
            
            # Get Byear using the string primary key
            byear = get_object_or_404(Byear, byear=b_year)  # Using byear field as primary key
            
            # Check if permission already exists
            permission, created = EmpPermition.objects.update_or_create(
                employee_id=employee,                
                defaults={
                    'byear': byear,                    
                    'start_time': start_time,
                    'end_time': end_time,
                    'time_duration': td,
                }
            )               
            
                        
            if created:
                messages.success(request, 'Permission created successfully!')
            else:
                messages.success(request, 'Permission updated successfully!')
            
            return redirect('account:emp_permition_create')
            
        except (ValueError, TypeError, AttributeError) as e:
            messages.error(request, f'Error creating permission: {str(e)}')
    
    # Get all permissions for display (last 20)
    timeDuration = EmpPermition.objects.all().select_related(
        'employee_id__login_emp', 
        'byear'
    ).order_by('-start_time')[:20]
    
    # Get current active permission (if any)
    current_permit = EmpPermition.objects.filter(
        start_time__lte=now,
        end_time__gte=now
    ).first()
    
    # Create context dictionary with all required variables
    context = {
        'employees': employees,
        'b_years': b_years,
        'current_permit': current_permit,
        'timeDuration': timeDuration,
        'now': now,
        'start_value': start_value,
        'end_value': end_value,
        'user': request.user,
    }
    
    return render(request, "account/block/emp_byear_permit.html", context)

# from django.shortcuts import render, redirect
# from .forms import VehicleVisitForm
# from PIL import Image
# import pytesseract

# def vehicle_visit_view(request):
#     if request.method == 'POST':
#         form = VehicleVisitForm(request.POST, request.FILES)
#         if form.is_valid():
#             image_file = request.FILES['number_plate_image']  # ফাইল আপলোড
#             image = Image.open(image_file)
#             extracted_text = pytesseract.image_to_string(image).strip()
#             form.instance.number_plate_image = extracted_text
#             form.save()
#             return redirect('account:vehicle_visit_list_view')
#     else:
#         form = VehicleVisitForm()
#     return render(request, 'account/vehicle/vehicle_visit.html', {'form': form})

# from django.shortcuts import render
# from .models import VehicleVisit

# def vehicle_visit_list(request):
#     visits = VehicleVisit.objects.all().order_by('-visit_time')
#     return render(request, 'account/vehicle/vehicle_visit_list.html', {'visits': visits})


# views.py
from django.shortcuts import render, redirect
from .forms import HVarietyForm
from .models import HVariety


def add_hvariety(request):
    """
    Create a new variety
    """

    user_profile = request.user.profile
    user_company = user_profile.com_id   # must be Company object

    if request.method == 'POST':
        form = HVarietyForm(request.POST)

        if form.is_valid():
            obj = form.save(commit=False)

            # ---------------------------
            # SAFE AUTO GENERATE ID
            # ---------------------------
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

            # assign company
            obj.company = user_company

            obj.save()
            return redirect('account:hvariety_list')

    else:
        form = HVarietyForm()

    return render(request, 'account/hvariety/hvariety_form.html', {'form': form})


def hvariety_list(request):
    varieties = HVariety.objects.all()
    return render(request, 'account/hvariety/hvariety_list.html', {'varieties': varieties})

def edit_hvariety(request, pk):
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
    variety = get_object_or_404(HVariety, pk=pk)
    if request.method == 'POST':
        variety.delete()
        return redirect('account:hvariety_list')
    return render(request, 'account/hvariety/hvariety_confirm_delete.html', {'variety': variety})  


def mrr_create(request):
    if request.method == 'POST':
        form = MRRForm(request.POST)
        if form.is_valid():
            mrr = form.save(commit=False)
            # Auto-generate mrr_no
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


from django.http import JsonResponse
from decimal import Decimal

def mrr_calc_ajax(request):

    try:
        qty = Decimal(request.GET.get('qty', 0))
        rate = Decimal(request.GET.get('rate', 0))
    except:
        qty = Decimal(0)
        rate = Decimal(0)

    total = qty * rate

    return JsonResponse({
        'total_price': float(total)
    })
    
def mrr_list(request):
    mrrs = MRR.objects.all()    
    return render(request, 'account/mrr/mrr_list.html', {'mrrs': mrrs})



from django.shortcuts import render, redirect, get_object_or_404
from .models import ImediateDueBill
from .forms import ImediateDueBillForm
from django.db.models import Sum

# LIST
def immediate_duebill_list(request):
    bills = ImediateDueBill.objects.filter(status='pending').order_by('-id')
    company_total = bills.filter(category="COM",status='pending').aggregate(
        total=Sum("amount")
    )["total"] or 0

    cg_total = bills.filter(category="CG",status='pending').aggregate(
        total=Sum("amount")
    )["total"] or 0

    grand_total = company_total + cg_total


    context = {
        "bills": bills,
        "company_total": company_total,
        "cg_total": cg_total,
        "grand_total": grand_total,
    }
    
    return render(request, 'account/expense/immedite/list.html', context)



# CREATE
def immedite_duebill_create(request):
    if request.method == "POST":
        form = ImediateDueBillForm(request.POST)

        if form.is_valid():
            form.save()
            return redirect('account:immediate_duebill_list')
    else:
        form = ImediateDueBillForm()
    return render(request, 'account/expense/immedite/create.html', {
        'form': form
    })



# UPDATE
def immedite_duebill_update(request, id):
    bill = get_object_or_404(
        ImediateDueBill,
        id=id
    )
    if request.method == "POST":
        form = ImediateDueBillFormUpdate(
            request.POST,
            instance=bill
        )
        if form.is_valid():
            form.save()
            messages.success(
                request,
                "Immediate Due Bill updated successfully."
            )
            return redirect('account:immediate_duebill_list')
    else:
        form = ImediateDueBillFormUpdate(
            instance=bill
        )
    return render(request,'account/expense/immedite/update.html',{
        'form':form
    })



# DELETE
def immedite_duebill_delete(request,id):
    bill = get_object_or_404(
        ImediateDueBill,
        id=id
    )
    if request.method=="POST":
        bill.delete()
        return redirect('account:immediate_duebill_list')
    return render(
        request,
        'account/expense/immedite/delete.html',
        {'bill':bill}
    )

from django.shortcuts import render
from django.db.models import Sum, Avg, Max, Count
from .models import ImediateDueBill
from datetime import datetime, timedelta

def immediate_duebill_report(request):
    """Generate report for immediate due bills"""
    
    # Base queryset
    queryset = ImediateDueBill.objects.all()
    
    # Apply filters if provided
    start_date = request.GET.get('start_date')
    end_date = request.GET.get('end_date')
    vendor = request.GET.get('vendor')
    
    if start_date:
        queryset = queryset.filter(payable_date__gte=start_date)
    if end_date:
        queryset = queryset.filter(payable_date__lte=end_date)
    if vendor:
        queryset = queryset.filter(vendor__icontains=vendor)
    
    # Calculate statistics
    total_bills = queryset.count()
    total_amount = queryset.aggregate(Sum('amount'))['amount__sum'] or 0
    average_amount = queryset.aggregate(Avg('amount'))['amount__avg'] or 0
    highest_amount = queryset.aggregate(Max('amount'))['amount__max'] or 0
    
    # Prepare chart data
    # Group by payable_date for the chart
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