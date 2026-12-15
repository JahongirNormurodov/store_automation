from decimal import Decimal
from django.db import models
from django.conf import settings


class Order(models.Model):
    """
    Kassa (POS) orqali amalga oshirilgan savdo cheki.
    """
    class PaymentType(models.TextChoices):
        CASH = "cash", "Naqd pul"
        CARD = "card", "Plastik karta"
        DEBT = "debt", "Nasiya (Qarzga)"

    cashier = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="orders",
        limit_choices_to={'role': 'CASHIER'},
        verbose_name="Kassir"
    )
    
    customer = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="purchases",
        limit_choices_to={'role': 'USER'},
        verbose_name="Mijoz"
    )

    warehouse = models.ForeignKey(
        'warehouse.Warehouse',
        on_delete=models.PROTECT,
        related_name="orders",
        verbose_name="Savdo qilingan ombor"
    )

    payment_type = models.CharField(
        max_length=10,
        choices=PaymentType.choices,
        default=PaymentType.CASH,
        verbose_name="To'lov turi"
    )

    total_amount = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=Decimal("0.00"),
        verbose_name="Umumiy summa"
    )

    created_at = models.DateTimeField(auto_now_add=True, verbose_name="Savdo vaqti")

    class Meta:
        verbose_name = "Savdo cheki"
        verbose_name_plural = "Savdo cheklari"
        ordering = ['-created_at']

    def __str__(self):
        customer_phone = self.customer.phone_number if self.customer else "Noma'lum mijoz"
        return f"Chek #{self.id} | Mijoz: {customer_phone} | Summa: {self.total_amount} so'm"


class OrderItem(models.Model):
    """
    Savdo chekidagi har bir mahsulot va uning miqdori.
    """
    order = models.ForeignKey(
        Order,
        on_delete=models.CASCADE,
        related_name="items",
        verbose_name="Chek"
    )

    product = models.ForeignKey(
        'warehouse.Product',
        on_delete=models.PROTECT,
        related_name="order_items",
        verbose_name="Mahsulot"
    )

    quantity = models.DecimalField(
        max_digits=12,
        decimal_places=3,
        verbose_name="Sotilgan miqdor"
    )

    price = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        verbose_name="Sotish narxi (sotuv vaqtidagi)"
    )

    total_price = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        verbose_name="Joriy qator summasi"
    )

    class Meta:
        verbose_name = "Chek mahsuloti"
        verbose_name_plural = "Chek mahsulotlari"

    def __str__(self):
        return f"{self.product.name} - {self.quantity} dona x {self.price} so'm"

    def save(self, *args, **kwargs):
        # Narx va miqdor ko'paytmasini avtomatik hisoblab qo'shamiz
        self.total_price = self.quantity * self.price
        super().save(*args, **kwargs)