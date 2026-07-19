from pyexpat.errors import messages
from turtle import update
from django.shortcuts import get_object_or_404, redirect, render
from django.contrib.auth.decorators import login_required

from shareholder.models import BussinessShareInvest, PrimaryShareInvest
from .forms import BussinessShareInvestForm,  PrimaryShareInvestForm
from django.db.models import Sum
from account.models import Landlord

# Create your views here.
@login_required
def shareholder_list(request):
    user_profile = request.user.profile
    user_com_id = user_profile.com_id
    
    # Fetch shareholders for the logged-in user's company
    shareholders = Landlord.objects.filter(category_id=5, com_id=user_com_id)

    
    context = {
        'shareholders': shareholders,
    }

    
    return render(request, 'shareholder/shareholder_list.html', context)


@login_required
def create_primary_share_invest(request):
    if request.method == 'POST':
        form = PrimaryShareInvestForm(request.POST, user=request.user)

        if form.is_valid():
            invest = form.save(commit=False)

            # amount is already validated and present
            invest.amount = form.cleaned_data['amount']

            # total_share_invest already calculated in form.clean()
            invest.total_share_invest = form.cleaned_data['total_share_invest']

            invest.save()

            messages.success(request, "Investment saved successfully!")
            return redirect('shareholder:primary_share_invest_list')
    else:
        form = PrimaryShareInvestForm(user=request.user)

    return render(
        request,
        'shareholder/primary_share_invest_form.html',
        {'form': form}
    )

from django.db.models import Sum

@login_required
def primary_share_invest_list(request):
    # Fetch and display primary share investments
    primary_investments = PrimaryShareInvest.objects.filter(
        landlord__com_id=request.user.profile.com_id
    ).select_related('landlord')
    
    # total_amount = sum(investment.amount for investment in primary_investments) 
    total_amount = primary_investments.aggregate(total=Sum('amount'))['total'] or 0
    total_share_invest = primary_investments.aggregate(total=Sum('total_share_invest'))['total'] or 0
    unuser_invest = total_amount - total_share_invest
    context = {
        'primary_investments': primary_investments,
        'total_amount' : total_amount,
        'total_share_invest' : total_share_invest,
        'unuser_invest' : unuser_invest,
    }
    return render(request, 'shareholder/primary_share_invest_list.html',context)

@login_required


def primary_share_invest_update(request, pk):

    investment = get_object_or_404(
        PrimaryShareInvest,
        pk=pk,
        landlord__com_id=request.user.profile.com_id
    )

    if request.method == 'POST':
        form = PrimaryShareInvestForm(
            request.POST,
            instance=investment,
            user=request.user
        )

        if form.is_valid():
            obj = form.save(commit=False)
            obj.save()

            total = obj.bussinessshareinvest_set.aggregate(
                total_amount=Sum('amount')
            ).get('total_amount') or 0

            obj.total_share_invest = total
            obj.unuser_invest = (obj.amount or 0) - total
            obj.save()

            return redirect('shareholder:primary_share_invest_list')

    else:
        form = PrimaryShareInvestForm(instance=investment, user=request.user)

    return render(request, 'shareholder/primary_share_invest_form.html', {
        'form': form,
        'update': True,
    })


@login_required
def primary_share_invest_delete(request, pk):
    # Delete primary share investment
    investment = get_object_or_404(
        PrimaryShareInvest,
        pk=pk,
        landlord__com_id=request.user.profile.com_id  # security filter
    ).delete()
    return redirect('shareholder:primary_share_invest_list')    

@login_required    
def primary_share_invest_view(request, pk):
    # Fetch the object safely
    pass
    
@login_required
def list_business_share_invest(request):
    user_profile = request.user.profile
    user_com_id = user_profile.com_id
    user_byear = user_profile.byear
    
    # Correctly filter by company
    business_share_investments = BussinessShareInvest.objects.filter(
        landlord__landlord__com_id=user_com_id,
        byear=user_byear,        
        ).select_related('landlord').order_by('landlord__landlord__LName')

    total_amount = business_share_investments.aggregate(total=Sum('amount'))['total'] or 0
    total_interest = business_share_investments.aggregate(total=Sum('total_interest'))['total'] or 0

    context = {
        'business_share_investments': business_share_investments,
        'total_amount': total_amount,
        'total_interest': total_interest,
    }
    return render(request, 'shareholder/bussiness_share_invest_list.html', context)

# views.py
from django.db.models import Sum  # <-- correct import
from django.http import JsonResponse
from django.contrib.auth.decorators import login_required
from .models import PrimaryShareInvest

@login_required
def get_total_share_invest(request, landlord_id):
    """
    Returns total investment for a landlord in JSON.
    """
    total = PrimaryShareInvest.objects.filter(landlord_id=landlord_id).aggregate(total=Sum('amount'))['total'] or 0
    return JsonResponse({'total_share_invest': float(total)})



from decimal import Decimal
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.shortcuts import render, redirect

from common.helper import calculate_month_duration
from .forms import BussinessShareInvestForm
from .models import PrimaryShareInvest


