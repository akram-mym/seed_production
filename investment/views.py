from urllib import request
from django.shortcuts import render,redirect
from django.contrib.auth.decorators import login_required
from account.models import ComProductDelivery, CommonExpense, Landlord
from investment.models import Investment

# Create your views here.

from django.shortcuts import render
from django.core.paginator import Paginator
from django.db.models import Sum

from product.models import ProductBill, ProductReceived
from seed_growers.models import CgBill
from seedbuyer.models import SBCBill
from shareholder.models import BussinessShareInvest, PrimaryShareInvest
from .models import Investment

def investment_list(request):
    user_com_id = request.user.profile.com_id  # current user's company
    user_byear = request.user.profile.byear

    investments = Investment.objects.filter(com_id=user_com_id, byear=user_byear).order_by('-investment_date', '-id')

    # Search filters
    search_date = request.GET.get('date')
    search_amount = request.GET.get('amount')

    if search_date:
        investments = investments.filter(investment_date=search_date)
    if search_amount:
        try:
            amount_value = float(search_amount)
            investments = investments.filter(amount=amount_value)
        except ValueError:
            pass

    # Pagination
    paginator = Paginator(investments, 10)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    # Create a list of tuples: (investment, cumulative_total)
    cumulative_list = []
    running_total = 0
    for inv in page_obj:
        running_total += inv.amount
        cumulative_list.append((inv, running_total))

    # Page total (last cumulative total)
    page_total = running_total

    # Grand total (all filtered investments)
    grand_total = investments.aggregate(total=Sum('amount'))['total'] or 0

    context = {
        'page_obj': page_obj,
        'cumulative_list': cumulative_list,
        'page_total': page_total,
        'grand_total': grand_total,
        'search_date': search_date or '',
        'search_amount': search_amount or '',
    }

    return render(request, 'investment/investment_list.html', context)



from django.shortcuts import render, redirect
from .forms import InvestmentForm, OwnInvestmentForm

def investment_create(request):
    company_id = request.user.profile.com_id
    user_id = request.user.profile.login_emp
    user_byear = request.user.profile.byear


    if request.method == 'POST':
        form = InvestmentForm(request.POST, request.FILES)
        if form.is_valid():
            investment = form.save(commit=False)
            investment.entrier_by = user_id
            investment.com_id = company_id
            investment.byear = user_byear                                                   
            investment.save()

            return redirect('investment:investment_list')
    else:
        form = InvestmentForm()

    return render(request, 'investment/investment_create.html', {'form': form})

from django.shortcuts import render, redirect, get_object_or_404
from .forms import InvestmentForm
from .models import Investment

def investment_update(request, pk):
    company_id = request.user.profile.com_id

    investment = get_object_or_404(
        Investment,
        pk=pk,
        com_id=company_id
    )

    if request.method == 'POST':
        form = InvestmentForm(request.POST, request.FILES, instance=investment)
        if form.is_valid():
            form.save()
            return redirect('investment:investment_list')
    else:
        form = InvestmentForm(instance=investment)

    return render(request, 'investment/investment_form.html', {
        'form': form,
        'investment': investment
    })

def investment_delete(request, pk):
    company = request.user.profile.com_id
    investment = get_object_or_404(Investment, pk=pk, com_id=company)
    if request.method == 'POST':
        investment.delete()
        return redirect('investment:investment_list')
    return render(request, 'investment/investment_confirm_delete.html', {'investment': investment})


