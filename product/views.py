from itertools import count
from django.shortcuts import render
from django.contrib.auth.decorators import login_required

# Create your views here.
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.views.generic import ListView, DetailView

from account.models import UserProfile
from bank import models
from product.stock_service import rollback_delivery_stock
from .models import ProductCompany, ProductDelivery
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

            # --- Generate product_code ---
            com_id_code = str(user_profile.com_id.pk)
            product_type_code = product.product_type_code   # model property

            # First letters of each word in product_name (max 3)
            words = product.product_name.split()
            name_letters = ''.join([w[0] for w in words if w]).upper()[:3]

            # Combine
            product.product_code = f'{com_id_code}{product_type_code}{name_letters}'

            # Assign com_id
            product.com_id = user_profile.com_id

            product.save()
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
    product = get_object_or_404(Product, pk=pk, com_id=user_profile.com_id)

    if request.method == 'POST':
        form = ProductForm(request.POST, instance=product)
        if form.is_valid():
            product = form.save(commit=False)

            # Regenerate product_code if name or type changed
            com_id_code = str(user_profile.com_id.pk)
            type_dict = {str(v[1]): str(v[0]) for v in Product._meta.get_field('product_type').choices}
            product_type_code = type_dict.get(product.product_type, '0')
            name_letters = ''.join([c for c in product.product_name if c.isalpha()][:3]).upper()
            product.product_code = f'{com_id_code}{product_type_code}{name_letters}'

            product.save()
            messages.success(request, 'Product updated successfully!')
            return redirect('Product:product_list')
    else:
        form = ProductForm(instance=product)

    return render(request, 'product//product/product_form.html', {'form': form, 'title': 'Update Product'})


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

@login_required
def company_received_invoice_list(request):
    query = request.GET.get('q', '')
    invoices = CompanyReceivedInvoice.objects.all().order_by('-invoice_date')

    if query:
        invoices = invoices.filter(
            Q(invoice_no__icontains=query) |
            Q(product_company__name__icontains=query) |
            Q(received_by__icontains=query)
        )

    return render(request, 'product/product/company_received_invoice/list.html', {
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
def company_received_invoice_create(request):
    if request.method == 'POST':
        form = CompanyReceivedInvoiceForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, 'Invoice created successfully!')
            return redirect('product:company_received_invoice_list_func')
    else:
        form = CompanyReceivedInvoiceForm()

    return render(request, 'product/product/company_received_invoice/form.html', {
        'form': form,
        'title': 'Add Invoice'
    })


@login_required
def company_received_invoice_update(request, pk):
    invoice = get_object_or_404(CompanyReceivedInvoice, pk=pk)
    if request.method == 'POST':
        form = CompanyReceivedInvoiceForm(request.POST, instance=invoice)
        if form.is_valid():
            form.save()
            messages.success(request, 'Invoice updated successfully!')
            return redirect('product:company_received_invoice_detail_func', pk=invoice.pk)
    else:
        form = CompanyReceivedInvoiceForm(instance=invoice)

    return render(request, 'product/product/company_received_invoice/form.html', {
        'form': form,
        'title': 'Update Invoice'
    })


@login_required
def company_received_invoice_delete(request, pk):
    invoice = get_object_or_404(CompanyReceivedInvoice, pk=pk)
    if request.method == 'POST':
        invoice.delete()
        messages.success(request, 'Invoice deleted successfully!')
        return redirect('product:company_received_invoice_list_func')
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

@login_required
def product_received_list(request):
    """
    Function-based list view with pagination
    """
    receipts = ProductReceived.objects.all().select_related(
        'invoice', 'product', 'com_id', 'invoice__product_company'
    ).order_by('-receive_date', '-id')
    
    # Search
    search_query = request.GET.get('search', '')
    if search_query:
        receipts = receipts.filter(
            Q(invoice__invoice_no__icontains=search_query) |
            Q(product__product_name__icontains=search_query) |
            Q(note__icontains=search_query)
        )
    
    # Date filter
    date_from = request.GET.get('date_from')
    date_to = request.GET.get('date_to')
    if date_from:
        receipts = receipts.filter(receive_date__gte=date_from)
    if date_to:
        receipts = receipts.filter(receive_date__lte=date_to)
    
    # Company filter
    company_id = request.GET.get('company')
    if company_id:
        receipts = receipts.filter(com_id_id=company_id)
    
    # Product filter
    product_id = request.GET.get('product')
    if product_id:
        receipts = receipts.filter(product_id=product_id)
    
    # Invoice filter
    invoice_id = request.GET.get('invoice')
    if invoice_id:
        receipts = receipts.filter(invoice_id=invoice_id)
    
    # Pagination
    paginator = Paginator(receipts, 20)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    # Summary
    total_quantity = receipts.aggregate(Sum('product_quantity'))['product_quantity__sum'] or 0
    total_count = receipts.count()
    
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
        'total_count': total_count,
    }
    
    return render(request, 'product/product/product_received/list.html', context)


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


