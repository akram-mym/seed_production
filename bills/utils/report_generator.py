# bills/utils/report_generator.py
"""
Report Generator Module for SBC Bill Analysis
Generates Excel, PDF, CSV, and HTML reports with consistent formatting
"""

import datetime
import logging
from io import BytesIO
from typing import Dict, List, Any, Optional, Union
from functools import lru_cache

from django.template.loader import render_to_string
from django.http import HttpResponse
from django.utils import timezone

import pandas as pd
import xlsxwriter
from reportlab.lib import colors
from reportlab.lib.pagesizes import letter, landscape, A4
from reportlab.platypus import (
    SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer,
    PageBreak, Image, KeepTogether
)
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch, cm
from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_RIGHT
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont

logger = logging.getLogger(__name__)

# =============================================
# CONSTANTS
# =============================================

COLORS = {
    'primary': '#2c3e50',
    'secondary': '#34495e',
    'success': '#27ae60',
    'danger': '#e74c3c',
    'warning': '#f39c12',
    'info': '#3498db',
    'light': '#ecf0f1',
    'dark': '#1a1a2e',
    'white': '#ffffff',
    'gray': '#7f8c8d',
    'border': '#bdc3c7',
}

FONT_SIZES = {
    'title': 24,
    'heading': 16,
    'subheading': 14,
    'body': 10,
    'small': 8,
    'footer': 9,
}

# =============================================
# PDF STYLE CACHE
# =============================================

class PDFStyleCache:
    """Cache for PDF styles to avoid recreation"""
    _instance = None
    _styles = None
    
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance
    
    def get_styles(self):
        """Get or create PDF styles"""
        if self._styles is None:
            self._styles = self._create_styles()
        return self._styles
    
    def _create_styles(self):
        """Create PDF styles"""
        styles = getSampleStyleSheet()
        
        style_definitions = [
            ('CustomTitle', 'Heading1', FONT_SIZES['title'], COLORS['primary'], TA_CENTER, 'Helvetica-Bold', 10),
            ('CustomSubtitle', 'Normal', FONT_SIZES['subheading'], COLORS['gray'], TA_CENTER, 'Helvetica', 20),
            ('CustomHeading', 'Heading2', FONT_SIZES['heading'], COLORS['primary'], TA_LEFT, 'Helvetica-Bold', 12),
            ('CustomSubheading', 'Heading3', FONT_SIZES['subheading'], COLORS['info'], TA_LEFT, 'Helvetica', 10),
            ('FooterStyle', 'Normal', FONT_SIZES['footer'], COLORS['gray'], TA_CENTER, 'Helvetica', 20),
            ('SummaryValue', 'Normal', 16, COLORS['primary'], TA_CENTER, 'Helvetica-Bold', 0),
            ('SummaryLabel', 'Normal', 10, COLORS['gray'], TA_CENTER, 'Helvetica', 0),
            ('NoData', 'Normal', 14, COLORS['gray'], TA_CENTER, 'Helvetica', 20),
        ]
        
        for name, parent, size, color, align, font, space_after in style_definitions:
            styles.add(ParagraphStyle(
                name,
                parent=styles[parent],
                fontSize=size,
                textColor=colors.HexColor(color),
                alignment=align,
                fontName=font,
                spaceAfter=space_after
            ))
        
        return styles


