# product/utils.py (or wherever you keep these)
from django.db import transaction
from django.core.exceptions import ValidationError
from .models import ProductStock

@transaction.atomic
def deliver_product_stock(*, product, company, quantity):
    stock, _ = ProductStock.objects.select_for_update().get_or_create(
        product=product, com_id=company,
        defaults={'opening_stock': 0, 'received_stock': 0, 'deliver_stock': 0}
    )
    if stock.closing_stock < quantity:
        raise ValidationError(f"Insufficient stock. Available: {stock.closing_stock}")
    stock.deliver_stock += quantity
    stock.save()

@transaction.atomic
def rollback_delivery_stock(*, product, company, quantity):
    stock = ProductStock.objects.select_for_update().get(product=product, com_id=company)
    if stock.deliver_stock < quantity:
        raise ValidationError("Cannot rollback delivered stock")
    stock.deliver_stock -= quantity
    stock.save()
