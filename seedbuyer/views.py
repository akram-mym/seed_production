from gettext import translation
import profile

from django.shortcuts import render, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.http import JsonResponse
from django.views.decorators.http import require_POST

from account.models import Landlord, UserProfile, Category  # Make sure Category exists


@login_required
def seed_buyer_company_list(request):
    # Get logged-in user's profile & company id safely
    user_profile, created = UserProfile.objects.get_or_create(user=request.user)
    com_id = getattr(user_profile, 'com_id', None)

    # Base queryset
    if not com_id:
        seed_buyers_qs = Landlord.objects.none()
    else:
        seed_buyers_qs = Landlord.objects.filter(
            com_id=com_id,
            category_id=8   # ✅ Seed Buyer Company
        ).order_by('LName')

    # Search
    search_query = request.GET.get('q', '').strip()
    if search_query:
        seed_buyers_qs = seed_buyers_qs.filter(LName__icontains=search_query)

    # Pagination
    paginator = Paginator(seed_buyers_qs, 25)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    context = {
        'seed_buyers': page_obj,
        'search': search_query,
    }

    return render(request, 'seedbuyer/about/sbc_list.html', context)


@login_required
@require_POST
def sbc_edit_ajax(request):
    """
    AJAX view to edit a Seed Buyer Company
    Expects POST data: LLordID, LName, FName, Address, LMobile, category_id
    Returns JSON with updated info or error
    """
    llord_id = request.POST.get('LLordID')
    lname = request.POST.get('LName', '').strip()
    fname = request.POST.get('FName', '').strip()
    address = request.POST.get('Address', '').strip()
    lmobile = request.POST.get('LMobile', '').strip()
    category_id = request.POST.get('category_id')

    if not llord_id:
        return JsonResponse({'success': False, 'error': 'LLordID missing.'})

    grower = get_object_or_404(Landlord, LLordID=llord_id)

    # Update fields
    grower.LName = lname
    grower.FName = fname
    grower.Address = address
    grower.LMobile = lmobile

    # Update category safely
    if category_id:
        try:
            category_obj = Category.objects.get(id=category_id)
            grower.category = category_obj
        except Category.DoesNotExist:
            grower.category = None
    else:
        grower.category = None

    grower.save()

    data = {
        'success': True,
        'updated_grower': {
            'LLordID': grower.LLordID,
            'LName': grower.LName,
            'FName': grower.FName,
            'Address': grower.Address,
            'LMobile': grower.LMobile,
            'category_id': grower.category.id if grower.category else '',
            'category_name': grower.category.name if grower.category else '-'
        }
    }

    return JsonResponse(data)


from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from account.models import  UserProfile
from seedbuyer.forms import SBCBillForm
from seedbuyer.models import SBCBill


# =========================
# Helper: get logged-in user's com_id
# =========================
def get_user_com_id(user):
    user_profile, created = UserProfile.objects.get_or_create(user=user)
    return getattr(user_profile, 'com_id', None)


# =========================
# Bill Date Search
# =========================
from django.db.models import Q, Sum
@login_required
def bill_date_search(request):
    com_id = get_user_com_id(request.user)
    bills = SBCBill.objects.filter(com_id=com_id).order_by('-bill_date')

    start_date = request.GET.get('start_date')
    end_date = request.GET.get('end_date')
    search = request.GET.get('search', '')
    search = search.strip()  # ✅ Remove leading/trailing spaces

    if start_date and end_date:
        bills = bills.filter(bill_date__range=[start_date, end_date])
    # Only from date    
    elif start_date:
       bills = bills.filter(bill_date__gte=start_date)
    # Only end date      
    elif end_date:
        bills = bills.filter(bill_date__lte=end_date)  
    
    if search:
        bills = bills.filter(
        Q(bill_no__icontains=search) |
        Q(cc_ID__LName__icontains=search) |
        Q(cc_ID__LLordID__icontains=search)
    )
    totals = bills.aggregate(
        total_credit=Sum('credit_bill'),
        total_debt=Sum('debt_bill')      
        
    )
    total_credit = totals['total_credit'] or 0
    total_debt = totals['total_debt'] or 0
    dues = total_debt - total_credit
    
    
    context = {
        'bills': bills,
        'start_date': start_date,
        'end_date': end_date,
        'search': search,
        'dues' : dues,
        'totals': totals,
        
    }
    return render(request, "seedbuyer/bill/bill_date_search.html", context)


# =========================
# Bill List
# =========================
@login_required
def sbc_bill_list(request):
    com_id = get_user_com_id(request.user)
    bills = SBCBill.objects.filter(com_id=com_id).order_by('-bill_date')
    return render(request, 'seedbuyer/bill/bill_list.html', {'bills': bills})


# =========================
# Bill Create
# =========================
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.db import transaction
from .forms import SBCBillForm
from .models import SBCBill
from account.models import UserProfile
from django.utils import timezone

from django.contrib import messages



# Utility function
def get_user_com_profile(user):
    """Return user's profile with com_id, byear, login_emp"""
    profile, created = UserProfile.objects.get_or_create(user=user)
    return profile

@login_required
def sbc_bill_create(request):
    profile = get_user_com_profile(request.user)

    if request.method == 'POST':
        form = SBCBillForm(request.POST, request.FILES)
        if form.is_valid():
            bill = form.save(commit=False)

            # auto fields
            bill.entryperson = profile.login_emp
            bill.byear = profile.byear
            bill.com_id = profile.com_id
            bill.rtime = timezone.now()

            bill.save()
            messages.success(request, "SBC Bill সফলভাবে সংরক্ষণ করা হয়েছে।")
            return redirect('seedbuyer:sbc_bill_list')
        else:
            print(form.errors)  # 👈 debug
            messages.error(request, "ফর্মে ভুল আছে।")
    else:
        form = SBCBillForm()

    return render(request, 'seedbuyer/bill/bill_form.html', {'form': form})




# Edit SBCBill
@login_required
def sbc_bill_edit(request, bill_no):
    profile = get_user_com_profile(request.user)
    bill = get_object_or_404(SBCBill, bill_no=bill_no)

    if request.method == 'POST':
        form = SBCBillForm(request.POST, request.FILES, instance=bill)
        if form.is_valid():
            bill = form.save(commit=False)
            bill.com_id = profile.com_id
            bill.byear = profile.byear
            bill.entryperson = profile.login_emp
            bill.save()
            return redirect('seedbuyer:sbc_bill_list')
    else:
        form = SBCBillForm(instance=bill)

    return render(request, 'seedbuyer/bill/bill_form.html', {'form': form})



# =========================
# Bill Delete
# =========================
@login_required
def sbc_bill_delete(request, bill_no):
    com_id = get_user_com_id(request.user)
    bill = get_object_or_404(SBCBill, bill_no=bill_no, com_id=com_id)  # filter by com_id

    if request.method == 'POST':
        bill.delete()
        return redirect('seedbuyer:sbc_bill_list')

    return render(request, 'seedbuyer/bill/bill_confirm_delete.html', {'bill': bill})
