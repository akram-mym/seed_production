from time import timezone
from django.shortcuts import render, get_object_or_404, redirect
from django.contrib import messages
from .models import Zilla
from .forms import FarmerProductFormSet, SeedDealerDocumentForm, ZillaForm

# Helper function to generate next zilla code
def get_next_zilla_code():
    last_zilla = Zilla.objects.order_by('-zilla_code').first()
    if last_zilla and last_zilla.zilla_code.startswith('Z'):
        try:
            next_number = int(last_zilla.zilla_code[1:]) + 1
            return f"Z{next_number:03}"
        except ValueError:
            pass
    return "Z001"


# List all Zillas
def zilla_list(request):
    zillas = Zilla.objects.all().order_by('name')
    return render(request, 'seeddealer/zilla_upzilla/zilla_list.html', {'zillas': zillas})



# Create new Zilla
def zilla_create(request):
    next_code = get_next_zilla_code()  # auto-generate next Zilla code
    if request.method == 'POST':
        form = ZillaForm(request.POST)
        if form.is_valid():
            zilla = form.save(commit=False)
            zilla.zilla_code = next_code
            zilla.save()
            messages.success(request, f'Zilla "{zilla.name}" created successfully.')
            return redirect('seeddealer:zilla_list')
    else:
        form = ZillaForm()

    return render(request, 'seeddealer/zilla_upzilla/zilla._form.html', {
        'form': form,
        'title': 'Create Zilla',
        'next_code': next_code
    })



# Update existing Zilla
def zilla_update(request, pk):
    # Get the Zilla instance by primary key (zilla_code is string PK)
    zilla = get_object_or_404(Zilla, pk=pk)
    
    if request.method == 'POST':
        # Bind form to POST data and instance
        form = ZillaForm(request.POST, instance=zilla)
        if form.is_valid():
            form.save()
            messages.success(request, f'Zilla "{zilla.name}" updated successfully.')
            return redirect('seeddealer:zilla_list')  # match your URL namespace
    else:
        # Initial form for GET
        form = ZillaForm(instance=zilla)
    
    # next_code is only relevant for create, not edit
    context = {
        'form': form,
        'title': 'Edit Zilla',
        'next_code': zilla.zilla_code  # optional; template will ignore if instance.pk exists
    }
    return render(request, 'seeddealer/zilla_upzilla/zilla._form.html', context)


# Delete Zilla
def zilla_delete(request, pk):
    zilla = get_object_or_404(Zilla, pk=pk)
    if request.method == 'POST':
        zilla.delete()
        messages.success(request, f'Zilla "{zilla.name}" deleted successfully.')
        return redirect('seeddealer:zilla_list')
    return render(request, 'seeddealer/zilla_upzilla/zilla_confirm_delete.html', {'zilla': zilla})


# Similar views can be created for Upazila following the same pattern.
from django.shortcuts import render, get_object_or_404, redirect
from django.contrib import messages
from .models import Upazila
from .forms import UpazilaForm

# Helper to generate next Upazila code
def get_next_upazila_code(zilla):
    """
    Generate the next Upazila code for a given Zilla.
    Format: <ZillaCode>U<NNN>
    Example: Z001U001, Z001U002
    """
    # Get last upazila for this Zilla
    last_upazila = Upazila.objects.filter(zilla=zilla).order_by('-upa_code').first()

    if last_upazila:
        # Extract numeric part after 'U'
        try:
            last_number = int(last_upazila.upa_code.split('U')[-1])
            next_number = last_number + 1
        except ValueError:
            next_number = 1
    else:
        next_number = 1

    # Combine Zilla code + U + next_number
    return f"{zilla.zilla_code}U{next_number:03}"



# List view
def upazila_list(request):
    upazilas = Upazila.objects.select_related('zilla').all().order_by('name')
    return render(request, 'seeddealer/zilla_upzilla/upazila_list.html', {'upazilas': upazilas})