# -------------------------------own investment ------------------------
def own_investment_list(request):
    user_com_id = request.user.profile.com_id  # current user's company
    user_byear = request.user.profile.byear

    own_investments = Own_Investment.objects.filter(com_id=user_com_id, byear=user_byear).order_by('-investment_date', '-id')

    # Search filters
    search_date = request.GET.get('date')
    search_amount = request.GET.get('amount')

    if search_date:
        own_investments = own_investments.filter(investment_date=search_date)
    if search_amount:
        try:
            amount_value = float(search_amount)
            own_investments = own_investments.filter(amount=amount_value)
        except ValueError:
            pass

    # Pagination
    paginator = Paginator(own_investments, 10)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    # Create a list of tuples: (investment, cumulative_total)
    cumulative_list = []
    running_total = 0
    for inv in page_obj:
        running_total += inv.amount
        cumulative_list.append((inv, running_total))

    # Page total (last cumulative total)
    page_total = running_total

    # Grand total (all filtered investments)
    grand_total = own_investments.aggregate(total=Sum('amount'))['total'] or 0

    context = {
        'page_obj': page_obj,
        'cumulative_list': cumulative_list,
        'page_total': page_total,
        'grand_total': grand_total,
        'search_date': search_date or '',
        'search_amount': search_amount or '',
    }

    return render(request, 'investment/own_investment_list.html', context)

def own_investment_create(request):
    company_id = request.user.profile.com_id
    user_id = request.user.profile.login_emp
    user_byear = request.user.profile.byear


    if request.method == 'POST':
        form = OwnInvestmentForm(request.POST, request.FILES)
        if form.is_valid():
            investment = form.save(commit=False)
            investment.entrier_by = user_id
            investment.com_id = company_id
            investment.byear = user_byear                                                   
            investment.save()

            return redirect('investment:own_investment_list')
    else:
        form = OwnInvestmentForm()

    return render(request, 'investment/own_investment_create.html', {'form': form})

from django.shortcuts import render, redirect, get_object_or_404
from .forms import OwnInvestmentForm
from .models import Own_Investment

def own_investment_update(request, pk):
    company_id = request.user.profile.com_id

    own_investment = get_object_or_404(
        Own_Investment,
        pk=pk,
        com_id=company_id
    )

    if request.method == 'POST':
        form = OwnInvestmentForm(request.POST, request.FILES, instance=own_investment)
        if form.is_valid():
            form.save()
            return redirect('investment:own_investment_list')
    else:
        form = OwnInvestmentForm(instance=own_investment)

    return render(request, 'investment/own_investment_form.html', {
        'form': form,
        'investment': own_investment
    })

def own_investment_delete(request, pk):
    company = request.user.profile.com_id
    own_investment = get_object_or_404(Own_Investment, pk=pk, com_id=company)
    if request.method == 'POST':
        own_investment.delete()
        return redirect('investment:own_investment_list')
    return render(request, 'investment/own_investment_confirm_delete.html', {'investment': own_investment})







# from django.shortcuts import render, get_object_or_404
# from .models import Investment
# from django.db.models import Sum
# from django.utils import timezone
# import calendar

# def investment_model(request, pk):
#     investment = get_object_or_404(Investment, pk=pk)
#     company = investment.com_id  # assuming ForeignKey 'com'

#     # Example: Monthly total investment for this company (last 12 months)
#     current_month = timezone.now().month
#     current_year = timezone.now().year

#     monthly_data = []
#     for i in range(1, 13):
#         month_total = Investment.objects.filter(
#             com_id=company,
#             investment_date__year=current_year,
#             investment_date__month=i
#         ).aggregate(total=Sum('amount'))['total'] or 0
#         monthly_data.append(month_total)

#     months = [calendar.month_abbr[i] for i in range(1, 13)]

#     return render(request, 'investment/investment_model.html', {
#         'investment': investment,
#         'monthly_data': monthly_data,
#         'months': months
#     })

from django.shortcuts import render, get_object_or_404
from .models import Investment
from django.db.models import Sum
from django.utils import timezone
import calendar

