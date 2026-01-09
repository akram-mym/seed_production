from datetime import datetime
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
    LandlordForm
)


from django.contrib.admin.views.decorators import staff_member_required
from django.apps import apps
from django.shortcuts import render, redirect
from django.contrib import messages
from django.conf import settings
from django.db import connection
import os
from django.core import serializers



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

    app_models = apps.get_app_config('seeddealer').get_models()
    model_names = [model.__name__ for model in app_models]

    if request.method == 'POST':

        input_pin = request.POST.get("pin")
        model_name = request.POST.get("model_name")

        # PIN CHECK
        if input_pin != str(settings.DANGEROUS_TOOLS_PIN):
            messages.error(request, "❌ Wrong PIN! Action blocked.")
            return redirect('account:dangerous_tools')

        Model = apps.get_model('seeddealer', model_name)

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
from datetime import datetime

from .models import Company, Employee_Info, UserProfile
from myapp.models import Budget

@login_required(login_url='account:user_login')
def dashboard(request):
    """
    Main dashboard view showing overview statistics and charts
    """

    user = request.user

    # Get or create profile
    user_profile, created = UserProfile.objects.get_or_create(user=user)

    context = {
        'user_profile': user_profile,
        'total_budget': Budget.objects.aggregate(
            total=Sum('amount')
        )['total'] or 0,

        'total_company': Company.objects.count(),
        'total_employee': Employee_Info.objects.count(),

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
    q = request.GET.get('q', '').strip()
    category_id = request.GET.get('category', '')
    page_number = request.GET.get('page')

    landlords = Landlord.objects.select_related('category')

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

def user_login(request):
    if request.method == 'POST':
        username = request.POST.get('username')
        password = request.POST.get('password')
        user = authenticate(request, username=username, password=password)
        if user:
            login(request, user)
            messages.success(request, f"Welcome {user.username}!")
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
from .forms import  UserUpdateForm, UserProfileForm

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
        categories = Category.objects.filter(com_id=company_id).order_by('catagory')
        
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
    blocks = BlockName.objects.all()
    return render(request, 'account/person/block_list.html', {'blocks': blocks})

@login_required
def block_create(request):
    if request.method == 'POST':
        form = BlockNameForm(request.POST, user=request.user)
        if form.is_valid():
            block = form.save(commit=False)
            last_block = BlockName.objects.order_by('-b_id').first()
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
def current_block_add(request):
    """
    Add a new block for the current logged-in user.
    Initial values like blockid, byear, PerDecimal are auto-filled
    from the user's profile.
    """
    if request.method == 'POST':
        form = UserProfileForm(request.POST, user=request.user)
        if form.is_valid():
            form.save()
            messages.success(request, "Record added successfully!")
            return redirect('account:current_block_list')
        else:
            messages.error(request, "Please correct the errors below.")
    else:
        form = UserProfileForm(user=request.user)

    context = {
        'form': form
    }
    return render(request, 'account/block/current_block_form.html', context)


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
    items = Byear.objects.all().order_by('byear')
    print("checking byear items:", items)
    return render(request, 'account/block/byear_list.html', {'years': items})

@login_required
def byear_add(request):
    if request.method == 'POST':
        form = ByearForm(request.POST, user=request.user)
        if form.is_valid():
            byear = form.save(commit=False)

            # Fix: assign com_id as string, not Company object
            if hasattr(request.user, 'profile') and hasattr(request.user.profile, 'com_id'):
                byear.com_id = request.user.profile.com_id.com_id  # ✅ string

            byear.save()
            messages.success(request, "Year created successfully.")
            return redirect('account:byear_list')
    else:
        form = ByearForm(user=request.user)

    return render(request, 'account/block/byear_form.html', {'form': form})

@login_required
def byear_edit(request, pk):
    obj = get_object_or_404(Byear, pk=pk)

    if request.method == 'POST':
        form = ByearForm(request.POST, instance=obj, user=request.user)
        if form.is_valid():
            byear = form.save(commit=False)
            
            # Fix for com_id: make sure it's string, not Company object
            if hasattr(request.user, 'profile') and hasattr(request.user.profile, 'com_id'):
                byear.com_id = request.user.profile.com_id.com_id  # ✅ string value

            byear.save()
            messages.success(request, "Year updated successfully.")
            return redirect('account:byear_list')
    else:
        form = ByearForm(instance=obj, user=request.user)

    return render(request, 'account/block/byear_form.html', {'form': form})

@login_required
def byear_delete(request, pk):
    obj = get_object_or_404(Byear, pk=pk)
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
    employees = Employee_Info.objects.all().order_by('em_Name')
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
def employee_form(request, pk=None):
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
        form = EmployeeInfoForm(request.POST, instance=employee, user=request.user)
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
    profiles = UserProfile.objects.all().order_by('-created_at')
    return render(request, 'account/block/userprofile_list.html', {'profiles': profiles})

#======================
# Add new UserProfile
#======================
@login_required
def userprofile_add(request):
    if request.method == 'POST':
        form = UserProfileForm(request.POST, request.FILES, user=request.user)
        if form.is_valid():
            form.save()
            messages.success(request, "User profile added successfully!")
            return redirect('account:userprofile_list')
    else:
        form = UserProfileForm(user=request.user)

    return render(request, 'account/block/userprofile_form.html', {'form': form, 'title': 'Add UserProfile'})

#======================
# Edit existing UserProfile
#======================
@login_required
def userprofile_edit(request, pk):
    profile = get_object_or_404(UserProfile, pk=pk)

    if request.method == 'POST':
        form = UserProfileForm(request.POST, request.FILES, instance=profile, user=request.user)
        if form.is_valid():
            form.save()
            messages.success(request, "User profile updated successfully!")
            return redirect('account:userprofile_list')
    else:
        form = UserProfileForm(instance=profile, user=request.user)

    return render(
        request,
        'account/block/userprofile_form.html',
        {'form': form, 'title': 'Edit UserProfile'}
    )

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
    com_id = user_profile.com_id
    b_id = getattr(user_profile, 'blockid', None)
    if not b_id:
        return render(request, 'account/landlord/error.html', {'message': 'Block ID not set for your profile.'})

    if request.method == 'POST':
        form = LandlordForm(request.POST, request.FILES, user=request.user)
        if form.is_valid():
            landlord = form.save(commit=False)
            category_obj = form.cleaned_data['category']
            cat_id = category_obj.catagory_id if category_obj else '00'
            landlord.LLordID = generate_LLordID(com_id, b_id, cat_id)
            landlord.com_id = com_id
            landlord.b_id = b_id
            landlord.save()
            return redirect('account:landlord_list')
    else:
        form = LandlordForm(user=request.user)

    return render(request, 'account/landlord/add_edit_landlord.html', {'form': form, 'title': 'Add Landlord'})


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
        'title': 'Edit Landlord'
    })




# Landlord list
def landlord_list(request):
    landlords = Landlord.objects.all()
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



        
        
    
    
    
    
    