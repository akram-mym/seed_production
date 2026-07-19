from itertools import count
import re
from django.shortcuts import render
from django.contrib.auth.decorators import login_required

# Create your views here.
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.views.generic import ListView, DetailView

from account.models import Byear, UserProfile
from bank import models
from product.stock_service import rollback_delivery_stock
from .models import ProductBill, ProductCompany, ProductDelivery
from .forms import ProductCompanyForm, ProductDeliveryForm
from django.urls import reverse_lazy
from django.views.generic.edit import CreateView, UpdateView, DeleteView

from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from product.models import ProductCompany
from account.models import  UserProfile
from product.forms import ProductCompanyForm
from django.db import models

# List all companies for logged-in user
@login_required
def product_company_list(request):
    user_profile, _ = UserProfile.objects.get_or_create(user=request.user)
    companies = ProductCompany.objects.filter(com_id=user_profile.com_id).order_by('name')
    return render(request, 'product/product_company/list.html', {'companies': companies})

# Detail page for a company
@login_required
def product_company_detail(request, pk):
    user_profile, _ = UserProfile.objects.get_or_create(user=request.user)
    company = get_object_or_404(ProductCompany, pk=pk, com_id=user_profile.com_id)
    return render(request, 'product/product_company/detail.html', {'company': company})

# Create a new company
@login_required
def product_company_create(request):
    user_profile, _ = UserProfile.objects.get_or_create(user=request.user)
    if request.method == 'POST':
        form = ProductCompanyForm(request.POST)
        if form.is_valid():
            company = form.save(commit=False)
            # 1️⃣ সর্বশেষ code নিন
            # last_company = ProductCompany.objects.order_by('-id').first()
            last_company = ProductCompany.objects.order_by('-prod_com_code').first()
            if last_company and last_company.prod_com_code:
                # code থেকে number অংশ বের করা
                last_number = int(last_company.prod_com_code.split('_')[1])
                new_number = last_number + 1
            else:
                new_number = 1

            # 2️⃣ নতুন code বানানো
            new_code = f"PC_{new_number:03d}"  # 001, 002, 003 ...            
            
            company.prod_com_code = new_code
            company.com_id = user_profile.com_id
            company.save()
            messages.success(request, 'Company created successfully!')
            return redirect('Product:product_company_list')
    else:
        form = ProductCompanyForm()
    return render(request, 'product/product_company/form.html', {'form': form, 'title': 'Create Company'})

# Update an existing company
@login_required
def product_company_update(request, pk):
    user_profile, _ = UserProfile.objects.get_or_create(user=request.user)
    company = get_object_or_404(ProductCompany, pk=pk, com_id=user_profile.com_id)
    if request.method == 'POST':
        form = ProductCompanyForm(request.POST, instance=company)
        if form.is_valid():
            form.save()
            messages.success(request, 'Company updated successfully!')
            return redirect('Product:product_company_detail', pk=company.pk)
    else:
        form = ProductCompanyForm(instance=company)
    return render(request, 'product/product_company/form.html', {'form': form, 'title': 'Update Company'})

# Delete a company
@login_required
def product_company_delete(request, pk):
    user_profile, _ = UserProfile.objects.get_or_create(user=request.user)
    company = get_object_or_404(ProductCompany, pk=pk, com_id=user_profile.com_id)
    if request.method == 'POST':
        company.delete()
        messages.success(request, 'Company deleted successfully!')
        return redirect('Product:product_company_list')
    return render(request, 'product/product_company/confirm_delete.html', {'company': company})

# Search companies
@login_required
def product_company_search(request):
    user_profile, _ = UserProfile.objects.get_or_create(user=request.user)
    query = request.GET.get('q', '')
    companies = ProductCompany.objects.filter(com_id=user_profile.com_id)

    if query:
        companies = companies.filter(
            models.Q(name__icontains=query) |
            models.Q(contract_person__icontains=query) |
            models.Q(email__icontains=query) |
            models.Q(contact_number__icontains=query)
        )

    return render(request, 'product/product_company/list.html', {
        'companies': companies,
        'query': query
    })

    
# Class-based views alternative
class ProductCompanyListView(ListView):
    model = ProductCompany
    template_name = 'product/product_company/list.html'
    context_object_name = 'companies'
    ordering = ['name']
    paginate_by = 10

class ProductCompanyDetailView(DetailView):
    model = ProductCompany
    template_name = 'product/product_company/detail.html'
    context_object_name = 'company'

class ProductCompanyCreateView(CreateView):
    model = ProductCompany
    form_class = ProductCompanyForm
    template_name = 'product/product_company/form.html'
    success_url = reverse_lazy('product_company_list')
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['title'] = 'Create New Company'
        return context
    
    def form_valid(self, form):
        messages.success(self.request, 'Company created successfully!')
        return super().form_valid(form)

class ProductCompanyUpdateView(UpdateView):
    model = ProductCompany
    form_class = ProductCompanyForm
    template_name = 'product/product_company/form.html'
    context_object_name = 'company'
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['title'] = 'Update Company'
        return context
    
    def form_valid(self, form):
        messages.success(self.request, 'Company updated successfully!')
        return super().form_valid(form)
    
    def get_success_url(self):
        return reverse_lazy('product_company_detail', kwargs={'pk': self.object.pk})

class ProductCompanyDeleteView(DeleteView):
    model = ProductCompany
    template_name = 'product/product_company/confirm_delete.html'
    success_url = reverse_lazy('product_company_list')
    context_object_name = 'company'
    
    def delete(self, request, *args, **kwargs):
        messages.success(request, 'Company deleted successfully!')
        return super().delete(request, *args, **kwargs)
    
    
    
#product company search view using class-based view

from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from .models import Product
from .forms import ProductForm
from django.db import models
from django.core.paginator import Paginator

@login_required
def product_list(request):
    user_profile, _ = UserProfile.objects.get_or_create(user=request.user)
    products = Product.objects.filter(com_id=user_profile.com_id).order_by('product_name')

    # search
    query = request.GET.get('q')
    if query:
        products = products.filter(
            models.Q(product_name__icontains=query) |
            models.Q(product_code__icontains=query)
        )

    # pagination
    paginator = Paginator(products, 10)  # 10 per page
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    return render(request, 'product/product/product_list.html', {
        'products': page_obj.object_list,
        'page_obj': page_obj,
        'is_paginated': page_obj.has_other_pages(),
        'query': query or ''
    })


@login_required
def product_create(request):
    user_profile, _ = UserProfile.objects.get_or_create(user=request.user)

    if request.method == 'POST':
        form = ProductForm(request.POST)

        if form.is_valid():
            product = form.save(commit=False)

            # assign company
            product.com_id = user_profile.com_id
            product.save()  # 👈 প্রথমে save (pk generate হবে)

            # product type
            product_type = product.product_type

            # first letters from product name (max 3)
            words = product.product_name.split()
            name_letters = ''.join([w[0] for w in words if w]).upper()[:3]

            # unique product code with pk
            product.product_code = (
                f"{user_profile.com_id.pk}"
                f"{product_type}"
                f"{name_letters}"
                f"{product.pk}"
            )

            product.save(update_fields=['product_code'])

            messages.success(request, 'Product created successfully!')
            return redirect('Product:product_list')

    else:
        form = ProductForm()

    return render(request, 'product/product/product_form.html', {
        'form': form,
        'title': 'Add Product'
    })