class ReportGenerator:
    """
    Generate PDF, Excel, CSV, and HTML reports for bill analysis
    with consistent styling and formatting
    """
    
    def __init__(self):
        """Initialize report generator with default settings"""
        self.timestamp = timezone.now()
        self.company_name = "SBC Seed Production"
        self.report_title = "Bill Analysis Report"
        self.style_cache = PDFStyleCache()
        
        # Common table styles
        self.table_styles = {
            'header': [
                ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor(COLORS['primary'])),
                ('TEXTCOLOR', (0, 0), (-1, 0), colors.HexColor(COLORS['white'])),
                ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                ('FONTSIZE', (0, 0), (-1, 0), 10),
                ('ALIGN', (0, 0), (-1, 0), 'CENTER'),
                ('BOTTOMPADDING', (0, 0), (-1, 0), 8),
                ('TOPPADDING', (0, 0), (-1, 0), 8),
            ],
            'body': [
                ('FONTNAME', (0, 1), (-1, -1), 'Helvetica'),
                ('FONTSIZE', (0, 1), (-1, -1), 9),
                ('BOTTOMPADDING', (0, 1), (-1, -1), 6),
                ('TOPPADDING', (0, 1), (-1, -1), 6),
                ('ALIGN', (0, 1), (-1, -1), 'CENTER'),
            ],
            'grid': [
                ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor(COLORS['border'])),
            ],
            'zebra': [
                ('ROWBACKGROUNDS', (0, 1), (-1, -1), 
                 [colors.HexColor(COLORS['white']), colors.HexColor(COLORS['light'])]),
            ],
        }
    
    # =============================================
    # PDF REPORT
    # =============================================
    
    def generate_pdf_report(self, data: Dict[str, Any], 
                           filename: str = 'bill_report.pdf') -> HttpResponse:
        """
        Generate PDF report with professional formatting
        """
        try:
            response = HttpResponse(content_type='application/pdf')
            response['Content-Disposition'] = f'attachment; filename="{filename}"'
            
            doc = SimpleDocTemplate(
                response,
                pagesize=landscape(letter),
                rightMargin=40,
                leftMargin=40,
                topMargin=40,
                bottomMargin=40,
                title=self.report_title,
                author=self.company_name,
                subject='Bill Analysis Report'
            )
            
            elements = []
            styles = self.style_cache.get_styles()
            
            # Build report sections
            elements.extend(self._create_header(data, styles))
            elements.append(Spacer(1, 0.2*inch))
            
            if data.get('summary'):
                elements.append(self._create_summary_table(data['summary'], styles))
                elements.append(Spacer(1, 0.3*inch))
            
            if data.get('bills'):
                elements.append(self._create_bills_table(data, styles))
                elements.append(Spacer(1, 0.3*inch))
            
            # Optional sections on new page
            if data.get('monthly'):
                elements.append(PageBreak())
                elements.append(self._create_monthly_table(data['monthly'], styles))
                elements.append(Spacer(1, 0.3*inch))
            
            if data.get('landlords'):
                elements.append(self._create_landlord_table(data['landlords'], styles))
            
            elements.append(self._create_footer(styles))
            
            doc.build(elements)
            return response
            
        except Exception as e:
            logger.error(f"PDF report generation error: {e}", exc_info=True)
            return HttpResponse(f"Error generating PDF report: {str(e)}", status=500)
    
    def _create_header(self, data: Dict[str, Any], styles):
        """Create report header"""
        elements = []
        elements.append(Paragraph(self.company_name, styles['CustomTitle']))
        elements.append(Paragraph("Monthly Detailed Statement", styles['CustomSubtitle']))
        
        subtitle = f"{data.get('month_name', '')} {data.get('year', '')}"
        if data.get('selected_landlord'):
            subtitle += f" - {data['selected_landlord']}"
        elements.append(Paragraph(subtitle, styles['CustomSubtitle']))
        
        return elements
    
    def _create_summary_table(self, summary: Dict, styles):
        """Create summary table with cards style"""
        elements = []
        elements.append(Paragraph('Summary', styles['CustomHeading']))
        
        total_credit = float(summary.get('total_credit', 0))
        total_debt = float(summary.get('total_debt', 0))
        net_balance = total_credit - total_debt
        
        table_data = [
            ['Total Bills', 'Total Credit', 'Total Debit', 'Net Balance'],
            [
                str(summary.get('total_count', 0)),
                f"৳ {total_credit:,.2f}",
                f"৳ {total_debt:,.2f}",
                f"৳ {net_balance:,.2f}"
            ]
        ]
        
        table = Table(table_data, colWidths=[1.8*inch] * 4)
        table.setStyle(TableStyle([
            *self.table_styles['header'],
            *self.table_styles['grid'],
            ('BACKGROUND', (0, 1), (-1, 1), colors.HexColor(COLORS['light'])),
            ('FONTNAME', (0, 1), (-1, 1), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 1), (-1, 1), 14),
            ('BOX', (0, 0), (-1, -1), 2, colors.HexColor(COLORS['primary'])),
            ('TEXTCOLOR', (3, 1), (3, 1), 
             colors.HexColor(COLORS['success']) if net_balance >= 0 else colors.HexColor(COLORS['danger'])),
        ]))
        elements.append(table)
        return KeepTogether(elements)
    
    def _create_bills_table(self, data: Dict[str, Any], styles):
        """Create bills list table"""
        elements = []
        elements.append(Paragraph('All Bills List', styles['CustomHeading']))
        
        bills = data.get('bills', [])
        
        if bills and hasattr(bills, 'exists') and bills.exists():
            table_data = [['SL', 'Landlord', 'Bill No', 'Date', 'Credit (৳)', 'Debit (৳)', 'Net (৳)']]
            
            total_credit = total_debt = 0
            
            for idx, bill in enumerate(bills, 1):
                credit = float(bill.credit_bill)
                debt = float(bill.debt_bill)
                total_credit += credit
                total_debt += debt
                
                table_data.append([
                    str(idx),
                    bill.cc_ID.LName if bill.cc_ID else 'N/A',
                    bill.bill_no[-8:],
                    bill.bill_date.strftime('%d/%m/%Y'),
                    f"{credit:,.2f}",
                    f"{debt:,.2f}",
                    f"{credit - debt:,.2f}"
                ])
            
            # Total row
            net_total = total_credit - total_debt
            table_data.append(['', '', '', 'TOTAL:', f"{total_credit:,.2f}", f"{total_debt:,.2f}", f"{net_total:,.2f}"])
            
            col_widths = [0.5*inch, 1.8*inch, 1.2*inch, 1.0*inch, 1.2*inch, 1.2*inch, 1.2*inch]
            table = Table(table_data, colWidths=col_widths, repeatRows=1)
            
            table.setStyle(TableStyle([
                *self.table_styles['header'],
                *self.table_styles['body'],
                *self.table_styles['grid'],
                *self.table_styles['zebra'],
                ('TEXTCOLOR', (4, 1), (4, -2), colors.HexColor(COLORS['success'])),
                ('TEXTCOLOR', (5, 1), (5, -2), colors.HexColor(COLORS['danger'])),
                ('BACKGROUND', (0, -1), (-1, -1), colors.HexColor(COLORS['secondary'])),
                ('TEXTCOLOR', (0, -1), (-1, -1), colors.HexColor(COLORS['white'])),
                ('FONTNAME', (0, -1), (-1, -1), 'Helvetica-Bold'),
                ('FONTSIZE', (0, -1), (-1, -1), 10),
                ('ALIGN', (3, -1), (3, -1), 'RIGHT'),
                ('BOX', (0, 0), (-1, -1), 1, colors.HexColor(COLORS['border'])),
            ]))
            elements.append(table)
        else:
            elements.append(Paragraph("No bills found for this month.", styles['NoData']))
        
        return KeepTogether(elements)
    
    def _create_monthly_table(self, monthly_data: List[Dict], styles):
        """Create monthly data table"""
        elements = []
        elements.append(Paragraph('Monthly Analysis', styles['CustomHeading']))
        
        table_data = [['Month', 'Debit (৳)', 'Credit (৳)', 'Net (৳)', 'Bill Count']]
        
        for item in monthly_data:
            month = item.get('month', '')
            if hasattr(month, 'strftime'):
                month = month.strftime('%B')
            elif not isinstance(month, str):
                month = str(month)
                
            table_data.append([
                month,
                f"{item.get('debt', 0):,.2f}",
                f"{item.get('credit', 0):,.2f}",
                f"{item.get('net', 0):,.2f}",
                str(item.get('count', 0))
            ])
        
        table = Table(table_data, colWidths=[1.5*inch, 1.5*inch, 1.5*inch, 1.5*inch, 1.0*inch])
        table.setStyle(TableStyle([
            *self.table_styles['header'],
            *self.table_styles['grid'],
            *self.table_styles['zebra'],
        ]))
        elements.append(table)
        return KeepTogether(elements)
    
    def _create_landlord_table(self, landlord_data: List[Dict], styles):
        """Create landlord data table"""
        elements = []
        elements.append(Paragraph('Top Landlords', styles['CustomHeading']))
        
        table_data = [['#', 'Landlord Name', 'Total Credit', 'Total Debit', 'Net', 'Bills']]
        
        for idx, item in enumerate(landlord_data[:20], 1):
            name = f"{item.get('cc_ID__FName', '')} {item.get('cc_ID__LName', '')}".strip() or 'Unknown'
            total_credit = item.get('total_credit', 0)
            total_debt = item.get('total_debt', 0)
            
            table_data.append([
                str(idx),
                name[:25],
                f"{total_credit:,.2f}",
                f"{total_debt:,.2f}",
                f"{total_credit - total_debt:,.2f}",
                str(item.get('bill_count', 0))
            ])
        
        table = Table(table_data, colWidths=[0.5*inch, 2.0*inch, 1.2*inch, 1.2*inch, 1.2*inch, 0.8*inch], repeatRows=1)
        table.setStyle(TableStyle([
            *self.table_styles['header'],
            *self.table_styles['grid'],
            *self.table_styles['zebra'],
        ]))
        elements.append(table)
        return KeepTogether(elements)
    
    def _create_footer(self, styles):
        """Create footer with timestamp"""
        return Paragraph(
            f'Generated on: {self.timestamp.strftime("%B %d, %Y at %I:%M %p")} | {self.company_name}',
            styles['FooterStyle']
        )
    
    # =============================================
    # EXCEL REPORT
    # =============================================
    
    def generate_excel_report(self, data: Dict[str, Any], 
                             filename: str = 'bill_report.xlsx') -> HttpResponse:
        """
        Generate Excel report with multiple sheets and formatting
        """
        try:
            output = BytesIO()
            
            with pd.ExcelWriter(output, engine='xlsxwriter') as writer:
                workbook = writer.book
                
                # Define formats
                formats = {
                    'header': workbook.add_format({
                        'bold': True, 'bg_color': '#2c3e50', 'font_color': '#ffffff',
                        'border': 1, 'align': 'center', 'valign': 'vcenter', 'text_wrap': True,
                    }),
                    'currency': workbook.add_format({'num_format': '#,##0.00', 'align': 'right'}),
                    'percentage': workbook.add_format({'num_format': '0.00%', 'align': 'right'}),
                }
                
                # Write sheets
                sheet_configs = [
                    ('summary', 'Summary', self._write_summary_sheet),
                    ('monthly', 'Monthly', self._write_monthly_sheet),
                    ('landlords', 'Landlords', self._write_landlord_sheet),
                    ('daily', 'Daily', self._write_daily_sheet),
                    ('yearly', 'Yearly', self._write_yearly_sheet),
                ]
                
                for key, name, writer_func in sheet_configs:
                    if data.get(key):
                        writer_func(writer, data[key], formats)
            
            output.seek(0)
            response = HttpResponse(output.read(), content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
            response['Content-Disposition'] = f'attachment; filename={filename}'
            return response
            
        except Exception as e:
            logger.error(f"Excel report generation error: {e}", exc_info=True)
            return HttpResponse(f"Error generating Excel report: {str(e)}", status=500)
    
    def _write_summary_sheet(self, writer, data, formats):
        """Write summary sheet"""
        df = pd.DataFrame([data])
        df.to_excel(writer, sheet_name='Summary', index=False)
        self._format_excel_sheet(writer, 'Summary', df, formats)
    
    def _write_monthly_sheet(self, writer, data, formats):
        """Write monthly sheet"""
        df = pd.DataFrame(data)
        df.to_excel(writer, sheet_name='Monthly', index=False)
        self._format_excel_sheet(writer, 'Monthly', df, formats, ['debt', 'credit', 'net'])
    
    def _write_landlord_sheet(self, writer, data, formats):
        """Write landlord sheet"""
        df = pd.DataFrame(data)
        df.to_excel(writer, sheet_name='Landlords', index=False)
        self._format_excel_sheet(writer, 'Landlords', df, formats, ['total_debt', 'total_credit'])
    
    def _write_daily_sheet(self, writer, data, formats):
        """Write daily sheet"""
        df = pd.DataFrame(data)
        df.to_excel(writer, sheet_name='Daily', index=False)
        self._format_excel_sheet(writer, 'Daily', df, formats, ['debt', 'credit'])
    
    def _write_yearly_sheet(self, writer, data, formats):
        """Write yearly sheet"""
        df = pd.DataFrame(data)
        df.to_excel(writer, sheet_name='Yearly', index=False)
        self._format_excel_sheet(writer, 'Yearly', df, formats, ['debt', 'credit', 'total'])
    
    def _format_excel_sheet(self, writer, sheet_name, df, formats, currency_cols=None):
        """Format Excel sheet columns"""
        worksheet = writer.sheets[sheet_name]
        currency_cols = currency_cols or []
        
        for i, col in enumerate(df.columns):
            col_width = max(len(str(col)), 15)
            worksheet.set_column(i, i, col_width)
            
            if col in currency_cols:
                worksheet.set_column(i, i, col_width, formats['currency'])
    
    # =============================================
    # CSV REPORT
    # =============================================
    
    def generate_csv_report(self, data: Dict[str, Any], 
                           filename: str = 'bill_report.csv') -> HttpResponse:
        """
        Generate CSV report for easy data import
        """
        try:
            response = HttpResponse(content_type='text/csv')
            response['Content-Disposition'] = f'attachment; filename={filename}'
            
            # Choose data to export
            export_keys = ['monthly', 'summary', 'landlords', 'daily', 'yearly']
            for key in export_keys:
                if data.get(key):
                    df = pd.DataFrame([data[key]]) if key == 'summary' else pd.DataFrame(data[key])
                    df.to_csv(response, index=False)
                    return response
            
            response.write("No data available")
            return response
            
        except Exception as e:
            logger.error(f"CSV report generation error: {e}", exc_info=True)
            return HttpResponse(f"Error generating CSV report: {str(e)}", status=500)
    
    # =============================================
    # HTML REPORT
    # =============================================
    
    def generate_html_report(self, data: Dict[str, Any], 
                            template_name: str = 'bills/report_template.html') -> str:
        """
        Generate HTML report for email or web preview
        """
        try:
            context = {
                'data': data,
                'company_name': self.company_name,
                'report_title': self.report_title,
                'generated_at': self.timestamp.strftime("%B %d, %Y at %I:%M %p"),
            }
            return render_to_string(template_name, context)
        except Exception as e:
            logger.error(f"HTML report generation error: {e}", exc_info=True)
            return self._get_error_html(str(e))
    
    def _get_error_html(self, error: str) -> str:
        """Generate error HTML"""
        return f"""
        <!DOCTYPE html>
        <html>
        <head><title>Report Error</title></head>
        <body style="font-family: Arial, sans-serif; padding: 40px; text-align: center;">
            <h1 style="color: #e74c3c;">⚠️ Error Generating HTML Report</h1>
            <p style="color: #7f8c8d;">{error}</p>
            <p style="color: #95a5a6; font-size: 12px;">Please check the logs for more details.</p>
        </body>
        </html>
        """
    
    # =============================================
    # JSON REPORT
    # =============================================
    
    def generate_json_report(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Generate JSON report for API consumption
        """
        return {
            'meta': {
                'title': self.report_title,
                'company': self.company_name,
                'generated_at': self.timestamp.isoformat(),
            },
            'data': data,
        }
    
    # =============================================
    # MULTI-FORMAT REPORT
    # =============================================
    
    def generate_report(self, data: Dict[str, Any], 
                       formats: List[str] = ['excel', 'pdf']) -> Dict[str, Any]:
        """
        Generate multiple report formats at once
        """
        format_handlers = {
            'excel': self.generate_excel_report,
            'pdf': self.generate_pdf_report,
            'csv': self.generate_csv_report,
            'html': self.generate_html_report,
            'json': self.generate_json_report,
        }
        
        results = {}
        for fmt in formats:
            if fmt in format_handlers:
                results[fmt] = format_handlers[fmt](data)
        
        return results


# =============================================
# HELPER FUNCTIONS
# =============================================

def generate_report_filename(prefix: str = 'report', 
                            extension: str = 'xlsx') -> str:
    """
    Generate timestamped filename for reports
    """
    timestamp = timezone.now().strftime("%Y%m%d_%H%M%S")
    return f"{prefix}_{timestamp}.{extension}"


def create_report_data(processor, include_daily: bool = True,
                      include_yearly: bool = True,
                      landlord_limit: int = None) -> Dict[str, Any]:
    """
    Create report data from processor
    """
    data = {
        'summary': processor.get_summary(),
        'monthly': processor.get_monthly_data(),
        'landlords': list(processor.get_landlord_analysis()),
    }
    
    if include_daily:
        data['daily'] = processor.get_daily_trend(30)
    
    if include_yearly:
        data['yearly'] = processor.get_year_over_year()
    
    if landlord_limit and data['landlords']:
        data['landlords'] = data['landlords'][:landlord_limit]
    
    return data