# Create view
def upazila_create(request):
    if request.method == 'POST':
        form = UpazilaForm(request.POST)
        if form.is_valid():
            upazila = form.save(commit=False)
            # Generate Upazila code based on selected Zilla
            upazila.upa_code = get_next_upazila_code(upazila.zilla)
            upazila.save()
            messages.success(request, f'Upazila "{upazila.name}" created successfully.')
            return redirect('seeddealer:upazila_list')
    else:
        form = UpazilaForm()
    
    # Optional: if you want to show next_code dynamically, you need JS or select default Zilla
    next_code = None
    if form.initial.get('zilla'):
        zilla_instance = form.initial.get('zilla')
        next_code = get_next_upazila_code(zilla_instance)

    return render(request, 'seeddealer/zilla_upzilla/upazila_form.html', {
        'form': form,
        'title': 'Create Upazila',
        'next_code': next_code
    })


# Update view
def upazila_update(request, pk):
    upazila = get_object_or_404(Upazila, pk=pk)
    if request.method == 'POST':
        form = UpazilaForm(request.POST, instance=upazila)
        if form.is_valid():
            form.save()
            messages.success(request, f'Upazila "{upazila.name}" updated successfully.')
            return redirect('seeddealer:upazila_list')
    else:
        form = UpazilaForm(instance=upazila)
    return render(request, 'seeddealer/zilla_upzilla/upazila_form.html', {
        'form': form,
        'title': 'Edit Upazila',
        'next_code': upazila.upa_code  # ignored in edit
    })


# Delete view
def upazila_delete(request, pk):
    upazila = get_object_or_404(Upazila, pk=pk)
    if request.method == 'POST':
        upazila.delete()
        messages.success(request, f'Upazila "{upazila.name}" deleted successfully.')
        return redirect('seeddealer:upazila_list')
    return render(request, 'seeddealer/zilla_upzilla/upazila_confirm_delete.html', {'upazila': upazila})


from .models import Zilla, Upazila

def search_list_upazila(request, zilla_id):
    zilla_code=zilla_id
    zilla = get_object_or_404(Zilla, pk=zilla_code)
    upazilas = Upazila.objects.filter(zilla=zilla).order_by('name')    
    
    return render(request, 'seeddealer/zilla_upzilla/upazila_by_zilla.html', {'zilla': zilla, 'upazilas': upazilas})
def search_upazila(request):
    query = request.GET.get('q', '')
    upazilas = []

    if query:
        upazilas = Upazila.objects.filter(name__icontains=query).select_related('zilla')

    context = {
        'query': query,
        'upazilas': upazilas,
    }
    return render(request, 'seeddealer/zilla_upzilla/search_upazila.html', context)
def search_zila(request):
    query = request.GET.get('q', '')
    zillas = []

    if query:
        zillas = Zilla.objects.filter(name__icontains=query)

    context = {
        'query': query,
        'zillas': zillas,
    }
    return render(request, 'seeddealer/zilla_upzilla/search_zilla.html', context)

# views.py

from django.http import JsonResponse
from .models import Upazila
def ajax_load_upazilas(request):
    zilla_code = request.GET.get('zilla_code')
    upazilas = Upazila.objects.filter(zilla_id=zilla_code).order_by('name')
    data = [{'code': u.upa_code, 'name': u.name} for u in upazilas]
    return JsonResponse(data, safe=False)




from account.models import Employee_Info, UserProfile
# farmer_list view
from django.shortcuts import render, get_object_or_404, redirect
from django.contrib import messages
from .models import Farmer
from .forms import FarmerForm

# List view - only for logged-in user's company

from django.core.paginator import Paginator
from django.db.models import Q
from django.http import JsonResponse

def farmer_list(request):
    zillas = Zilla.objects.all().order_by('name')
    upazilas = Upazila.objects.all().order_by('name')
    user_profile = get_object_or_404(UserProfile, user=request.user)
    logged_com_id = user_profile.com_id
    
    farmers = Farmer.objects.filter(com_id=logged_com_id)

    # Filters
    if request.GET.get('zilla'):
        farmers = farmers.filter(upazila__zilla__zilla_code=request.GET['zilla'])
    if request.GET.get('upazila'):
        farmers = farmers.filter(upazila__upa_code=request.GET['upazila'])
    if request.GET.get('q'):
        q = request.GET['q']
        farmers = farmers.filter(Q(name__icontains=q) | Q(mobile__icontains=q))

    # Pagination
    paginator = Paginator(farmers.order_by('-pk'), 10)
    page_number = request.GET.get('page')
    farmers = paginator.get_page(page_number)

    return render(request, 'seeddealer/farmer/farmer_list.html', {
        'farmers': farmers,
        'zillas': zillas,
        'upazilas': upazilas,
    })


