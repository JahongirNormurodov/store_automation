from django.db import models
from django.contrib.auth.models import AbstractUser, BaseUserManager


class UserManager(BaseUserManager):
    use_in_migrations = True

    def _create_user(self, phone_number, password, **extra):
        if not phone_number:
            raise ValueError(" Insert phone number !")
        user = self.model(phone_number=phone_number, **extra)
        user.set_password(password)  ## passwordni hash qiladi
        user.save(using=self._db)
        return user

    def create_user(self, phone_number, password=None, **extra):
        extra.setdefault("is_staff", False)
        extra.setdefault("is_superuser", False)
        return self._create_user(phone_number, password, **extra)

    def create_superuser(self, **extra):
        extra.setdefault("is_staff", True)
        extra.setdefault("is_superuser", True)
        extra.setdefault("role", User.Role.MANAGER)
        


class User(AbstractUser):
    class Role(models.TextChoices):
        MANAGER = "manager", "Manager"
        CASHIER = "cashier", "Cashier"
        USER = "user", "User"

    username = None  # username kerak emas
    phone_number = models.CharField(max_length=20, unique=True)
    role = models.CharField(max_length=10, choices=Role.choices, default=Role.USER)


    full_name = models.CharField(max_length=100, blank=True, null=True)
    credit_limit = models.DecimalField(max_digits=12, decimal_places=2, default=0.00)

    USERNAME_FIELD = "phone_number" ### login qilganda telefon raqami orqali login boladi

    REQUIRED_FIELDS = []  # phone_number allaqachon USERNAME_FIELD

    objects = UserManager()

    def __str__(self):
        return self.phone_number
