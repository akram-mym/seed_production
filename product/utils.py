from .models import ProductStock

def update_stock_on_receipt(receipt):
    """
    Add received quantity to product stock.
    """
    try:
        stock, created = ProductStock.objects.get_or_create(
            product=receipt.product,
            com_id=receipt.com_id,
            defaults={
                'opening_stock': 0,
                'received_stock': receipt.product_quantity,
                'deliver_stock': 0,
            }
        )
        if not created:
            stock.received_stock += receipt.product_quantity
            stock.save()
    except Exception as e:
        print(f"Error updating stock on receipt: {e}")


def adjust_stock_on_update(receipt, quantity_diff):
    """
    Adjust stock when a receipt is updated.
    quantity_diff = new_quantity - old_quantity
    """
    try:
        stock = ProductStock.objects.get(product=receipt.product, com_id=receipt.com_id)
        stock.received_stock += quantity_diff
        if stock.received_stock < 0:
            stock.received_stock = 0
        stock.save()
    except ProductStock.DoesNotExist:
        # If stock does not exist, create it
        ProductStock.objects.create(
            product=receipt.product,
            com_id=receipt.com_id,
            opening_stock=0,
            received_stock=max(quantity_diff, 0),
            deliver_stock=0
        )
    except Exception as e:
        print(f"Error adjusting stock: {e}")


def adjust_stock_on_delete(receipt):
    """
    Adjust stock when a product receipt is deleted.
    """
    try:
        stock = ProductStock.objects.get(product=receipt.product, com_id=receipt.com_id)
        stock.received_stock -= receipt.product_quantity
        if stock.received_stock < 0:
            stock.received_stock = 0
        stock.save()
    except ProductStock.DoesNotExist:
        # Nothing to adjust
        pass
    except Exception as e:
        print(f"Error adjusting stock on delete: {e}")