@login_required
def product_update(request, pk):
    user_profile, _ = UserProfile.objects.get_or_create(user=request.user)

    product = get_object_or_404(
        Product,
        pk=pk,
        com_id=user_profile.com_id
    )

    if request.method == 'POST':
        form = ProductForm(request.POST, instance=product)

        if form.is_valid():
            product = form.save(commit=False)

            # update company (safe side)
            product.com_id = user_profile.com_id
            product.save()

            # product type
            product_type = product.product_type

            # same logic as create view
            words = product.product_name.split()
            name_letters = ''.join([w[0] for w in words if w]).upper()[:3]

            # UNIQUE product code using pk
            product.product_code = (
                f"{user_profile.com_id.pk}"
                f"{product_type}"
                f"{name_letters}"
                f"{product.pk}"
            )

            product.save(update_fields=['product_code'])

            messages.success(request, 'Product updated successfully!')
            return redirect('Product:product_list')

    else:
        form = ProductForm(instance=product)

    return render(request, 'product/product/product_form.html', {
        'form': form,
        'title': 'Update Product'
    })


@login_required
def product_delete(request, pk):
    user_profile, _ = UserProfile.objects.get_or_create(user=request.user)
    product = get_object_or_404(Product, pk=pk, com_id=user_profile.com_id)

    if request.method == 'POST':
        product.delete()
        messages.success(request, 'Product deleted successfully!')
        return redirect('Product:product_list')

    return render(request, 'product/product/product_confirm_delete.html', {'product': product})


#==============================
# Company Received Invoice Views
#============================
from django.shortcuts import render, get_object_or_404, redirect
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db.models import Q
from .models import CompanyReceivedInvoice
from .forms import CompanyReceivedInvoiceForm
from django.db import transaction


@login_required
def company_received_invoice_list(request):
    query = request.GET.get('q', '')
    invoices = CompanyReceivedInvoice.objects.all().order_by('-invoice_date')

    if query:
        invoices = invoices.filter(
            Q(invoice_no__icontains=query) |
            Q(product_company__name__icontains=query) |
            Q(received_by__icontains=query) |
            Q(invoice__invoice_no__icontains=query)
        )

    return render(request, 'product/product/company_received_invoice/company_received_invoice_list.html', {
        'invoices': invoices,
        'query': query,
    })


@login_required
def company_received_invoice_detail(request, pk):
    invoice = get_object_or_404(CompanyReceivedInvoice, pk=pk)
    return render(request, 'product/product/company_received_invoice/detail.html', {
        'invoice': invoice
    })


@login_required
@transaction.atomic
def company_received_invoice_create(request):
    user_profile = get_object_or_404(UserProfile, user=request.user)
    user_emp = user_profile.login_emp
    user_byear = user_profile.byear  # Byear instance
    
    
    if request.method == "POST":
        form = CompanyReceivedInvoiceForm(request.POST)
        if form.is_valid():
            invoice = form.save(commit=False)
            invoice.created_by = user_emp
            invoice.byear = user_byear
            invoice.save()
            messages.success(request, "Invoice created successfully!")
            return redirect("product:company_received_invoice_list")
    else:
        form = CompanyReceivedInvoiceForm()

    return render(request, "product/product/company_received_invoice/company_received_invoice_form.html", {
        "form": form,
        "title": "Add Invoice"
    })


@login_required
@transaction.atomic
def company_received_invoice_update(request, pk):
    user_profile = get_object_or_404(UserProfile, user=request.user)
    user_emp = user_profile.login_emp
    user_byear = user_profile.byear  # Byear instance
    print(f"User Byear: {user_byear}")

    invoice = get_object_or_404(CompanyReceivedInvoice, pk=pk)

    if request.method == "POST":
        form = CompanyReceivedInvoiceForm(request.POST, instance=invoice)
        if form.is_valid():
            invoice = form.save(commit=False)
            invoice.created_by = user_emp
            invoice.byear = user_byear
            invoice.save()
            messages.success(request, "Invoice updated successfully!")
            return redirect("product:company_received_invoice_list")
    else:
        form = CompanyReceivedInvoiceForm(instance=invoice)

    return render(request, "product/product/company_received_invoice/company_received_invoice_form.html", {
        "form": form,
        "title": "Update Invoice"
    })


@login_required
def company_received_invoice_delete(request, pk):
    invoice = get_object_or_404(CompanyReceivedInvoice, pk=pk)
    if request.method == 'POST':
        invoice.delete()
        messages.success(request, 'Invoice deleted successfully!')
        return redirect('product:company_received_invoice_list')
    return render(request, 'product/product/company_received_invoice/confirm_delete.html', {
        'invoice': invoice
    })


#==============================
# Product Received Views
#============================

from django.shortcuts import render, redirect, get_object_or_404
from django.urls import reverse_lazy
from django.views.generic import ListView, CreateView, UpdateView, DeleteView, DetailView
from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin
from django.http import JsonResponse, HttpResponseForbidden, HttpResponse
from django.db.models import Q, Sum, F
from django.core.paginator import Paginator
from django.utils import timezone
from django.views.decorators.http import require_GET, require_POST
from django.contrib.auth.decorators import login_required
import json
import csv
from datetime import datetime, timedelta

from .models import ProductReceived, CompanyReceivedInvoice, ProductStock
from .forms import ProductReceivedForm
from product.models import Product
from account.models import Company



# ==============================================
# FUNCTION-BASED VIEWS
# ==============================================

from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db.models import Q, Sum
from django.shortcuts import render
from product.models import ProductReceived, Product, Company
from product.models import CompanyReceivedInvoice

