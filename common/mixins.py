# mixins.py
from django.views.generic import TemplateView
from django.shortcuts import render

class PrintViewMixin:
    """Mixin to add print functionality to any view"""
    
    print_template = 'print.html'
    
    def get_print_context(self, **kwargs):
        """Override this method to add print-specific context"""
        context = super().get_context_data(**kwargs)
        context.update({
            'print_mode': True,
            'document_title': self.get_document_title(),
            'print_date': self.get_print_date(),
            'logo_url': self.get_logo_url(),
        })
        return context
    
    def get_document_title(self):
        return getattr(self, 'document_title', 'Document')
    
    def get_print_date(self):
        from django.utils import timezone
        return timezone.now().strftime('%d/%m/%Y %H:%M')
    
    def get_logo_url(self):
        return getattr(self, 'logo_url', 'img/logo.png')
    
    def render_to_print(self, context=None, template_name=None, **response_kwargs):
        """Render view specifically for printing"""
        if context is None:
            context = self.get_print_context()
        
        template_name = template_name or self.print_template
        return render(self.request, template_name, context)