from django.http import JsonResponse
from .models import Farmer

def farmer_inline_update(request):
    if request.method == 'POST':
        pk = request.POST.get('pk')
        field = request.POST.get('field')
        value = request.POST.get('value')

        if not pk or not field:
            return JsonResponse({'status': 'error', 'msg': 'Missing data'})

        try:
            farmer = Farmer.objects.get(pk=pk)
        except Farmer.DoesNotExist:
            return JsonResponse({'status': 'error', 'msg': 'Farmer not found'})

        if field in ['name', 'mobile']:
            setattr(farmer, field, value.title())
            farmer.save()

        return JsonResponse({'status': 'ok'})



def load_upazilas(request):
    """
    Return a JSON list of upazilas for the given zilla_code.
    Used for dynamic dropdown in Farmer form.
    """
    zilla_code = request.GET.get('zilla_id')
    if not zilla_code:
        return JsonResponse([], safe=False)

    upazilas = Upazila.objects.filter(zilla__zilla_code=zilla_code).order_by('name')
    data = [{'id': u.upa_code, 'name': u.name} for u in upazilas]

    return JsonResponse(data, safe=False)

# Create view
def farmer_create(request):
    user_profile = get_object_or_404(UserProfile, user=request.user)
    logged_com_id = user_profile.com_id
    logged_emp_id = user_profile.login_emp

    try:
        logged_emp = Employee_Info.objects.get(
            em_Id=logged_emp_id,
            com_id=logged_com_id
        )
    except Employee_Info.DoesNotExist:
        messages.error(request, "Logged employee info not found.")
        return redirect('seeddealer:farmer_list')

    zillas = Zilla.objects.all().order_by('name')
    selected_upazila_id = ''

    if request.method == 'POST':
        zilla_code = request.POST.get('zilla')
        form = FarmerForm(request.POST, zilla_code=zilla_code)

        if form.is_valid():
            farmer = form.save(commit=False)
            farmer.com_id = logged_com_id
            farmer.created_by = logged_emp

            # Generate farmer_code
            upa_code = farmer.upazila.upa_code

            last_farmer = Farmer.objects.filter(
                com_id=logged_com_id,
                upazila=farmer.upazila
            ).order_by('-farmer_code').first()

            next_number = 1
            if last_farmer:
                try:
                    last_number = int(last_farmer.farmer_code[-4:])
                    next_number = last_number + 1
                except ValueError:
                    pass

            farmer.farmer_code = f"{logged_com_id}{upa_code}F{next_number:04}"
            farmer.save()

            messages.success(request, f'Farmer "{farmer.name}" created successfully.')
            return redirect('seeddealer:farmer_list')
        else:
            selected_upazila_id = request.POST.get('upazila')
    else:
        form = FarmerForm()

    return render(request, 'seeddealer/farmer/farmer_form.html', {
        'form': form,
        'title': 'Add Farmer',
        'zillas': zillas,
        'selected_upazila_id': selected_upazila_id
    })



# Update view
def farmer_update(request, pk):
    user_profile = get_object_or_404(UserProfile, user=request.user)
    logged_com_id = user_profile.com_id  # Assuming user_profile has com_id field
    farmer = get_object_or_404(Farmer, pk=pk, com_id=logged_com_id)
    if request.method == 'POST':
        form = FarmerForm(request.POST, instance=farmer)
        if form.is_valid():
            form.save()
            messages.success(request, f'Farmer "{farmer.name}" updated successfully.')
            return redirect('seeddealer:farmer_list')
    else:
        form = FarmerForm(instance=farmer)

    return render(request, 'seeddealer/farmer/farmer_form.html', {
        'form': form,
        'title': 'Edit Farmer'
    })


