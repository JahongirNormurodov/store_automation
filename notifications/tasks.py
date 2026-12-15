from celery import shared_task
from django.utils import timezone
from datetime import timedelta
from django.db.models import Sum, F
from django.db.models.functions import Coalesce
from decimal import Decimal

from warehouse.models import Product, Batch
from debtors.models import Debt
from .models import NotificationLog


@shared_task
def check_warehouse_and_debts_task():
    """
    Fon rejimida ishlaydigan vazifa:
    1. Kritik qoldiqdagi mahsulotlarni tekshiradi va log yozadi.
    2. Muddati o'tayotgan partiyalarni tekshiradi.
    3. Qarzini to'lash muddati o'tib ketgan yoki limitidan oshgan mijozlarni tekshiradi.
    """
    today = timezone.localdate()
    notifications_created = 0

    # 1. Kritik qoldiq tekshiruvi
    low_stock_products = (
        Product.objects.filter(is_active=True)
        .annotate(total=Coalesce(Sum("stocks__quantity"), Decimal("0")))
        .filter(total__lte=F("min_quantity"))
    )
    
    for product in low_stock_products:
        # Agar bu mahsulot bo'yicha oxirgi 24 soat ichida shunday xabar yozilmagan bo'lsa, yaratamiz
        title = f"Kam qoldiq: {product.name}"
        message = f"'{product.name}' mahsulotining umumiy qoldig'i {product.total} dona/kg qoldi. (Minimal limit: {product.min_quantity})"
        
        # Takroriy loglar to'lib ketmasligi uchun tekshiruv qo'shish mumkin
        if not NotificationLog.objects.filter(title=title, is_read=False).exists():
            NotificationLog.objects.create(
                title=title,
                message=message,
                notification_type='LOW_STOCK',
                level='CRITICAL' if product.total == 0 else 'INFO'
            )
            notifications_created += 1

    # 2. Muddati o'tayotgan partiyalar tekshiruvi (masalan, 3 kun ichida)
    expiring_batches = Batch.objects.filter(
        quantity__gt=0,
        expiry_date__isnull=False,
        expiry_date__lte=today + timedelta(days=3)
    ).select_related('product', 'warehouse')

    for batch in expiring_batches:
        days_left = (batch.expiry_date - today).days
        if days_left < 0:
            title = f"Muddati o'tgan tovar: {batch.product.name}"
            level = 'CRITICAL'
            message = f"'{batch.product.name}' mahsulotining yaroqlilik muddati o'tib ketgan! (Ombor: {batch.warehouse.name}, Partiya miqdori: {batch.quantity})"
        else:
            title = f"Muddati yaqinlashmoqda: {batch.product.name}"
            level = 'INFO'
            message = f"'{batch.product.name}' mahsulotining muddati {days_left} kundan keyin tugaydi. (Ombor: {batch.warehouse.name})"

        if not NotificationLog.objects.filter(title=title, is_read=False).exists():
            NotificationLog.objects.create(
                title=title,
                message=message,
                notification_type='EXPIRED',
                level=level
            )
            notifications_created += 1

    # 3. Qarz limitidan oshgan yoki ko'p qarzi bor mijozlar tekshiruvi
    overdue_debts = Debt.objects.filter(total_debt__gt=0, is_blocked=False)
    for debt in overdue_debts:
        if debt.total_debt >= debt.max_limit:
            # Avtomatik bloklash mantiqi
            debt.is_blocked = True
            debt.save()

            title = f"Mijoz bloklandi: {debt.user.phone_number}"
            message = f"Mijozning qarzi ({debt.total_debt} so'm) belgilangan limitdan ({debt.max_limit} so'm) oshib ketgani uchun tizim tomonidan avtomatik bloklandi."
            
            if not NotificationLog.objects.filter(title=title, is_read=False).exists():
                NotificationLog.objects.create(
                    title=title,
                    message=message,
                    notification_type='DEBT_OVERDUE',
                    level='CRITICAL'
                )
                notifications_created += 1