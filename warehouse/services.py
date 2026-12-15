from django.db import transaction
from rest_framework import serializers

from .models import Stock, Batch, StockMovement


def _take(product, warehouse, qty):
    """Ombordan qoldiq ayiradi. Muddatli bo'lsa eng erta partiyadan (FEFO).
    Olingan partiyalar ro'yxatini qaytaradi: [(expiry_date, miqdor), ...]"""
    stock = Stock.objects.select_for_update().filter(product=product, warehouse=warehouse).first()
    if not stock or stock.quantity < qty:
        raise serializers.ValidationError("Omborda qoldiq yetarli emas.")
    stock.quantity -= qty
    stock.save()

    taken = []
    if product.has_expiry:
        need = qty
        batches = (Batch.objects.select_for_update()
                   .filter(product=product, warehouse=warehouse, quantity__gt=0)
                   .order_by("expiry_date"))
        for b in batches:
            part = min(b.quantity, need)
            b.quantity -= part
            b.save()
            taken.append((b.expiry_date, part))
            need -= part
            if need == 0:
                break
    return taken


def _add(product, warehouse, qty, expiry_date=None, batches=None):
    stock, _ = Stock.objects.get_or_create(product=product, warehouse=warehouse)
    stock = Stock.objects.select_for_update().get(pk=stock.pk)
    stock.quantity += qty
    stock.save()

    if product.has_expiry:
        for exp, part in (batches or [(expiry_date, qty)]):
            Batch.objects.create(product=product, warehouse=warehouse,
                                 quantity=part, expiry_date=exp)


@transaction.atomic
def apply_movement(*, user, product, movement_type, quantity,
                   from_warehouse=None, to_warehouse=None,
                   expiry_date=None, note=""):
    T = StockMovement.Type
    taken = []

    if from_warehouse:
        taken = _take(product, from_warehouse, quantity)
    if to_warehouse:
        _add(product, to_warehouse, quantity, expiry_date,
             batches=taken if movement_type == T.TRANSFER else None)

    return StockMovement.objects.create(
        product=product, movement_type=movement_type, quantity=quantity,
        from_warehouse=from_warehouse, to_warehouse=to_warehouse,
        created_by=user, note=note,
    )