# Delete view
def farmer_delete(request, pk):
    user_profile = get_object_or_404(UserProfile, user=request.user)
    logged_com_id = user_profile.com_id  # Assuming user_profile has com_id field
    farmer = get_object_or_404(Farmer, pk=pk, com_id=logged_com_id)
    if request.method == 'POST':
        farmer.delete()
        messages.success(request, f'Farmer "{farmer.name}" deleted successfully.')
        return redirect('seeddealer:farmer_list')
    return render(request, 'seeddealer/farmer/confirm_delete.html', {'farmer': farmer})


from django.shortcuts import render, redirect, get_object_or_404
from .forms import FarmerProductDetailForm
from .models import FarmerProductDetail, Farmer
from account.models import UserProfile

def farmer_production_detail_create(request):
    user_profile = get_object_or_404(UserProfile, user=request.user)
    company_id = user_profile.com_id  # logged-in user's company

    if request.method == 'POST':
        form = FarmerProductDetailForm(request.POST)
        if form.is_valid():
            product_detail = form.save(commit=False)
            product_detail.com_id = company_id  # auto assign company
            product_detail.save()
            return redirect('seeddealer:farmer_production_detail_list')
    else:
        form = FarmerProductDetailForm()

    return render(request, 'seeddealer/farmer_production_detail/form.html', {
        'form': form,
        'title': 'Add Farmer Product Detail'
    })
def farmer_production_detail_list(request):
    user_profile = get_object_or_404(UserProfile, user=request.user)
    company = user_profile.com_id

    products = FarmerProductDetail.objects.filter(com_id=company)
    return render(request, 'seeddealer/farmer_production_detail/list.html', {'products': products})

# def farmer_production_detail_update(request, farmer_code):
#     user_profile = get_object_or_404(UserProfile, user=request.user)
#     company = user_profile.com_id

#     product_detail = get_object_or_404(FarmerProductDetail, farmer=farmer_code, com_id=company)

#     if request.method == 'POST':
#         form = FarmerProductDetailForm(request.POST, instance=product_detail)
#         if form.is_valid():
#             form.save()
#             return redirect('seeddealer:farmer_production_detail_list')
#     else:
#         form = FarmerProductDetailForm(instance=product_detail)

#     return render(request, 'seeddealer/farmer_production_detail/form.html', {
#         'form': form,
#         'title': 'Edit Farmer Product Detail'
#     })    
    
from django.forms import inlineformset_factory
from django.shortcuts import render, get_object_or_404, redirect
from django.db import transaction
from django.contrib import messages
from .models import Farmer, FarmerProductDetail
from .forms import FarmerProductDetailForm  # Assuming you have this form defined somewhere

# FormSet factory definition
FarmerProductFormSet = inlineformset_factory(
    Farmer,                      # parent model
    FarmerProductDetail,         # child model
    form=FarmerProductDetailForm, # your ModelForm
    extra=1,                     # number of empty forms to display
    can_delete=True,             # allow deleting existing products
    fields='__all__'             # explicitly specify fields if needed
)

def farmer_production_detail_update(request, farmer_code):
    # Get the farmer object
    farmer = get_object_or_404(Farmer, farmer_code=farmer_code)
    
    # Get user profile if you need company filtering
    try:
        user_profile = UserProfile.objects.get(user=request.user)
        com_id = user_profile.com_id
    except UserProfile.DoesNotExist:
        com_id = None
        messages.warning(request, "User profile not found. Some features may be limited.")

    if request.method == 'POST':
        formset = FarmerProductFormSet(
            request.POST,
            request.FILES,  # Include if you have file uploads
            instance=farmer,
            queryset=FarmerProductDetail.objects.filter(farmer=farmer, com_id=com_id) if com_id else FarmerProductDetail.objects.filter(farmer=farmer)
        )
        
        if formset.is_valid():
            try:
                with transaction.atomic():  # Ensure database consistency
                    instances = formset.save(commit=False)
                    
                    # Set company_id for new and updated instances
                    for instance in instances:
                        if com_id:  # Only set if com_id exists
                            instance.com_id = com_id
                        instance.save()
                    
                    # Handle deleted instances
                    for deleted_instance in formset.deleted_objects:
                        deleted_instance.delete()
                    
                    # Save many-to-many relations if any
                    formset.save_m2m()
                    
                    messages.success(request, f'Production details for {farmer.name} updated successfully!')
                    return redirect('seeddealer:farmer_production_detail_list')
                    
            except Exception as e:
                messages.error(request, f'Error updating production details: {str(e)}')
        else:
            messages.error(request, 'Please correct the errors below.')
    else:
        # GET request - initialize formset
        formset = FarmerProductFormSet(
            instance=farmer,
            queryset=FarmerProductDetail.objects.filter(farmer=farmer, com_id=com_id) if com_id else FarmerProductDetail.objects.filter(farmer=farmer)
        )

    return render(request, 'seeddealer/farmer_production_detail/detail_formset.html', {
        'formset': formset,
        'farmer': farmer,
        'title': f'Update Production Details for {farmer.name}',
        'com_id': com_id  # Optional: pass to template if needed
    })
    
    # In your view.py