@login_required
def product_received_list(request):
    receipts = ProductReceived.objects.select_related(
        'invoice', 'product', 'com_id', 'invoice__byear', 'invoice__product_company'
    ).order_by('-receive_date', '-id')

    # --- Filters ---
    search_query = request.GET.get('search', '')
    if search_query:
        receipts = receipts.filter(
            Q(invoice__invoice_no__icontains=search_query) |
            Q(product__product_name__icontains=search_query) |
            Q(note__icontains=search_query)
        )

    date_from = request.GET.get('date_from')
    date_to = request.GET.get('date_to')
    if date_from:
        receipts = receipts.filter(receive_date__gte=date_from)
    if date_to:
        receipts = receipts.filter(receive_date__lte=date_to)

    company_id = request.GET.get('company')
    if company_id:
        receipts = receipts.filter(com_id_id=company_id)

    product_id = request.GET.get('product')
    if product_id:
        receipts = receipts.filter(product_id=product_id)

    invoice_id = request.GET.get('invoice')
    if invoice_id:
        receipts = receipts.filter(invoice_id=invoice_id)

    # --- Pagination ---
    paginator = Paginator(receipts, 20)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    # --- Summary ---
    total_quantity = receipts.aggregate(Sum('product_quantity'))['product_quantity__sum'] or 0
    total_price = receipts.aggregate(Sum('total_price'))['total_price__sum'] or 0

    context = {
        'page_obj': page_obj,
        'receipts': page_obj.object_list,
        'search_query': search_query,
        'date_from': date_from,
        'date_to': date_to,
        'company_id': company_id,
        'product_id': product_id,
        'invoice_id': invoice_id,
        'companies': Company.objects.all().order_by('cname'),
        'products': Product.objects.all().order_by('product_name'),
        'invoices': CompanyReceivedInvoice.objects.all().order_by('-invoice_date'),
        'total_quantity': total_quantity,
        'total_price': total_price,
        'total_count': receipts.count(),
    }

    return render(request, 'product/product/product_received/received_list.html', context)


# @login_required
# def product_received_create(request):
#     """
#     Function-based create view
#     """
#     if request.method == 'POST':
#         form = ProductReceivedForm(request.POST)
#         if form.is_valid():
#             receipt = form.save()
            
#             # Update stock
#             update_stock_on_receipt(receipt)
            
#             messages.success(
#                 request,
#                 f'Product receipt for "{receipt.product.product_name}" created successfully!'
#             )
            
#             # Redirect based on button clicked
#             if 'save_and_add' in request.POST:
#                 return redirect('product:product_received_create')
#             return redirect('product:product_received_list')
#         else:
#             messages.error(request, 'Please correct the errors below.')
#     else:
#         form = ProductReceivedForm()
    
#     context = {
#         'form': form,
#         'title': 'Create New Product Receipt',
#         'submit_text': 'Create Receipt',
#         'show_save_and_add': True,
#     }
    
#     return render(request, 'product/product/product_received/form.html', context)







from .utils import update_stock_on_receipt, adjust_stock_on_update, adjust_stock_on_delete

# -------------------------
# Create Product Receipt
# -------------------------

from django.http import JsonResponse
from .models import CompanyReceivedInvoice

def get_invoice_products(request, invoice_id):
    invoice = CompanyReceivedInvoice.objects.filter(id=invoice_id).first()

    if not invoice:
        return JsonResponse({'products': []})

    # যদি invoice এর সাথে related products থাকে (assumption: ProductReceived)
    products = invoice.product_receives.select_related('product').all()

    data = [
        {
            'id': r.product.id,
            'name': r.product.product_name
        }
        for r in products
    ]

    return JsonResponse({'products': data})


import re
from django.shortcuts import render, get_object_or_404, redirect
from django.contrib import messages
from django.db import transaction
from django.contrib.auth.decorators import login_required
from .models import ProductReceived, ProductBill, CompanyReceivedInvoice,ProductStock
from account.models import Company, UserProfile
from .forms import ProductReceivedForm
# from .views import increase_received_stock, update_stock_on_receipt  # adjust imports

@login_required
@transaction.atomic
def product_received_create(request):
    user_profile = get_object_or_404(UserProfile, user=request.user)
    user_com = user_profile.com_id
    user_emp = user_profile.login_emp    
    user_byear = user_profile.byear

    if request.method == 'POST':
        form = ProductReceivedForm(request.POST, user_com=user_com, user_emp=user_emp)
        form.instance.com_id = user_com
        form.instance.created_by = user_emp
        form.instance.byear = user_byear


        if form.is_valid():
            receipt = form.save(commit=False)
            # Compute total price
            receipt.total_price = (receipt.product_quantity or 0) * (receipt.product_unit_price or 0)
            receipt.save()

            # Update stock
            # increase_received_stock(product=receipt.product, com_id=user_com, quantity=receipt.product_quantity)
            # update_stock_on_receipt(receipt)

            # 🔹 Safely fetch the invoice
            invoice_record = None
            product_company = None
            if receipt.invoice:
                invoice_no_str = getattr(receipt.invoice, 'invoice_no', '')
                match = re.search(r'\d{8}-\d{4}', invoice_no_str)
                invoice_no_only = match.group(0) if match else invoice_no_str.strip()
                invoice_record = CompanyReceivedInvoice.objects.filter(invoice_no=invoice_no_only).first()
                if invoice_record:
                    product_company = invoice_record.product_company

            if not invoice_record or not product_company:
                messages.warning(request, "Warning: Could not find related invoice or product company for bill entry.")
            else:
                # 🔹 Create ProductBill
                ProductBill.objects.create(
                    pc_code=product_company,
                    sfdate=receipt.receive_date,
                    invoice=receipt.invoice,
                    debt_bill=receipt.total_price,
                    credit_bill=0,
                    Descr=f"{receipt.note or ''} | Price: {receipt.product_unit_price or ''} | Qty: {receipt.product_quantity or ''} | Total: {receipt.total_price or ''}",
                    com_id=receipt.com_id,
                    entryperson=receipt.created_by,
                    byear=user_byear,
                    image=receipt.bill_image if hasattr(receipt, 'bill_image') else None
                )
                print(f"Product Company ID for bill entry: {product_company.prod_com_code}")

            messages.success(request, f'Product receipt for "{receipt.product.product_name}" created successfully!')

            if 'save_and_add' in request.POST:
                return redirect('product:product_received_create')

            return redirect('product:product_received_list')

        else:
            for field, errors in form.errors.items():
                label = form.fields[field].label if field in form.fields else field
                for error in errors:
                    messages.error(request, f"{label}: {error}")

    else:
        form = ProductReceivedForm(user_com=user_com, user_emp=user_emp)

    return render(request, 'product/product/product_received/form.html', {
        'form': form,
        'title': 'Create New Product Receipt',
        'submit_text': 'Create Receipt',
        'show_save_and_add': True,
    })
    
# ===============================
# Admin Configuration

from django.db.models import Q

@login_required
def bill_date_search(request):
    from_date = request.GET.get('from_date')
    to_date = request.GET.get('to_date')
    search = request.GET.get('search', '')
    search = search.strip()  # ✅ Remove leading/trailing spaces
    
    productbills = ProductBill.objects.all().order_by('bill_no')
    
    # Date range search           
    if from_date and to_date:
        productbills = productbills.filter(sfdate__range=[from_date,to_date])
    
    # Only from date    
    elif from_date:
       productbills = productbills.filter(sfdate__gte=from_date)
        
    elif to_date:
        productbills = productbills.filter(sfdate__lte=to_date)   
        
    # Text search (Bill No / CG ID)
    
    if search:
        productbills = productbills.filter(
        Q(bill_no__icontains=search) |
        Q(invoice__invoice_no__icontains=search) |
        Q(pc_code__prod_com_code__icontains=search) |
        Q(pc_code__name__icontains=search)
    )   
    totals = productbills.aggregate(
    total_credit=Sum('credit_bill'),
    total_debt=Sum('debt_bill')
   )

    total_credit = totals['total_credit'] or 0
    total_debt = totals['total_debt'] or 0

    dues = total_debt - total_credit
        
    return render(request, 'product/payment/bill_date_search.html',
                  {'from_date' : from_date,
                   'to_date' : to_date,
                   'search' :  search,
                   'productbills' : productbills,     
                    'totals' : totals,
                    'dues' : dues,
                      })