from django.db import transaction
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from .models import ProductReceived, ProductStock
from .forms import ProductReceivedForm
from .utils import update_stock_on_receipt, adjust_stock_on_update, adjust_stock_on_delete

# -------------------------
# Create Product Receipt
# -------------------------
@login_required
@transaction.atomic
def product_received_create(request):
    user_profile = get_object_or_404(UserProfile, user=request.user)
    user_com = user_profile.com_id
    user_emp = user_profile.login_emp

    if request.method == 'POST':
        form = ProductReceivedForm(
            request.POST,
            user_com=user_com,
            user_emp=user_emp
        )

        # 🔑 VERY IMPORTANT
        # validation এর আগেই com_id সেট করা
        form.instance.com_id = user_com
        form.instance.created_by = user_emp

        if form.is_valid():
            receipt = form.save()

            # 🔥 STOCK INCREASE
            update_stock_on_receipt(receipt)

            messages.success(
                request,
                f'Product receipt for "{receipt.product.product_name}" created successfully!'
            )

            if 'save_and_add' in request.POST:
                return redirect('product:product_received_create')

            return redirect('product:product_received_list')

        else:
            for field, errors in form.errors.items():
                label = form.fields[field].label if field in form.fields else field
                for error in errors:
                    messages.error(request, f"{label}: {error}")

    else:
        form = ProductReceivedForm(
            user_com=user_com,
            user_emp=user_emp
        )

    return render(
        request,
        'product/product/product_received/form.html',
        {
            'form': form,
            'title': 'Create New Product Receipt',
            'submit_text': 'Create Receipt',
            'show_save_and_add': True,
        }
    )



# -------------------------
# Update Product Receipt
# -------------------------
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.shortcuts import render, get_object_or_404, redirect
from django.contrib import messages

