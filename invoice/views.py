from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.core.paginator import Paginator
from django.contrib.auth.decorators import login_required
from .models import InvoiceList
from .forms import InvoiceListForm
from account.models import Employee_Info, UserProfile


def dashboard(request):
    
    
    return render(request, 'invoice/dashboard.html')

@login_required
def invoice_list(request):
    user_profile = UserProfile.objects.get(user=request.user)
    company = user_profile.com_id

    # 🔹 Filter invoices by company
    invoices = InvoiceList.objects.filter(com_id=company).order_by('-created_at')

    # 🔹 Search functionality
    query = request.GET.get('q')
    if query:
        invoices = invoices.filter(
            invoice_no__icontains=query
        )

    # 🔹 Pagination
    paginator = Paginator(invoices, 10)  # 10 invoices per page
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    return render(request, 'invoice/invoice_list/invoice_list.html', {
        'page_obj': page_obj,
        'title': 'Invoice List',
        'query': query
    })
    
    

@login_required
def invoice_add(request):
    user_profile = UserProfile.objects.get(user=request.user)
    company = user_profile.com_id

    employees = Employee_Info.objects.filter(com_id=company)

    if request.method == 'POST':
        form = InvoiceListForm(request.POST, employee_qs=employees)
        if form.is_valid():
            issue_for = form.cleaned_data['issue_for']
            type_issue = form.cleaned_data['type_issue']
            start = form.cleaned_data['start_number']
            end = form.cleaned_data['end_number']

            # ❌ Validation
            if start > end:
                messages.error(request, 'Start Number will not be greater than End Number')
                return redirect('invoice:invoice_add')

            # ✅ Prepare invoice numbers with auto zero padding
            invoice_numbers = [
                f"{type_issue}{str(num).zfill(4)}"
                for num in range(start, end + 1)
            ]

            # ✅ Duplicate check (any invoice exists → stop)
            existing = InvoiceList.objects.filter(
                invoice_no__in=invoice_numbers,
                com_id=company
            )

            if existing.exists():
                messages.error(
                    request,
                    'One or more invoice numbers already exist!'
                )
                return redirect('invoice:invoice_add')

            # ✅ Insert multiple rows efficiently
            objs = [
                InvoiceList(
                    issue_for=issue_for,
                    type_issue=type_issue,
                    invoice_no=inv,
                    com_id=company,
                    status='ON',
                    top=1
                ) for inv in invoice_numbers
            ]

            InvoiceList.objects.bulk_create(objs)

            messages.success(request, f'{len(invoice_numbers)} invoices created successfully!')
            return redirect('invoice:invoice_add')
    else:
        form = InvoiceListForm(employee_qs=employees)

    return render(request, 'invoice/invoice_list/invoice_form.html', {
        'form': form,
        'title': 'Add Invoice (Range)'
    })


from django.shortcuts import render, redirect
from .forms import InvoiceListForm, InvoiceListForm1,InvoiceItemFormSet
from django.contrib import messages

def product_invoice_add(request):
    user_profile = UserProfile.objects.get(user=request.user)
    company = user_profile.com_id
    
    if request.method == 'POST':        
        employees = Employee_Info.objects.filter(com_id=company)
        form = InvoiceListForm1(request.POST or None, employee_qs=employees)
        formset = InvoiceItemFormSet(request.POST)
        if form.is_valid() and formset.is_valid():
            invoice = form.save()
            formset.instance = invoice
            formset.save()
            messages.success(request, "Invoice created successfully!")
            return redirect('invoice:invoice_list')
    else:
        form = InvoiceListForm1()
        formset = InvoiceItemFormSet()

    return render(request, 'invoice/invoice_list/product_invoice_add.html', {
        'form': form,
        'formset': formset
    })

