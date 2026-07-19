from django.db.models import Sum

from .models import ProductStock, ProductReceived


def update_product_stock(product, com_id, byear=None):
    """
    Recalculate stock from ProductReceived and update closing values safely.
    """

    stock, created = ProductStock.objects.get_or_create(
        product=product,
        com_id=com_id,
        defaults={
            "opening_stock": 0,
            "received_stock": 0,
            "deliver_stock": 0,
            "byear": byear
        }
    )

    # ---------------------------
    # TOTAL RECEIVED STOCK
    # ---------------------------
    total_received = (
        ProductReceived.objects.filter(
            product=product,
            com_id=com_id
        ).aggregate(
            total=Sum("product_quantity")
        )["total"] or 0
    )

    stock.received_stock = total_received

    # ---------------------------
    # BYEAR HANDLING
    # ---------------------------
    if byear:
        stock.byear = byear
    else:
        latest = ProductReceived.objects.filter(
            product=product,
            com_id=com_id
        ).order_by("-receive_date").first()

        if latest and latest.byear:
            stock.byear = latest.byear

    stock.save()