@login_required
@transaction.atomic
def product_received_update(request, pk):
    user_profile = get_object_or_404(UserProfile, user=request.user)
    user_com = user_profile.com_id
    user_emp = user_profile.login_emp

    receipt = get_object_or_404(
        ProductReceived,
        pk=pk,
        com_id=user_com
    )

    # 🔒 old quantity (stock diff calculation)
    old_qty = receipt.product_quantity
    old_product = receipt.product

    if request.method == 'POST':
        form = ProductReceivedForm(
            request.POST,
            instance=receipt,
            user_com=user_com,
            user_emp=user_emp
        )

        # 🔑 must set before validation
        form.instance.com_id = user_com
        form.instance.created_by = user_emp

        if form.is_valid():
            updated_receipt = form.save(commit=False)

            new_qty = updated_receipt.product_quantity
            new_product = updated_receipt.product

            # 🔁 CASE 1: Product changed
            if old_product != new_product:
                # rollback old product stock
                rollback_received_stock(
                    product=old_product,
                    company=user_com,
                    quantity=old_qty
                )
                # add new product stock
                increase_received_stock(
                    product=new_product,
                    company=user_com,
                    quantity=new_qty
                )

            # 🔁 CASE 2: Same product → quantity diff
            else:
                diff = new_qty - old_qty
                if diff > 0:
                    increase_received_stock(
                        product=new_product,
                        company=user_com,
                        quantity=diff
                    )
                elif diff < 0:
                    rollback_received_stock(
                        product=new_product,
                        company=user_com,
                        quantity=abs(diff)
                    )

            updated_receipt.save()

            messages.success(
                request,
                f'Receipt for "{updated_receipt.product.product_name}" updated successfully!'
            )
            return redirect('product:product_received_list')

        else:
            for field, errors in form.errors.items():
                label = form.fields[field].label if field in form.fields else field
                for error in errors:
                    messages.error(request, f"{label}: {error}")

    else:
        form = ProductReceivedForm(
            instance=receipt,
            user_com=user_com,
            user_emp=user_emp
        )

    return render(
        request,
        'product/product/product_received/form.html',
        {
            'form': form,
            'title': 'Update Product Receipt',
            'submit_text': 'Update Receipt',
            'show_save_and_add': False,
        }
    )



# -------------------------
# Delete Product Receipt
# -------------------------
@login_required
def product_received_delete(request, pk):
    """
    Delete a receipt only if it belongs to the logged-in user's company
    """
    user_profile = get_object_or_404(UserProfile, user=request.user)
    user_com = user_profile.com_id

    receipt = get_object_or_404(ProductReceived, pk=pk, com_id=user_com)

    if request.method == 'POST':
        adjust_stock_on_delete(receipt)
        receipt.delete()
        messages.success(request, 'Product receipt deleted successfully!')
        return redirect('product:product_received_list_func')

    return render(request, 'product/product/product_received/confirm_delete.html', {
        'receipt': receipt,
        'title': 'Delete Product Receipt',
    })


@login_required
def product_received_detail(request, pk):
    """
    Function-based detail view
    """
    receipt = get_object_or_404(ProductReceived, pk=pk)
    
    # Get stock information
    try:
        stock = ProductStock.objects.get(
            product=receipt.product,
            company=receipt.com_id
        )
    except ProductStock.DoesNotExist:
        stock = None
    
    context = {
        'receipt': receipt,
        'stock': stock,
    }
    
    return render(request, 'product_received/detail.html', context)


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

from django.db.models import Sum, Count
from datetime import timedelta
from django.utils import timezone

@login_required
def receipts_dashboard(request):
    today = timezone.now().date()
    start_of_month = today.replace(day=1)
    
    total_receipts = ProductReceived.objects.count()
    total_quantity = ProductReceived.objects.aggregate(total=Sum('product_quantity'))['total'] or 0
    monthly_receipts = ProductReceived.objects.filter(receive_date__gte=start_of_month).count()
    monthly_quantity = ProductReceived.objects.filter(receive_date__gte=start_of_month).aggregate(total=Sum('product_quantity'))['total'] or 0
    
    recent_receipts = ProductReceived.objects.all().select_related('product', 'invoice').order_by('-receive_date')[:10]
    
    top_products = ProductReceived.objects.values('product__product_name').annotate(
        total_quantity=Sum('product_quantity'),
        count=Count('id')
    ).order_by('-total_quantity')[:10]
    
    # Monthly chart data
    monthly_data = []
    for i in range(6):
        month_start = start_of_month - timedelta(days=i*30)
        month_end = month_start + timedelta(days=30)
        month_quantity = ProductReceived.objects.filter(
            receive_date__gte=month_start,
            receive_date__lt=month_end
        ).aggregate(total=Sum('product_quantity'))['total'] or 0
        monthly_data.append({
            'month': month_start.strftime('%b %Y'),
            'quantity': float(month_quantity),
        })
    monthly_data.reverse()
    
    context = {
        'total_receipts': total_receipts,
        'total_quantity': float(total_quantity),
        'monthly_receipts': monthly_receipts,
        'monthly_quantity': float(monthly_quantity),
        'recent_receipts': recent_receipts,
        'top_products': top_products,
        'monthly_data': monthly_data,
    }
    
    return render(request, 'product/product/product_received/dashboard.html', context)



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
    """Update stock when product is received"""
    try:
        stock, created = ProductStock.objects.get_or_create(
            product=receipt.product,
            company=receipt.com_id,
            defaults={
                'opening_stock': 0,
                'received_stock': receipt.product_quantity,
                'deliver_stock': 0,
                'closing_stock': receipt.product_quantity,
            }
        )
        
        if not created:
            stock.received_stock += receipt.product_quantity
            stock.closing_stock = stock.opening_stock + stock.received_stock - stock.deliver_stock
            stock.save()
            
    except Exception as e:
        print(f"Error updating stock: {e}")