from django.shortcuts import render, get_object_or_404, redirect
from .forms import FarmerProductFormSet
from .models import Farmer

def update_production_details(request, farmer_code):
    farmer = get_object_or_404(Farmer, farmer_code=farmer_code)
    user_profile = UserProfile.objects.get(user=request.user)
    com_id = user_profile.com_id

    if request.method == 'POST':
        formset = FarmerProductFormSet(request.POST, instance=farmer)

        # Ensure com_id for all forms
        for form in formset:
            if 'com_id' in form.fields:
                if form.is_bound and not form.data.get(f'{form.prefix}-com_id'):
                    form.data = form.data.copy()
                    form.data[f'{form.prefix}-com_id'] = com_id

        if formset.is_valid():
            instances = formset.save(commit=False)
            for instance in instances:
                if not instance.com_id:
                    instance.com_id = com_id
                instance.save()
            formset.save_m2m()
            messages.success(request, 'Production details updated successfully!')
            return redirect('seeddealer:farmer_production_detail_list')
    else:
        formset = FarmerProductFormSet(instance=farmer)
        for form in formset:
            if 'com_id' in form.fields and not form.initial.get('com_id'):
                form.initial['com_id'] = com_id

    context = {
        'formset': formset,
        'farmer': farmer,
        'title': 'Update Production Details',
        'com_id': com_id
    }
    return render(request, 'seeddealer/farmer_production_detail/farmer_product_form.html', context)


from django.shortcuts import render, redirect
from django.contrib.auth.decorators import login_required
from django.db.models import Count
from django.db.models.functions import TruncMonth
from django.db.models import Max
from .forms import SeedDealerForm
from .models import SeedDealer
@login_required
def seeddealer_dashboard(request):
    user_profile = UserProfile.objects.get(user=request.user)
    com_id = user_profile.com_id

    # -----------------------------
    # 1. SeedDealer count by Zilla
    # -----------------------------
    zilla_data = (
        SeedDealer.objects
        .filter(com_id=com_id, is_deleted=False)
        .values('upazila__zilla__name')
        .annotate(total=Count('seeddealer_code'))
        .order_by('upazila__zilla__name')
    )

    zilla_labels = [z['upazila__zilla__name'] for z in zilla_data]
    zilla_counts = [z['total'] for z in zilla_data]

    # -----------------------------
    # 2. SeedDealer count by Upazila
    # -----------------------------
    upazila_data = (
        SeedDealer.objects
        .filter(com_id=com_id, is_deleted=False)
        .values('upazila__name')
        .annotate(total=Count('seeddealer_code'))
        .order_by('upazila__name')
    )

    upazila_labels = [u['upazila__name'] for u in upazila_data]
    upazila_counts = [u['total'] for u in upazila_data]

    # -----------------------------
    # 3. Monthly SeedDealer creation
    # -----------------------------
    monthly_data = (
        SeedDealer.objects
        .filter(com_id=com_id, is_deleted=False)
        .annotate(month=TruncMonth('created_at'))
        .values('month')
        .annotate(total=Count('seeddealer_code'))
        .order_by('month')
    )

    month_labels = [
        m['month'].strftime('%b %Y') for m in monthly_data if m['month']
    ]
    month_counts = [m['total'] for m in monthly_data]

    return render(request, 'seeddealer/seeddealer/seeddealer_dashboard.html', {
        'zilla_labels': zilla_labels,
        'zilla_counts': zilla_counts,
        'upazila_labels': upazila_labels,
        'upazila_counts': upazila_counts,
        'month_labels': month_labels,
        'month_counts': month_counts,
    })



