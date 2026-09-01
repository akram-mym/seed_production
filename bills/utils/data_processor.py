# bills/utils/data_processor.py
from django.db.models import Sum, Count, Avg, Max, Min
from django.utils import timezone
from datetime import datetime, timedelta
from collections import defaultdict
from seedbuyer.models import SBCBill

class BillDataProcessor:
    """SBCBill ডেটা প্রসেসিং ও অ্যানালাইসিস ক্লাস"""
    
    def __init__(self, queryset=None):
        self.queryset = queryset or SBCBill.objects.all()
    
    def get_summary(self):
        """মোট সারাংশ ডেটা"""
        return {
            'total_debt': self.queryset.aggregate(Sum('debt_bill'))['debt_bill__sum'] or 0,
            'total_credit': self.queryset.aggregate(Sum('credit_bill'))['credit_bill__sum'] or 0,
            'total_bills': self.queryset.count(),
            'avg_debt': self.queryset.aggregate(Avg('debt_bill'))['debt_bill__avg'] or 0,
            'avg_credit': self.queryset.aggregate(Avg('credit_bill'))['credit_bill__avg'] or 0,
            'max_debt': self.queryset.aggregate(Max('debt_bill'))['debt_bill__max'] or 0,
            'max_credit': self.queryset.aggregate(Max('credit_bill'))['credit_bill__max'] or 0,
        }
    
    def get_monthly_data(self, year=None):
        """মাসভিত্তিক ডেটা"""
        year = year or timezone.now().year
        monthly_data = []
        
        for month in range(1, 13):
            month_start = datetime(year, month, 1)
            if month == 12:
                month_end = datetime(year, 12, 31, 23, 59, 59)
            else:
                month_end = datetime(year, month + 1, 1) - timedelta(days=1)
            
            month_bills = self.queryset.filter(
                bill_date__gte=month_start,
                bill_date__lte=month_end
            ).aggregate(
                total_debt=Sum('debt_bill'),
                total_credit=Sum('credit_bill'),
                count=Count('bill_no')
            )
            
            monthly_data.append({
                'month': month_start.strftime('%B'),
                'month_num': month,
                'debt': float(month_bills['total_debt'] or 0),
                'credit': float(month_bills['total_credit'] or 0),
                'count': month_bills['count'] or 0,
                'net': float(month_bills['total_debt'] or 0) - float(month_bills['total_credit'] or 0)
            })
        
        return monthly_data
    
    def get_landlord_analysis(self):
        """ল্যান্ডলর্ড ভিত্তিক বিশ্লেষণ"""
        return self.queryset.values(
            'cc_ID__LLordID',      # ✅ id → LLordID
            'cc_ID__FName',
            'cc_ID__LName',
            'cc_ID__LMobile',
        ).annotate(
            total_debt=Sum('debt_bill'),
            total_credit=Sum('credit_bill'),
            bill_count=Count('bill_no'),
            avg_debt=Avg('debt_bill'),
            avg_credit=Avg('credit_bill')
        ).order_by('-total_debt')
    
    def get_daily_trend(self, days=30):
        """দৈনিক ট্রেন্ড (গত ৩০ দিন)"""
        end_date = timezone.now().date()
        start_date = end_date - timedelta(days=days)
        
        daily_data = []
        current_date = start_date
        
        while current_date <= end_date:
            day_bills = self.queryset.filter(bill_date=current_date).aggregate(
                total_debt=Sum('debt_bill'),
                total_credit=Sum('credit_bill')
            )
            
            daily_data.append({
                'date': current_date.strftime('%Y-%m-%d'),
                'debt': float(day_bills['total_debt'] or 0),
                'credit': float(day_bills['total_credit'] or 0)
            })
            current_date += timedelta(days=1)
        
        return daily_data
    
    def get_year_over_year(self):
        """বছরভিত্তিক তুলনা"""
        years = self.queryset.dates('bill_date', 'year')
        yearly_data = []
        
        for year in years:
            year_bills = self.queryset.filter(bill_date__year=year.year).aggregate(
                total_debt=Sum('debt_bill'),
                total_credit=Sum('credit_bill'),
                count=Count('bill_no')
            )
            
            yearly_data.append({
                'year': year.year,
                'debt': float(year_bills['total_debt'] or 0),
                'credit': float(year_bills['total_credit'] or 0),
                'count': year_bills['count'] or 0,
                'growth': None
            })
        
        # গ্রোথ রেট ক্যালকুলেট
        for i in range(1, len(yearly_data)):
            prev_total = yearly_data[i-1]['debt'] + yearly_data[i-1]['credit']
            curr_total = yearly_data[i]['debt'] + yearly_data[i]['credit']
            if prev_total > 0:
                yearly_data[i]['growth'] = ((curr_total - prev_total) / prev_total) * 100
            else:
                yearly_data[i]['growth'] = 0
        
        return yearly_data