def adjust_stock_on_update(receipt, quantity_diff):
    """Adjust stock when receipt quantity changes"""
    try:
        stock = ProductStock.objects.get(
            product=receipt.product,
            company=receipt.com_id
        )
        stock.received_stock += quantity_diff
        stock.closing_stock = stock.opening_stock + stock.received_stock - stock.deliver_stock
        stock.save()
    except ProductStock.DoesNotExist:
        # Create new if doesn't exist
        ProductStock.objects.create(
            product=receipt.product,
            company=receipt.com_id,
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
def company_received_invoice_list(request):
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
 
@login_required
def company_received_invoice_create(request):
    if request.method == 'POST':
        form = CompanyReceivedInvoiceForm(request.POST)

        if form.is_valid():
            invoice = form.save(commit=False)

            # Get logged-in user's profile
            try:
                user_profile = UserProfile.objects.get(user=request.user)
                invoice.received_by = user_profile.login_emp
            except UserProfile.DoesNotExist:
                invoice.received_by = request.user.username  # fallback

            invoice.save()
            messages.success(request, "Invoice received successfully!")
            return redirect('product:company_received_invoice_list')

    else:
        form = CompanyReceivedInvoiceForm()

    return render(
        request,
        'product/product/company_received_invoice/company_received_invoice_form.html',
        {'form': form}
    )

@login_required
def company_received_invoice_list(request):
    invoices = CompanyReceivedInvoice.objects.select_related(
        'product_company'
    )

    return render(
        request,
        'product/product/company_received_invoice/company_received_invoice_list.html',
        {'invoices': invoices}
    )

@login_required
def company_received_invoice_update(request, pk):
    invoice = CompanyReceivedInvoice.objects.get(pk=pk)

    if request.method == 'POST':
        form = CompanyReceivedInvoiceForm(request.POST, instance=invoice)

        if form.is_valid():
            updated_invoice = form.save(commit=False)

            try:
                user_profile = UserProfile.objects.get(user=request.user)
                updated_invoice.received_by = user_profile.login_emp
            except UserProfile.DoesNotExist:
                pass

            updated_invoice.save()
            messages.success(request, "Invoice updated successfully!")
            return redirect('product:company_received_invoice_list')

    else:
        form = CompanyReceivedInvoiceForm(instance=invoice)

    return render(
        request,
        'product/product/company_received_invoice/company_received_invoice_form.html',
        {'form': form}
    )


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

@login_required
def product_received_list(request):
    userprofile = get_object_or_404(UserProfile, user=request.user)
    user_com = userprofile.com_id

    receives = ProductReceived.objects.filter(
        com_id=user_com
    ).select_related('product', 'invoice')

    return render(
        request,
        'product/product/product_received/received_list.html',
        {'receives': receives}
    )
  
  
  