from django.db.models import Q

@login_required
def seeddealer_list(request):
    user_profile = UserProfile.objects.get(user=request.user)
    com_id = user_profile.com_id

    query = request.GET.get('q')
    zilla_id = request.GET.get('zilla')
    upazila_id = request.GET.get('upazila')

    seeddealers = SeedDealer.objects.filter(
        com_id=com_id,
        is_deleted=False
    )

    if query:
        seeddealers = seeddealers.filter(
            Q(seeddealer_code__icontains=query) |
            Q(proprietor__icontains=query) |
            Q(mobile__icontains=query)
        )

    if zilla_id:
        seeddealers = seeddealers.filter(upazila__zilla_id=zilla_id)

    if upazila_id:
        seeddealers = seeddealers.filter(upazila_id=upazila_id)

    seeddealers = seeddealers.select_related(
        'upazila', 'upazila__zilla'
    )
    zillas = Zilla.objects.all()
    return render(request, 'seeddealer/seeddealer/seeddealer_list.html', {
        'seeddealers': seeddealers,
        'zillas': zillas,
    })
@login_required
def seeddealer_add(request):
    user_profile = UserProfile.objects.get(user=request.user)
    logged_com_id = user_profile.com_id
    logged_emp_id = user_profile.login_emp

    if request.method == 'POST':
        form = SeedDealerForm(request.POST)
        if form.is_valid():
            seeddealer = form.save(commit=False)
            seeddealer.com_id = logged_com_id
            seeddealer.created_by_id = logged_emp_id
            # Generate seeddealer_code
            
            upa_code = seeddealer.upazila.upa_code

            last_sd = SeedDealer.objects.filter(
                com_id=logged_com_id,
                upazila=seeddealer.upazila
            ).order_by('-seeddealer_code').first()

            next_number = 1
            if last_sd:
                try:
                    last_number = int(last_sd.seeddealer_code[-4:])
                    next_number = last_number + 1
                except ValueError:
                    pass

            seeddealer.seeddealer_code = f"{logged_com_id}{upa_code}SD1{next_number:04}" 
            
            seeddealer.save()
            selected_zilla_id = request.POST.get('zilla')  # POST থেকে select Zilla
            selected_upazila_id = request.POST.get('upazila')  # POST থেকে select Upazila
            
            messages.success(
                request,
                f'Seed Dealer "{seeddealer.proprietor}" created successfully.'
            )
            return redirect('seeddealer:seeddealer_list')
    else:
        form = SeedDealerForm()
        selected_zilla_id = ''
        selected_upazila_id = ''
        
    zillas = Zilla.objects.all().order_by('name')
    return render(request, 'seeddealer/seeddealer/seeddealer_form.html', {
        'form': form,
        'title': 'Add Seed Dealer',
        'zillas' : zillas,
        'selected_zilla_id': selected_zilla_id,
        'selected_upazila_id': selected_upazila_id,
    })
    
from django.http import JsonResponse

def load_upazilas(request):
    zilla_id = request.GET.get('zilla_id')
    upazilas = Upazila.objects.filter(zilla_id=zilla_id).order_by('name')
    data = [{'id': u.id, 'name': u.name} for u in upazilas]
    return JsonResponse(data, safe=False)    
    
@login_required
def seeddealer_update(request, pk):
    seeddealer = get_object_or_404(SeedDealer, seeddealer_code=pk)

    if request.method == 'POST':
        form = SeedDealerForm(request.POST, instance=seeddealer)
        if form.is_valid():
            form.save()
            messages.success(
                request,
                f'Seed Dealer "{seeddealer.proprietor}" updated successfully.'
            )
            return redirect('seeddealer:seeddealer_list')
    else:
        form = SeedDealerForm(instance=seeddealer)

    return render(request, 'seeddealer/seeddealer/seeddealer_form.html', {
        'form': form,
        'title': 'Edit Seed Dealer'
    })
