from django.shortcuts import render, get_object_or_404, redirect
from django.contrib import messages
from .models import Zilla
from .forms import FarmerProductFormSet, ZillaForm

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



from account.models import Employee_Info, UserProfile
# farmer_list view
from django.shortcuts import render, get_object_or_404, redirect
from django.contrib import messages
from .models import Farmer
from .forms import FarmerForm

# List view - only for logged-in user's company
def farmer_list(request):
    # assuming request.user.company gives the logged-in user's company
    user_profile = get_object_or_404(UserProfile, user=request.user)
    logged_com_id = user_profile.com_id  # Assuming user_profile has com_id field
    farmers = Farmer.objects.filter(com_id=logged_com_id).select_related('upazila', 'upazila__zilla').order_by('name')
    return render(request, 'seeddealer/farmer/farmer_list.html', {'farmers': farmers})


# Create view
def farmer_create(request):
    user_profile = get_object_or_404(UserProfile, user=request.user)
    logged_com_id = user_profile.com_id  # Assuming user_profile has com_id field
    logged_emp = user_profile.login_emp
    logged_emp_id = Employee_Info.objects.get(em_Id=logged_emp,com_id=logged_com_id)
    

    if request.method == 'POST':
        form = FarmerForm(request.POST)
        if form.is_valid():
            farmer = form.save(commit=False)
            farmer.com_id = logged_com_id
            farmer.created_by = logged_emp_id
            # Generate farmer_code if needed, example auto increment
            upa_code = farmer.upazila.upa_code  # Upazila code

            # Get last farmer for this company & upazila
            last_farmer = Farmer.objects.filter(
                com_id=logged_com_id, upazila=farmer.upazila
            ).order_by('-farmer_code').first()

            if last_farmer:
                try:
                    last_number = int(last_farmer.farmer_code[-4:])
                    next_number = last_number + 1
                except:
                    next_number = 1
            else:
                next_number = 1

            # Generate farmer_code: <CompanyID><UpaCode> + sequence
            farmer.farmer_code = f"{logged_com_id}{upa_code}F{next_number:04}"
            
            farmer.save()
            messages.success(request, f'Farmer "{farmer.name}" created successfully.')
            return redirect('seeddealer:farmer_list')
    else:
        form = FarmerForm()

    return render(request, 'seeddealer/farmer/farmer_form.html', {
        'form': form,
        'title': 'Add Farmer'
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
    company = user_profile.com_id  # logged-in user's company

    if request.method == 'POST':
        form = FarmerProductDetailForm(request.POST)
        if form.is_valid():
            product_detail = form.save(commit=False)
            product_detail.com_id = company  # auto assign company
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