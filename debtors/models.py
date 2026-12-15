from django.db import models
from django.conf import settings
from django.core.exceptions import ValidationError
from django.utils import timezone


class Debt(models.Model):
    """
    Mijozlarning joriy qarz balansi va qarz limitlari jadvali.
    Faqat 'USER' rolidagi foydalanuvchilar uchun hisob ochiladi.
    """
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="debt_profile",
        limit_choices_to={'role': 'USER'},
        verbose_name="Mijoz"
    )
    
    total_debt = models.DecimalField(
        max_digits=12, 
        decimal_places=2, 
        default=0.00, 
        verbose_name="Joriy qarz miqdori"
    )
    max_limit = models.DecimalField(
        max_digits=12, 
        decimal_places=2, 
        default=1000000.00,  # Standart 1 mln so'm limit
        verbose_name="Menejer belgilagan limit"
    )
    is_blocked = models.BooleanField(
        default=False, 
        verbose_name="Menejer tomonidan bloklangan"
    )

    last_payment_date = models.DateTimeField(
        null=True, 
        blank=True, 
        verbose_name="Oxirgi marta qarz to'lagan sanasi"
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Qarz hisobi"
        verbose_name_plural = "Qarz hisoblari"

    def __str__(self):
        # phone_number ga to'g'irlandi
        return f"{self.user.phone_number} | Qarz: {self.total_debt} / Limit: {self.max_limit}"

    def clean(self):
        """Menejer tomonidan limitni noto'g'ri belgilanishini oldini olish"""
        if self.max_limit < 0:
            raise ValidationError("Qarz limiti manfiy bo'lishi mumkin emas!")
        if self.total_debt < 0:
            raise ValidationError("Qarz balansi manfiy bo'lishi mumkin emas (mijoz haqdor bo'lolmaydi)!")
        

class DebtHistory(models.Model):
    """
    Qarz olish va qarz to'lash amaliyotlarining to'liq tarixi (Tranzaksiyalar logi).
    """
    TRANSACTION_TYPES = (
        ('TAKEN', 'Qarz olindi (Kassadan xarid)'),
        ('PAID', 'Qarz to\'landi (Kassaga to\'lov)'),
    )

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='debt_histories',
        verbose_name="Mijoz"
    )
    
    # sales ilovasidagi Order modeliga bog'lanadi (null=True chunki qarz uzganda order bo'lmaydi)
    order = models.ForeignKey(
        'sales.Order', 
        on_delete=models.SET_NULL, 
        null=True, 
        blank=True, 
        related_name='debt_transactions',
        verbose_name="Sotuv cheki (Order)"
    )

    amount = models.DecimalField(
        max_digits=12, 
        decimal_places=2, 
        verbose_name="Amaliyot summasi",
    )
    
    # max_digits o'rniga max_length ishlatildi
    transaction_type = models.CharField(
        max_length=10, 
        choices=TRANSACTION_TYPES, 
        verbose_name="Amaliyot turi",
    )
    
    cashier = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        related_name='processed_debts',
        limit_choices_to={'role': 'CASHIER'},
        verbose_name="Amaliyotni bajargan kassir"
    )
    
    comment = models.TextField(
        null=True, 
        blank=True, 
        verbose_name="Izoh (masalan: Plastik orqali qisman to'ladi)"
    )

    created_at = models.DateTimeField(default=timezone.now, verbose_name="Amaliyot vaqti")

    class Meta:
        verbose_name = "Qarz harakati"
        verbose_name_plural = "Qarz harakatlari"
        ordering = ['-created_at']  # Eng yangi harakatlar tepada turadi

    def __str__(self):
        return f"{self.user.phone_number} | {self.get_transaction_type_display()} | {self.amount} so'm"
        



    