from django.utils import timezone    
@login_required
def seeddealer_delete(request, pk):
    seeddealer = get_object_or_404(
        SeedDealer,
        seeddealer_code=pk,
        is_deleted=False
    )

    seeddealer.is_deleted = True
    seeddealer.deleted_at = timezone.now()  # ✅ সঠিক
    
    seeddealer.save()

    messages.success(
        request,
        f'Seed Dealer "{seeddealer.proprietor}" deleted successfully.'
    )
    return redirect('seeddealer:seeddealer_list')

from django.db.models import Count
from django.shortcuts import render


def seeddealer_report(request):
    user_profile = request.user.userprofile
    com_id = user_profile.com_id

    seeddealers = (
        SeedDealer.objects
        .filter(com_id=com_id, is_deleted=False)
        .values(
            'upazila__zilla__name',
            'upazila__name'
        )
        .annotate(total=Count('seeddealer_code'))
        .order_by('upazila__zilla__name', 'upazila__name')
    )

    return render(request, 'seeddealer/report/seeddealer_report.html', {
        'seeddealers': seeddealers
    })

from django.shortcuts import render, redirect
from django.contrib.auth.decorators import login_required
from account.models import Employee_Info
from .models import SeedDealerDocument
from .forms import SeedDealerDocumentForm

@login_required
def dashboard(request):
    user_profile = UserProfile.objects.get(user=request.user)
    company = user_profile.com_id

    # Seed Dealers
    seeddealers = SeedDealer.objects.filter(documents__com_id=company).distinct()

    # Documents
    documents = SeedDealerDocument.objects.filter(com_id=company)

    # Document Type choices
    doc_choices = dict(SeedDealerDocument.choice_doc_type)

    return render(request, 'seeddealer/seeddealer/dashboard.html', {
        'seeddealers': seeddealers,
        'documents': documents,
        'doc_choices': doc_choices
    })
    
@login_required
def document_list(request):
    user_profile = UserProfile.objects.get(user=request.user)
    company = user_profile.com_id

    doc_list = SeedDealerDocument.objects.filter(com_id=company)
    doc_types_values = doc_list.values_list('doc_type', flat=True).distinct()
    seed_dealers = SeedDealer.objects.filter(documents__com_id=company).distinct()

    # Create list of (value, label) for dropdown
    doc_choices_list = [
        (value, label)
        for value, label in SeedDealerDocument.choice_doc_type
        if value in doc_types_values
    ]

    return render(request, 'seeddealer/document/doc_list.html', {
        'documents': doc_list,
        'doc_types_list': doc_choices_list,  # send list of tuples
        'seed_dealers': seed_dealers,
    })



@login_required
def ajax_delete_document(request, doc_id):
    if request.method == 'POST':
        doc = get_object_or_404(SeedDealerDocument, id=doc_id)
        doc.document_file.delete()  # delete file from media
        doc.delete()
        return JsonResponse({'status': 'success'})
    return JsonResponse({'status': 'error'})



@login_required
def upload_document(request):
    user_profile = UserProfile.objects.get(user=request.user)

    # ✅ ENSURE single object
    employee = user_profile.login_emp
    company = user_profile.com_id

    if not employee or not company:
        return render(request, 'seeddealer/document/doc_form.html', {
            'form': None,
            'error': 'Employee or Company not linked with this user'
        })

    if request.method == 'POST':
        form = SeedDealerDocumentForm(request.POST, request.FILES)

        if form.is_valid():
            obj = form.save(commit=False)
            obj.uploaded_by = employee
            obj.com_id = company

            # 🔹 Check duplicate before save
            exists = SeedDealerDocument.objects.filter(
            seed_dealer=obj.seed_dealer,
            doc_type=obj.doc_type
            ).exists()

            if exists:
                form.add_error(None, 'This document type already exists for this Seed Dealer.')
             
            else:
                obj.save()
        return redirect('seeddealer:document_list')        

    else:
        form = SeedDealerDocumentForm()

    return render(request, 'seeddealer/document/doc_form.html', {
        'form': form
    })