@login_required
def invoice_search(request):
    user_profile = get_object_or_404(UserProfile, user=request.user)
    user_com = user_profile.com_id,
    user_byear = user_profile.byear


    search = request.GET.get('search', '')
    search = search.strip()  # ✅ Remove leading/trailing spaces
    
    invoices = ProductReceived.objects.filter(com_id=user_com).order_by('-receive_date').order_by('-id')
    
    if search:
        invoices = invoices.filter(
            Q(invoice__invoice_no__icontains=search)|
            Q(invoice__product_company__name__icontains=search)|
            Q(invoice__product_company__product_name__icontains=search)
        )
    
    return render(request, 'product/payment/invoice_search.html', {
        'invoices': invoices,
        'search': search,
    })  
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.shortcuts import render, get_object_or_404, redirect
from django.contrib import messages

from .stock_helpers import update_product_stock


@login_required
@transaction.atomic
def product_received_update(request, pk):

    user_profile = get_object_or_404(UserProfile, user=request.user)
    user_com = user_profile.com_id
    user_emp = user_profile.login_emp
    user_byear = user_profile.byear

    receipt = get_object_or_404(
        ProductReceived,
        pk=pk,
        com_id=user_com
    )

    old_product = receipt.product
    old_qty = receipt.product_quantity

    if request.method == "POST":

        form = ProductReceivedForm(
            request.POST,
            instance=receipt,
            user_com=user_com,
            user_emp=user_emp
        )

        if form.is_valid():

            updated_receipt = form.save(commit=False)
            updated_receipt.com_id = user_com
            updated_receipt.created_by = user_emp

            # ---------------------------
            # Assign Byear
            # ---------------------------
            invoice_obj = updated_receipt.invoice

            if invoice_obj:
                updated_receipt.byear = invoice_obj.byear
            else:
                updated_receipt.byear = user_byear

            # ---------------------------
            # Price Calculation
            # ---------------------------
            new_product = updated_receipt.product
            new_qty = updated_receipt.product_quantity

            unit_price = updated_receipt.product_unit_price or 0

            updated_receipt.total_price = (
                new_qty * unit_price
            )

            updated_receipt.save()

            # ---------------------------
            # STOCK UPDATE
            # ---------------------------
            if old_product != new_product:

                # Recalculate old product stock
                update_product_stock(
                    product=old_product,
                    byear=user_byear,  # or invoice_obj.byear
                    com_id=user_com
                )

                # Recalculate new product stock
                update_product_stock(
                    product=new_product,
                    com_id=user_com,
                    byear=user_byear  # or invoice_obj.byear
                )

            else:

                # Same product, quantity edited
                update_product_stock(
                    product=new_product,
                    com_id=user_com
                )

            # ---------------------------
            # BILL ENTRY
            # ---------------------------
            product_company = invoice_obj.product_company

            qs = ProductBill.objects.filter(
                invoice=invoice_obj,
                pc_code=product_company
            )

            bill_data = {
                "sfdate": updated_receipt.receive_date,
                "debt_bill": updated_receipt.total_price,
                "credit_bill": 0,
                "Descr": (
                    f"{updated_receipt.note or ''} | "
                    f"Unit Price: {unit_price} | "
                    f"Qty: {new_qty} | "
                    f"Total: {updated_receipt.total_price}"
                ),
                "com_id": user_com,
                "entryperson": user_emp,
                "byear": invoice_obj.byear
            }

            if qs.exists():
                qs.update(**bill_data)
            else:
                ProductBill.objects.create(
                    invoice=invoice_obj,
                    pc_code=product_company,
                    **bill_data
                )

            messages.success(
                request,
                f'Receipt for "{new_product.product_name}" updated successfully!'
            )

            return redirect(
                "product:product_received_list"
            )

        else:

            for field, errors in form.errors.items():

                label = (
                    form.fields.get(field).label
                    if field in form.fields
                    else field
                )

                for error in errors:
                    messages.error(
                        request,
                        f"{label}: {error}"
                    )

    else:

        form = ProductReceivedForm(
            instance=receipt,
            user_com=user_com,
            user_emp=user_emp
        )

    return render(
        request,
        "product/product/product_received/form.html",
        {
            "form": form,
            "title": "Update Product Receipt",
            "submit_text": "Update Receipt",
            "show_save_and_add": False,
        }
    )



# -------------------------
# Delete Product Receipt
# -------------------------
@login_required
def product_received_delete(request, pk):

    user_profile = get_object_or_404(UserProfile, user=request.user)
    user_com = user_profile.com_id

    receipt = get_object_or_404(
        ProductReceived,
        pk=pk,
        com_id=user_com
    )

    if request.method == "POST":

        product = receipt.product
        company = receipt.com_id
        byear = receipt.byear   # ✅ ADD THIS

        receipt.delete()

        update_product_stock(
            product=product,
            com_id=company,
            byear=byear
        )

        messages.success(
            request,
            "Product receipt deleted successfully!"
        )

        return redirect("product:product_received_list")

    return render(request, "product/product/product_received/confirm_delete.html", {
        "receipt": receipt,
        "title": "Delete Product Receipt",
    })
#==============================================================

@login_required
def product_received_detail(request, pk):
    """
    Function-based detail view
    """
    user_profile = get_object_or_404(UserProfile, user=request.user)
    user_com = user_profile.com_id
    receipt = get_object_or_404(ProductReceived, pk=pk)
    
    # Get stock information
    try:
        stock = ProductStock.objects.get(
            product=receipt.product,
            com_id=user_com
        )
    except ProductStock.DoesNotExist:
        stock = None
    
    context = {
        'receipt': receipt,
        'stock': stock,
    }
    
    return render(request, 'product/product/product_received/detail.html', context)

