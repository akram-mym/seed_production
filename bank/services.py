from django.db.models import Sum, Case, When, Value, DecimalField, F
from django.utils import timezone

from .models import Bank


def get_today_bank_summary(company):
    today = timezone.now().date()

    return (
        Bank.objects.filter(com_id=company)
        .annotate(
            total_credit=Sum(
                Case(
                    When(
                        transactions__type='credit',
                        transactions__transaction_date__date=today,
                        then=F('transactions__amount')
                    ),
                    default=Value(0),
                    output_field=DecimalField()
                )
            ),
            total_withdraw=Sum(
                Case(
                    When(
                        transactions__type='withdraw',
                        transactions__transaction_date__date=today,
                        then=F('transactions__amount')
                    ),
                    default=Value(0),
                    output_field=DecimalField()
                )
            ),
        )
        .annotate(balance=F('total_credit') - F('total_withdraw'))
        .values(
            'bank_name',
            'account_no',
            'total_credit',
            'total_withdraw',
            'balance'
        )
    )