def investment_model(request, pk):
    investment = get_object_or_404(Investment, pk=pk)
    company = investment.com_id  # assuming ForeignKey or numeric ID

    # Last 12 months from current month
    today = timezone.now()
    months = []
    monthly_data = []

    for i in range(12):
        month = (today.month - i - 1) % 12 + 1
        year = today.year - ((today.month - i - 1) // 12)
        total = Investment.objects.filter(
            com_id=company,
            investment_date__year=year,
            investment_date__month=month
        ).aggregate(total=Sum('amount'))['total'] or 0
        monthly_data.insert(0, total)  # reverse to show oldest → newest
        months.insert(0, calendar.month_abbr[month])

    return render(request, 'investment/investment_model.html', {
        'investment': investment,
        'monthly_data': monthly_data,
        'months': months
    })


def own_investment_model(request, pk):
    investment = get_object_or_404(Investment, pk=pk)
    company = investment.com_id  # assuming ForeignKey or numeric ID

    # Last 12 months from current month
    today = timezone.now()
    months = []
    monthly_data = []

    for i in range(12):
        month = (today.month - i - 1) % 12 + 1
        year = today.year - ((today.month - i - 1) // 12)
        total = Investment.objects.filter(
            com_id=company,
            investment_date__year=year,
            investment_date__month=month
        ).aggregate(total=Sum('amount'))['total'] or 0
        monthly_data.insert(0, total)  # reverse to show oldest → newest
        months.insert(0, calendar.month_abbr[month])

    return render(request, 'investment/own_investment_model.html', {
        'investment': investment,
        'monthly_data': monthly_data,
        'months': months
    })

from django.shortcuts import render
from .models import Balance

# Create your views here.
from django.db.models import Sum
from django.db import transaction

def recalculate_balance(com_id, byear):
    from .models import Income, Expense, Investment, Balance

    income = Income.objects.filter(com_id=com_id, byear=byear)\
        .aggregate(t=Sum('amount'))['t'] or 0

    expense = Expense.objects.filter(com_id=com_id, byear=byear)\
        .aggregate(t=Sum('amount'))['t'] or 0

    invest = Investment.objects.filter(com_id=com_id, byear=byear)\
        .aggregate(t=Sum('amount'))['t'] or 0

    with transaction.atomic():
        balance, _ = Balance.objects.get_or_create(
            com_id=com_id,
            byear=byear,
        )

        balance.total_income = income
        balance.total_expense = expense
        balance.total_invest = invest
        balance.save()



from django.shortcuts import render
from .models import Balance

def dashboard_view(request):
    com_id = request.user.profile.com_id
    byear = request.user.profile.byear

    # Recalculate balance first
    recalculate_balance(com_id, byear)

    # Then get the updated balance
    balance, created = Balance.objects.get_or_create(
        com_id=com_id,
        byear=byear,
        defaults={
            'total_invest': 0,
            'total_expense': 0,
            'total_income': 0
        }
    )
    
    total_common_expense = CommonExpense.objects.filter(com_id=com_id,byear=byear).aggregate(total=Sum('amount'))['total'] or 0    
    
    recent_investments = Investment.objects.filter(com_id=com_id, byear=byear).order_by('-id')[:5]
    total_investment_amount = Investment.objects.filter(com_id=com_id, byear=byear).aggregate(total=Sum('amount'))['total'] or 0
    
    primary_investments = PrimaryShareInvest.objects.filter(
        landlord__com_id=request.user.profile.com_id
    ).select_related('landlord')
    total_share_invest =primary_investments.aggregate(total=Sum('total_share_invest'))['total'] or 0
    net_investment = total_investment_amount - total_share_invest
    balance.total_income = 0
    total_balance = (balance.total_income - total_common_expense) - total_share_invest
    
    context = {
        'balance': balance,
        'balance_created': created,
        'recent_investments': recent_investments, 
        'total_investment_amount': total_investment_amount,
        'total_share_invest': total_share_invest,
        'net_investment': net_investment,
        'total_common_expense' : total_common_expense,
        'total_balance' : total_balance,
        
        'page_title': 'Dashboard',
        'dashboard_active': True,
    }

    return render(request, 'investment/dashboard_view.html', context)

@login_required
def balance_sheet_01(request):
    today = timezone.now().date()
    user_profile = request.user.profile
    com_id = user_profile.com_id
    byear = user_profile.byear
    
    own_invest = Own_Investment.objects.filter(com_id=com_id,byear=byear).aggregate(total=Sum('amount'))['total'] or 0
    
    total_advance = Investment.objects.filter(com_id=com_id, byear=byear).aggregate(total=Sum('amount'))['total'] or 0
    
    total_commonExpense = CommonExpense.objects.filter(com_id=com_id,byear=byear).aggregate(total=Sum('amount'))['total'] or 0
    
    total_receipts = ProductReceived.objects.filter(com_id=com_id,invoice__byear=byear).aggregate(total=Sum('total_price'))['total'] or 0
    
    total_deliveries = ComProductDelivery.objects.filter(landlord__com_id=com_id,byear=byear).aggregate(total=Sum('amount'))['total'] or 0
    
    Product_Debits = (total_deliveries - total_receipts)
    
    total_BussinessShareInvest = BussinessShareInvest.objects.filter(
                landlord__landlord__com_id=com_id,
                byear=byear
                ).aggregate(total=Sum('amount'))['total'] or 0
    
    
    total_productBill_credits = ProductBill.objects.filter(com_id=com_id,byear=byear).aggregate(total=Sum('credit_bill'))['total'] or 0
    total_productBill_debits = ProductBill.objects.filter(com_id=com_id,byear=byear).aggregate(total=Sum('debt_bill'))['total'] or 0
    productBill_due = total_productBill_debits - total_productBill_credits 
    
    SBCBill_debits= SBCBill.objects.filter(cc_ID__com_id=com_id,byear=byear).aggregate(total=Sum('debt_bill'))['total'] or 0
    SBCBill_crdits= SBCBill.objects.filter(cc_ID__com_id=com_id,byear=byear).aggregate(total=Sum('credit_bill'))['total'] or 0
    SBCBill_due = SBCBill_debits - SBCBill_crdits
    SBCBill_due1 = SBCBill_debits - SBCBill_crdits
    if SBCBill_due <= 0:
        SBCBill_due = abs(SBCBill_due)
    else:
        SBCBill_due = 0
    
    CgBill_debit  = CgBill.objects.filter(cc_ID__com_id=com_id,byear=byear).aggregate(total=Sum('debt_bill'))['total'] or 0

    CgBill_credit = CgBill.objects.filter(cc_ID__com_id=com_id,byear=byear).aggregate(total=Sum('credit_bill'))['total'] or 0

    CgBill_due = CgBill_debit - CgBill_credit
    CgBill_due1 = CgBill_debit - CgBill_credit
    
    if CgBill_due <= 0:
        CgBill_due = abs(CgBill_due)
    else:
        CgBill_due = 0
    
       
    context ={
       'page_title': 'Balance Sheet',
       'today' : today,
       'byear' : byear,
       'own_invest' : own_invest,
       'total_advance' : total_advance,
       'total_commonExpense' : total_commonExpense,
       'total_deliveries' : total_deliveries,   
       'Product_Debits' : Product_Debits,
       'total_receipts' : total_receipts,
          
       'total_BussinessShareInvest' : total_BussinessShareInvest,
       'total_productBill_credits' : SBCBill_crdits,
       'total_productBill_debits' : SBCBill_debits,
       'productBill_due' : productBill_due,
       'SBCBill_due' : SBCBill_due,
       'SBCBill_due1' : SBCBill_due1,
       'CgBill_credit' : CgBill_credit,
       'CgBill_debit' : CgBill_debit,

       'CgBill_due1' : CgBill_due1,
       'CgBill_due' : CgBill_due,
    }
    return render(request, 'investment/balance_sheet_01.html',context)  


def index(request):
    return render(request, 'index.html')

def about(request):
    return render(request, 'about.html')

def contact(request):
    return render(request, 'contact.html')

def services(request):
    return render(request, 'services.html')

def pricing(request):
    return render(request, 'pricing.html')

def faq(request):
    return render(request, 'faq.html')

def terms(request):
    return render(request, 'terms.html')

def privacy(request):
    return render(request, 'privacy.html')

def cookies(request):
    return render(request, 'cookies.html') 