# def add_product_bill_entry(receipt):
    # # collect Product Company ID for bill entry
    # invoice_str = receipt.invoice.invoice_no                             
    # import re
    # match = re.search(r'\d{8}-\d{4}', invoice_str)
    # if match:
    #     invoice_no_only = match.group(0) # "20260210-0001"
    # else:
    #     invoice_no_only = invoice_str.strip()  
              
    # invoice_record = CompanyReceivedInvoice.objects.filter(
    #     invoice_no=invoice_no_only
    # ).first()
                    
    # product_company = invoice_record.product_company
    # product_company_id = product_company.prod_com_code
    
    # print(f"Product Company ID for bill entry: {product_company_id}")
    
    # # bill added in bill table
    # ProductBill.objects.create( 
    #     pc_code = product_company,                                      
    #     sfdate=receipt.receive_date,
    #     invoice=receipt.invoice,                
    #     debt_bill=receipt.total_price,
    #     credit_bill=0,
    #     Descr=f"{receipt.note} | Price: {receipt.product_unit_price or ''} | Qty: {receipt.product_quantity or ''} | Total: {receipt.total_price or ''}",
    #     image=receipt.bill_image,
    #     com_id=receipt.com_id,
    #     entryperson=receipt.created_by,
    #     byear=receipt.receive_date.year
    # )
# views.py
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.db import transaction
from django.contrib.auth.decorators import login_required
from .models import ProductBill, ProductReceived, ProductCompany 
from account.models import Company, Employee_Info, UserProfile
from .forms import ProductBillCreditForm

@login_required
@transaction.atomic
def product_bill_create(request, receipt_id=None):
    """
    Create a new ProductBill entry linked to a ProductReceived receipt.
    If receipt_id is provided, pre-fill some fields.
    """
    # Get user profile for company and employee
    user_profile = get_object_or_404(UserProfile, user=request.user)
    user_com = user_profile.com_id  # Company instance
    user_emp = user_profile.login_emp  # Employee instance
    user_byear = user_profile.byear

    receipt = None
    if receipt_id:
        receipt = get_object_or_404(ProductReceived, id=receipt_id)

    if request.method == "POST":
        form = ProductBillCreditForm(request.POST, request.FILES, com_id=user_com)
        if form.is_valid():
            bill = form.save(commit=False)
            bill.credit_bill = request.POST.get('credit_bill') or 0
            bill.debt_bill = request.POST.get('debt_bill') or 0
            bill.image = request.FILES.get('image')  # Handle file upload

            # Auto-fill fields from receipt if provided
            if receipt:
                bill.invoice = receipt.invoice
                bill.pc_code = receipt.invoice.product_company if receipt.invoice else None
                # bill.debt_bill = receipt.total_price

            # Always set these
            bill.com_id = user_com
            bill.entryperson = user_emp
            bill.byear = user_byear
            bill.save()

            messages.success(request, f'Product Bill "{bill.bill_no}" created successfully!')
            return redirect('product:bill_date_search')
        else:
            messages.error(request, "Please correct the errors below.")

    else:
        # Initial data when GET request
        initial_data = {}
        if receipt:
            initial_data = {
                'debt_bill': receipt.total_price,
                'sfdate': receipt.receive_date,
                'pc_code': receipt.invoice.product_company.pk if receipt.invoice else None,
                'invoice': receipt.invoice.pk if receipt.invoice else None,
            }

        form = ProductBillCreditForm(initial=initial_data, com_id=user_com)

    context = {
        'form': form,
        'receipt': receipt,
        'title': 'Add Product Bill',
        'submit_text': 'Create Bill',
    }
    return render(request, 'product/payment/add_bill.html', context)

@login_required
@transaction.atomic
def product_bill_update(request, bill_no):
    user_profile = get_object_or_404(UserProfile, user=request.user)
    user_com = user_profile.com_id

    """
    Update an existing ProductBill.
    """
    bill = get_object_or_404(ProductBill, bill_no=bill_no)

    if request.method == "POST":
        form = ProductBillCreditForm(request.POST, request.FILES, instance=bill, com_id=user_com)
        if form.is_valid():
            form.save()
            messages.success(request, f'Product Bill "{bill.bill_no}" updated successfully!')
            return redirect('product:bill_date_search')
        else:
            messages.error(request, "Please correct the errors below.")
    else:
        form = ProductBillCreditForm(instance=bill, com_id=user_com)

    context = {
        'form': form,
        'bill': bill,
        'title': f'Update Product Bill: {bill.bill_no}',
        'submit_text': 'Update Bill',
    }
    return render(request, 'product/payment/add_bill.html', context)

@login_required
def product_bill_delete(request, bill_no):
    user_profile = get_object_or_404(UserProfile, user=request.user)
    user_com = user_profile.com_id
    """
    Delete a ProductBill.
    """
    bill = get_object_or_404(ProductBill, bill_no=bill_no)

    if request.method == "POST":
        bill.delete()
        messages.success(request, f'Product Bill "{bill.bill_no}" deleted successfully!')
        return redirect('product:bill_date_search')

    context = {
        'bill': bill,
        'title': f'Delete Product Bill: {bill.bill_no}',
    }
    return render(request, 'product/payment/confirm_delete.html', context)
@login_required
def product_bill_detail(request, bill_no):
    user_profile = get_object_or_404(UserProfile, user=request.user)
    user_com = user_profile.com_id
    """
    Detail view for a ProductBill.
    """
    bill = get_object_or_404(ProductBill, bill_no=bill_no)
    context = {
        'bill': bill,
        'title': f'Product Bill Details: {bill.bill_no}',
    }
    return render(request, 'product/payment/detail.html', context)

# ==============================================
# AJAX/API VIEWS
# ==============================================

@login_required
@require_GET
def ajax_get_invoices_by_company(request):
    """
    AJAX view to get invoices for selected company
    """
    company_id = request.GET.get('company_id')
    
    if not company_id:
        return JsonResponse({'error': 'Company ID is required'}, status=400)
    
    invoices = CompanyReceivedInvoice.objects.filter(
        product_company__company_id=company_id
    ).order_by('-invoice_date').values('id', 'invoice_no', 'invoice_date')
    
    data = [
        {
            'id': invoice['id'],
            'text': f"{invoice['invoice_no']} ({invoice['invoice_date']})",
            'invoice_no': invoice['invoice_no'],
            'invoice_date': invoice['invoice_date'].strftime('%Y-%m-%d'),
        }
        for invoice in invoices
    ]
    
    return JsonResponse({'results': data})

from django.http import JsonResponse
from product.models import CompanyReceivedInvoice, Product

def get_products_by_invoice(request):
    invoice_id = request.GET.get('invoice_id')
    if not invoice_id:
        return JsonResponse([], safe=False)
    try:
        invoice = CompanyReceivedInvoice.objects.select_related('product_company').get(id=invoice_id)
        products = Product.objects.filter(
            prod_com_code=invoice.product_company
        ).values('id', 'product_code', 'product_name')
        return JsonResponse(list(products), safe=False)
    except CompanyReceivedInvoice.DoesNotExist:
        return JsonResponse([], safe=False)

@login_required
@require_GET
def ajax_get_product_details(request):
    """
    AJAX view to get product details
    """
    product_id = request.GET.get('product_id')
    
    if not product_id:
        return JsonResponse({'error': 'Product ID is required'}, status=400)
    
    try:
        product = Product.objects.get(id=product_id)
        data = {
            'id': product.id,
            'name': product.product_name,
            'code': product.product_code or '',
            'unit': getattr(product, 'unit', '') or '',
            'price': float(getattr(product, 'price', 0) or 0),
        }
        return JsonResponse(data)
    except Product.DoesNotExist:
        return JsonResponse({'error': 'Product not found'}, status=404)


