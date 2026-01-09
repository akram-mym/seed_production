from django.shortcuts import render

# Create your views here.
# views.py
# from django.views.generic import DetailView
# from django.shortcuts import render
# from .mixins import PrintViewMixin

# class InvoiceDetailView(DetailView, PrintViewMixin):
#     model = Invoice
#     template_name = 'invoices/detail.html'
#     print_template = 'print.html'
    
#     def get_document_title(self):
#         return f"Invoice #{self.object.invoice_number}"
    
#     def get_print_context(self):
#         context = super().get_print_context()
#         context.update({
#             'invoice': self.object,
#             'items': self.object.items.all(),
#             'total': self.object.get_total(),
#             'watermark': 'PAID' if self.object.is_paid else 'UNPAID',
#             'document_subtitle': f'Issued on {self.object.issue_date.strftime("%B %d, %Y")}',
#         })
#         return context
    
#     def get(self, request, *args, **kwargs):
#         self.object = self.get_object()
        
#         # Check if print mode is requested
#         if request.GET.get('print') == 'true':
#             return self.render_to_print()
        
#         return super().get(request, *args, **kwargs)
    
    
from django.shortcuts import get_object_or_404
from django.views.generic.detail import DetailView
from common.models import Invoice  # ✅ Make sure this is correct app

class InvoiceDetailView(DetailView):
    model = Invoice
    template_name = 'common/invoice_detail.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        # autoprint support
        context['autoprint'] = self.request.GET.get('autoprint', False)
        return context

# Optional: function-based print view
# def invoice_print(request, pk):
#     invoice = get_object_or_404(Invoice, pk=pk)
#     return render(request, 'common/invoice_print.html', {'invoice': invoice})