@login_required
def create_business_share_invest(request):
    user_profile = request.user.profile
    user_byear = user_profile.byear

    if request.method == 'POST':
        form = BussinessShareInvestForm(request.POST, user=request.user)

        if form.is_valid():
            obj = form.save(commit=False)

            # ✅ PrimaryShareInvest instance
            primary_share = form.cleaned_data['primary_share']

            r_date = form.cleaned_data.get('received_date')
            p_date = form.cleaned_data.get('payable_date')
            rate = form.cleaned_data.get('rate') or Decimal('0')
            amount = form.cleaned_data.get('amount') or Decimal('0')

            # ✅ assign PrimaryShareInvest (NOT Landlord)
            obj.landlord = primary_share
            obj.amount = amount
            obj.byear = user_byear

            rate = rate / Decimal('1000')
            duration = calculate_month_duration(r_date, p_date) or 0

            obj.invest_duration = duration
            obj.total_interest = amount * (rate * Decimal(duration)) if amount else Decimal('0')

            obj.save()   # ✅ error gone

            # ---------- update PrimaryShareInvest ----------
            primary_total = primary_share.total_share_invest or Decimal('0')
            primary_amount = primary_share.amount or Decimal('0')

            primary_share.total_share_invest = primary_total + amount
            primary_share.unuser_invest = primary_amount - primary_share.total_share_invest
            primary_share.save()

            messages.success(request, "Business share investment saved successfully!")
            return redirect('shareholder:list_business_share_invest')

    else:
        form = BussinessShareInvestForm(user=request.user)

    return render(
        request,
        'shareholder/bussiness_share_invest_form.html',
        {'form': form}
    )




    
@login_required
def update_bussiness_share_invest(request, pk):
    """
    Update an existing BussinessShareInvest instance.
    Only allows objects for landlords belonging to the logged-in user's company.
    """

    # Fetch the BussinessShareInvest safely
    investment = get_object_or_404(
        BussinessShareInvest,
        pk=pk,
        landlord__landlord__com_id=request.user.profile.com_id
    )

    if request.method == 'POST':
        form = BussinessShareInvestForm(request.POST, instance=investment, user=request.user)
        if form.is_valid():
            obj = form.save(commit=False)
            amount = form.cleaned_data.get('amount')    
            r_date = form.cleaned_data.get('received_date')
            p_date = form.cleaned_data.get('payable_date')
            rate = form.cleaned_data.get('rate')
            obj.amount = obj.amount or Decimal('0')
            rate = rate or Decimal('0')  # rate could come from your form or default
            
            
            rate = rate / Decimal(1000)  # Convert percentage to decimal
            duration = calculate_month_duration(r_date, p_date)
            obj.amount = amount
            obj.total_interest = obj.amount * ( rate  * Decimal(duration) )          
            obj.invest_duration = duration  
            
            obj.save()

            # Update related PrimaryShareInvest totals
            primary = obj.landlord  # PrimaryShareInvest instance

            total = primary.bussinessshareinvest_set.aggregate(
                total_amount=Sum('amount')
            )['total_amount'] or 0

            primary.total_share_invest = total
            primary.unuser_invest = (primary.amount or 0) - primary.total_share_invest
            primary.save()

            return redirect('shareholder:list_business_share_invest')

    else:
        form = BussinessShareInvestForm(instance=investment, user=request.user)

    context = {
        'form': form,
        'update': True,
    }

    return render(request, 'shareholder/bussiness_share_invest_form.html', context)
    

from django.shortcuts import get_object_or_404, redirect
from django.db.models import Sum
from .models import BussinessShareInvest, PrimaryShareInvest
@login_required
def delete_bussiness_share_invest(request, pk):
    """
    Delete a BussinessShareInvest instance.
    Only allows objects for landlords belonging to the logged-in user's company.
    After deletion, related PrimaryShareInvest totals are updated automatically.
    """

    # Fetch the investment safely
    investment = get_object_or_404(
        BussinessShareInvest,
        pk=pk,
        landlord__landlord__com_id=request.user.profile.com_id
    )

    # Store related PrimaryShareInvest before deletion
    primary = investment.landlord  # PrimaryShareInvest instance

    # Delete the BussinessShareInvest
    investment.delete()

    # Recalculate total_share_invest and unuser_invest
    total = primary.bussinessshareinvest_set.aggregate(
        total_amount=Sum('amount')
    )['total_amount'] or 0

    primary.total_share_invest = total
    primary.unuser_invest = (primary.amount or 0) - total
    primary.save()

    return redirect('shareholder:list_business_share_invest')

@login_required
def view_bussiness_share_invest(request, pk):
    """
    View a single BussinessShareInvest instance.
    Only allows objects for landlords belonging to the logged-in user's company.
    """

    # Fetch the investment safely
    investment = get_object_or_404(
        BussinessShareInvest,
        pk=pk,
        landlord__landlord__com_id=request.user.profile.com_id
    )

    context = {
        'investment': investment,
    }

    return render(request, 'shareholder/bussiness_share_invest_view.html', context)