@login_required
@require_GET
def ajax_check_stock(request):
    """
    AJAX view to check current stock
    """
    product_id = request.GET.get('product_id')
    company_id = request.GET.get('company_id')
    
    if not product_id or not company_id:
        return JsonResponse({'error': 'Product ID and Company ID are required'}, status=400)
    
    try:
        stock = ProductStock.objects.get(
            product_id=product_id,
            company_id=company_id
        )
        data = {
            'opening_stock': float(stock.opening_stock),
            'received_stock': float(stock.received_stock),
            'deliver_stock': float(stock.deliver_stock),
            'closing_stock': float(stock.closing_stock),
            'available_stock': float(stock.closing_stock),
        }
        return JsonResponse(data)
    except ProductStock.DoesNotExist:
        return JsonResponse({
            'opening_stock': 0,
            'received_stock': 0,
            'deliver_stock': 0,
            'closing_stock': 0,
            'available_stock': 0,
        })


@login_required
@require_POST
def ajax_create_receipt(request):
    """
    AJAX view to create receipt via API
    """
    try:
        data = json.loads(request.body)
        form = ProductReceivedForm(data)
        
        if form.is_valid():
            receipt = form.save()
            
            # Update stock
            update_stock_on_receipt(receipt)
            
            return JsonResponse({
                'success': True,
                'message': 'Product receipt created successfully',
                'receipt': {
                    'id': receipt.id,
                    'product': receipt.product.product_name,
                    'quantity': float(receipt.product_quantity),
                    'date': receipt.receive_date.strftime('%Y-%m-%d'),
                    'invoice': receipt.invoice.invoice_no,
                }
            })
        else:
            errors = {field: error[0] for field, error in form.errors.items()}
            return JsonResponse({
                'success': False,
                'errors': errors
            }, status=400)
            
    except json.JSONDecodeError:
        return JsonResponse({
            'success': False,
            'error': 'Invalid JSON data'
        }, status=400)


# ==============================================
# EXPORT VIEWS
# ==============================================

@login_required
def export_receipts_csv(request):
    """
    Export receipts to CSV
    """
    response = HttpResponse(content_type='text/csv')
    response['Content-Disposition'] = 'attachment; filename="product_receipts.csv"'
    
    writer = csv.writer(response)
    
    # Write header
    writer.writerow([
        'Receive Date', 'Invoice No', 'Product', 'Quantity',
        'Company', 'Product Company', 'Notes', 'Created At'
    ])
    
    # Get filtered receipts
    receipts = ProductReceived.objects.all().select_related(
        'invoice', 'product', 'com_id', 'invoice__product_company'
    ).order_by('-receive_date')
    
    # Apply filters if any
    date_from = request.GET.get('date_from')
    date_to = request.GET.get('date_to')
    company_id = request.GET.get('company')
    
    if date_from:
        receipts = receipts.filter(receive_date__gte=date_from)
    if date_to:
        receipts = receipts.filter(receive_date__lte=date_to)
    if company_id:
        receipts = receipts.filter(com_id_id=company_id)
    
    # Write data
    for receipt in receipts:
        writer.writerow([
            receipt.receive_date.strftime('%Y-%m-%d'),
            receipt.invoice.invoice_no,
            receipt.product.product_name,
            float(receipt.product_quantity),
            receipt.com_id.name,
            receipt.invoice.product_company.name,
            receipt.note or '',
            receipt.created_at.strftime('%Y-%m-%d %H:%M:%S') if hasattr(receipt, 'created_at') else '',
        ])
    
    return response


@login_required
def export_receipts_pdf(request):
    """
    Export receipts to PDF (requires reportlab)
    """
    try:
        from reportlab.lib.pagesizes import letter
        from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph
        from reportlab.lib.styles import getSampleStyleSheet
        from reportlab.lib import colors
        from io import BytesIO
        
        # Get filtered receipts
        receipts = ProductReceived.objects.all().select_related(
            'invoice', 'product', 'com_id', 'invoice__product_company'
        ).order_by('-receive_date')
        
        # Apply filters
        date_from = request.GET.get('date_from')
        date_to = request.GET.get('date_to')
        
        if date_from:
            receipts = receipts.filter(receive_date__gte=date_from)
        if date_to:
            receipts = receipts.filter(receive_date__lte=date_to)
        
        # Create PDF
        buffer = BytesIO()
        doc = SimpleDocTemplate(buffer, pagesize=letter)
        elements = []
        
        # Add title
        styles = getSampleStyleSheet()
        title = Paragraph("Product Receipts Report", styles['Title'])
        elements.append(title)
        
        # Add date range if any
        if date_from or date_to:
            date_range = f"Date Range: {date_from or 'Start'} to {date_to or 'End'}"
            elements.append(Paragraph(date_range, styles['Normal']))
        
        elements.append(Paragraph(" ", styles['Normal']))  # Spacer
        
        # Create table data
        data = [['Date', 'Invoice', 'Product', 'Quantity', 'Company', 'Notes']]
        
        for receipt in receipts:
            data.append([
                receipt.receive_date.strftime('%Y-%m-%d'),
                receipt.invoice.invoice_no,
                receipt.product.product_name,
                str(float(receipt.product_quantity)),
                receipt.com_id.name,
                receipt.note or '',
            ])
        
        # Create table
        table = Table(data)
        table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.grey),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
            ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, 0), 12),
            ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
            ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
            ('GRID', (0, 0), (-1, -1), 1, colors.black),
        ]))
        
        elements.append(table)
        
        # Add summary
        total_quantity = sum(r.product_quantity for r in receipts)
        elements.append(Paragraph(f"Total Quantity Received: {float(total_quantity):,.2f}", styles['Normal']))
        elements.append(Paragraph(f"Total Receipts: {receipts.count()}", styles['Normal']))
        
        # Build PDF
        doc.build(elements)
        
        # Get PDF value
        pdf = buffer.getvalue()
        buffer.close()
        
        # Create HTTP response
        response = HttpResponse(content_type='application/pdf')
        response['Content-Disposition'] = 'attachment; filename="product_receipts_report.pdf"'
        response.write(pdf)
        return response
        
    except ImportError:
        messages.error(request, "PDF export requires reportlab library.")
        return redirect('product:product_received_list')


# ==============================================
# DASHBOARD/REPORT VIEWS
# ==============================================



from decimal import Decimal
from django.db.models import Sum, Count
from django.db.models.functions import Coalesce
from django.utils import timezone
from datetime import timedelta
from product.models import ProductReceived
from django.db.models import Value, DecimalField

@login_required
def receipts_dashboard(request):
    today = timezone.now().date()
    start_of_month = today.replace(day=1)

    base_qs = ProductReceived.objects.all()

    total_receipts = base_qs.count()

    total_quantity = base_qs.aggregate(
        total=Coalesce(Sum('product_quantity'), Decimal('0'))
    )['total']

    monthly_qs = base_qs.filter(receive_date__gte=start_of_month)

    monthly_receipts = monthly_qs.count()

    monthly_quantity = monthly_qs.aggregate(
        total=Coalesce(Sum('product_quantity'), Decimal('0'))
    )['total']

    recent_receipts = base_qs.select_related('product', 'invoice')[:10]

    top_products = base_qs.values('product__product_name').annotate(
        total_quantity=Coalesce(Sum('product_quantity'), Decimal('0')),
        count=Count('id')
    ).order_by('-total_quantity')[:10]

    monthly_data = []
    for i in range(6):
        month_start = start_of_month - timedelta(days=i * 30)
        month_end = month_start + timedelta(days=30)

        month_qs = base_qs.filter(
            receive_date__gte=month_start,
            receive_date__lt=month_end
        )

        month_quantity = month_qs.aggregate(
            total=Coalesce(Sum('product_quantity'), Decimal('0'))
        )['total']

        monthly_data.append({
            'month': month_start.strftime('%b %Y'),
            'quantity': float(month_quantity),
        })

    monthly_data.reverse()

    return render(request, 'product/product/product_received/dashboard.html', {
        'total_receipts': total_receipts,
        'total_quantity': float(total_quantity),
        'monthly_receipts': monthly_receipts,
        'monthly_quantity': float(monthly_quantity),
        'recent_receipts': recent_receipts,
        'top_products': top_products,
        'monthly_data': monthly_data,
    })
    
    

@login_required
def stock_report(request):
    """
    Stock report view
    """
    stocks = ProductStock.objects.all().select_related('product', 'com_id')
    
    # Filter by company if specified
    company_id = request.GET.get('company')
    if company_id:
        stocks = stocks.filter(company_id=company_id)
    
    # Filter by product if specified
    product_id = request.GET.get('product')
    if product_id:
        stocks = stocks.filter(product_id=product_id)
    
    # Search
    search_query = request.GET.get('search', '')
    if search_query:
        stocks = stocks.filter(
            Q(product__product_name__icontains=search_query) |
            Q(company__name__icontains=search_query)
        )
    
    context = {
        'stocks': stocks,
        'companies': Company.objects.all(),
        'products': Product.objects.all(),
        'company_id': company_id,
        'product_id': product_id,
        'search_query': search_query,
    }
    
    return render(request, 'product/product/product_received/stock_report.html', context)


# ==============================================
# HELPER FUNCTIONS
# ==============================================

def update_stock_on_receipt(receipt):
    """
    Update ProductStock when a product receipt is created or updated.
    """
    # Use filter().first() + create if needed
    stock = ProductStock.objects.filter(
        product=receipt.product,
        com_id=receipt.com_id
    ).first()

    if not stock:
        # create new stock row if doesn't exist
        stock = ProductStock.objects.create(
            product=receipt.product,
            com_id=receipt.com_id,
            opening_stock=0,
            received_stock=receipt.product_quantity,
            deliver_stock=0,
            closing_stock=receipt.product_quantity
        )
    else:
        # update existing stock
        stock.received_stock += receipt.product_quantity
        stock.closing_stock = stock.opening_stock + stock.received_stock - stock.deliver_stock
        stock.save()

    print(f"Stock updated: product={stock.product}, received={stock.received_stock}, closing={stock.closing_stock}")

def adjust_stock_on_update(receipt, quantity_diff):
    """Adjust stock when receipt quantity changes"""
    try:
        stock = ProductStock.objects.get(
            product=receipt.product,
            com_id=receipt.com_id
        )
        stock.received_stock += quantity_diff
        stock.closing_stock = stock.opening_stock + stock.received_stock - stock.deliver_stock
        stock.save()
    except ProductStock.DoesNotExist:
        # Create new if doesn't exist
        ProductStock.objects.create(
            product=receipt.product,
            com_id=receipt.com_id,
            opening_stock=0,
            received_stock=receipt.product_quantity,
            deliver_stock=0,
            closing_stock=receipt.product_quantity,
        )


def adjust_stock_on_delete(receipt):
    """Reduce stock when receipt is deleted"""
    try:
        stock = ProductStock.objects.get(
            product=receipt.product,
            com_id=receipt.com_id
        )
        stock.received_stock -= receipt.product_quantity
        stock.closing_stock = stock.opening_stock + stock.received_stock - stock.deliver_stock
        stock.save()
    except ProductStock.DoesNotExist:
        pass
# ============================================== 
# Company Received Invoice Views
# ==============================================  

@login_required
def company_received_invoice_list_func(request):
    invoices = CompanyReceivedInvoice.objects.select_related('product_company')

    search = request.GET.get('search')
    start_date = request.GET.get('start_date')
    end_date = request.GET.get('end_date')

    if search:
        invoices = invoices.filter(invoice_no__icontains=search)

    if start_date and end_date:
        invoices = invoices.filter(invoice_date__range=[start_date, end_date])

    return render(
        request,
        'product/product/company_received_invoice/company_received_invoice_list.html',
        {'invoices': invoices}
    )
 


# @login_required
# def company_received_invoice_list(request):
#     invoices = CompanyReceivedInvoice.objects.select_related(
#         'product_company'
#     )

#     return render(
#         request,
#         'product/product/company_received_invoice/company_received_invoice_list.html',
#         {'invoices': invoices}
#     )




# ==============================================
#company Delivery Invoice and Product Delivery Views
# ==============================================    
from django.contrib.auth.decorators import login_required
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.core.paginator import Paginator
from django.db.models import Q

from .models import CompanyDeliveryInvoice
from .forms import CompanyDeliveryInvoiceForm

# ==============================================
# Company Delivery Invoice Views
# ==============================================

@login_required
def company_delivery_invoice_create(request):
    if request.method == 'POST':
        form = CompanyDeliveryInvoiceForm(request.POST)
        if form.is_valid():
            invoice = form.save(commit=False)
            
            # 🔥 logged-in userprofile থেকে delivery_by সেট
            userprofile = UserProfile.objects.get(user=request.user)
            invoice.delivery_by = userprofile.login_emp
            invoice.created_by = request.user
            
            invoice.save()
            messages.success(request, "Delivery invoice created successfully")
            return redirect('product:company_delivery_invoice_list')
    else:
        form = CompanyDeliveryInvoiceForm()
    
    return render(request, 'product/product/company_delivery_invoice/form.html', {
        'form': form,
        'title': 'Create Delivery Invoice'
    })

@login_required
def company_delivery_invoice_list(request):
    invoices = CompanyDeliveryInvoice.objects.all().select_related('person')
    
    # Search functionality
    search_query = request.GET.get('search', '')
    if search_query:
        invoices = invoices.filter(
            Q(invoice_no__icontains=search_query) |
            Q(person__name__icontains=search_query) |
            Q(delivery_by__icontains=search_query)
        )
    
    # Pagination
    paginator = Paginator(invoices, 20)  # Show 20 invoices per page
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    return render(request, 'product/product/company_delivery_invoice/list.html', {
        'page_obj': page_obj,
        'search_query': search_query,
        'title': 'Delivery Invoices'
    })

@login_required
def company_delivery_invoice_detail(request, pk):
    invoice = get_object_or_404(CompanyDeliveryInvoice, pk=pk)
    return render(request, 'product/product/company_delivery_invoice/detail.html', {
        'invoice': invoice,
        'title': f'Invoice Details - {invoice.invoice_no}'
    })

@login_required
def company_delivery_invoice_update(request, pk):
    invoice = get_object_or_404(CompanyDeliveryInvoice, pk=pk)
    
    if request.method == 'POST':
        form = CompanyDeliveryInvoiceForm(request.POST, instance=invoice)
        if form.is_valid():
            invoice = form.save(commit=False)
            
            # Update delivery_by if needed
            userprofile = UserProfile.objects.get(user=request.user)
            if not invoice.delivery_by:
                invoice.delivery_by = userprofile.login_emp
            
            invoice.save()
            messages.success(request, "Delivery invoice updated successfully")
            return redirect('product:company_delivery_invoice_list')
    else:
        form = CompanyDeliveryInvoiceForm(instance=invoice)
    
    return render(request, 'product/product/company_delivery_invoice/form.html', {
        'form': form,
        'title': f'Update Invoice - {invoice.invoice_no}'
    })

@login_required
def company_delivery_invoice_delete(request, pk):
    invoice = get_object_or_404(CompanyDeliveryInvoice, pk=pk)
    
    if request.method == 'POST':
        invoice_no = invoice.invoice_no
        invoice.delete()
        messages.success(request, f"Invoice {invoice_no} deleted successfully")
        return redirect('product:company_delivery_invoice_list')
    
    return render(request, 'product/product/company_delivery_invoice/confirm_delete.html', {
        'invoice': invoice,
        'title': f'Delete Invoice - {invoice.invoice_no}'
    })



from django.db import transaction
from django.core.exceptions import ValidationError
from product.models import ProductStock


@transaction.atomic
def deliver_product_stock(*, product, company, quantity):

    stock = ProductStock.objects.select_for_update().get(
        product=product,
        com_id=company
    )

    if stock.closing_stock < quantity:
        raise ValidationError(
            f"Insufficient stock. Available: {stock.closing_stock}"
        )

    stock.deliver_stock += quantity
    stock.save()


# product/views.py
from django.shortcuts import render, get_object_or_404, redirect
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db import transaction
from .forms import ProductDeliveryForm
from .models import ProductDelivery
from account.models import  UserProfile
from .stock_service import deliver_product_stock, rollback_delivery_stock

@login_required
@transaction.atomic
def product_delivery_create(request):
    userprofile = get_object_or_404(UserProfile, user=request.user)
    user_com = userprofile.com_id

    if request.method == 'POST':
        form = ProductDeliveryForm(request.POST, user_com=user_com)

        # 🔑 IMPORTANT: set com_id BEFORE is_valid (safety)
        form.instance.com_id = user_com

        if form.is_valid():
            obj = form.save()

            # 🔥 STOCK REDUCE
            deliver_product_stock(
                product=obj.product,
                company=user_com,
                quantity=obj.product_quantity
            )

            messages.success(request, "Product delivered successfully")
            return redirect('product:delivery_list')
    else:
        form = ProductDeliveryForm(user_com=user_com)

    return render(
        request,
        'product/product/product_delivery/form.html',
        {'form': form}
    )

@login_required
def delivery_edit(request, pk):
    delivery = get_object_or_404(ProductDelivery, pk=pk)
    user_com = delivery.com_id

    if request.method == 'POST':
        form = ProductDeliveryForm(request.POST, instance=delivery, user_com=user_com)
        if form.is_valid():
            old_qty = delivery.product_quantity
            obj = form.save(commit=False)
            diff = obj.product_quantity - old_qty
            obj.save()
            # update stock
            if diff > 0:
                deliver_product_stock(product=obj.product, company=user_com, quantity=diff)
            elif diff < 0:
                rollback_delivery_stock(product=obj.product, company=user_com, quantity=abs(diff))
            messages.success(request, "Delivery updated successfully")
            return redirect('product:delivery_list')
    else:
        form = ProductDeliveryForm(instance=delivery, user_com=user_com)

    return render(request, 'product/product/product_delivery/form.html', {'form': form})


@login_required
@transaction.atomic
def delivery_delete(request, pk):
    delivery = get_object_or_404(ProductDelivery, pk=pk)
    user_com = delivery.com_id

    if request.method == 'POST':
        rollback_delivery_stock(product=delivery.product, company=user_com, quantity=delivery.product_quantity)
        delivery.delete()
        messages.success(request, "Delivery deleted & stock rolled back")
        return redirect('product:delivery_list')

    return render(request, 'product/product/product_delivery/confirm_delete.html', {'object': delivery})


@login_required
def delivery_list(request):
    # 🔐 Logged-in user's company
    userprofile = get_object_or_404(UserProfile, user=request.user)
    user_com = userprofile.com_id

    # 📦 Base queryset (company-wise)
    deliveries_qs = (
        ProductDelivery.objects
        .select_related('product', 'invoice')
        .filter(com_id=user_com)
        .order_by('-delivery_date', '-id')
    )

    # 🔍 Optional filters
    invoice_id = request.GET.get('invoice')
    if invoice_id:
        deliveries_qs = deliveries_qs.filter(invoice_id=invoice_id)

    start_date = request.GET.get('start_date')
    end_date = request.GET.get('end_date')
    if start_date and end_date:
        deliveries_qs = deliveries_qs.filter(
            delivery_date__range=(start_date, end_date)
        )

    # 📄 Pagination
    paginator = Paginator(deliveries_qs, 20)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    return render(
        request,
        'product/product/product_delivery/delivery_list.html',
        {
            'page_obj': page_obj,
            'deliveries': page_obj.object_list,
            'filters': {
                'invoice': invoice_id,
                'start_date': start_date,
                'end_date': end_date,
            },
        }
    )

# @login_required
# def product_received_list(request):
#     userprofile = get_object_or_404(UserProfile, user=request.user)
#     user_com = userprofile.com_id

#     receives = ProductReceived.objects.filter(
#         com_id=user_com
#     ).select_related('product', 'invoice').order_by('-id')
#     total_price = receives.aggregate(total=Sum('total_price'))['total'] or 0
#     return render(
#         request,
#         'product/product/product_received/received_list.html',
#         {'receives': receives, 'total_price': total_price}
#     )
  
  
  

