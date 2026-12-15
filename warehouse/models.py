from django.db import models
from django.conf import settings

class Category(models.Model):
    name = models.CharField(max_length=100)

    def __str__(self):
        return self.name


class Product(models.Model):
    name = models.CharField(max_length=100)
    barcode = models.CharField(max_length=50, unique=True)
    
    category = models.ForeignKey(Category, on_delete=models.PROTECT, related_name="products")
    cost_price = models.DecimalField(max_digits=12, decimal_places=2)   # sotib olish narxi
    sell_price = models.DecimalField(max_digits=12, decimal_places=2)   # sotish narxi
    is_active = models.BooleanField(default=True)

    min_quantity = models.PositiveIntegerField(default=5)
    has_expiry = models.BooleanField(default=False) 

    def __str__(self):
        return self.name


class Warehouse(models.Model): ## ombor 
    name = models.CharField(max_length=100)
    address = models.CharField(max_length=255, blank=True)

    def __str__(self):
        return self.name


class Stock(models.Model):  ### Qoldiq
    product = models.ForeignKey(Product, on_delete=models.PROTECT, related_name="stocks")
    warehouse = models.ForeignKey(Warehouse, on_delete=models.PROTECT, related_name="stocks")
    quantity = models.IntegerField(default=0)
    shelf = models.CharField(max_length=50, blank=True)

    class Meta:
        unique_together = ("product", "warehouse")   # bir mahsulot bir omborda bitta yozuv

    def __str__(self):
        return f"{self.product} - {self.warehouse}: {self.quantity}"
    

class Batch(models.Model):
    """Kelgan tovar partiyasi. Yaroqlilik muddati shu yerda."""
    product = models.ForeignKey(Product, on_delete=models.PROTECT, related_name="batches")
    warehouse = models.ForeignKey(Warehouse, on_delete=models.PROTECT, related_name="batches")
    quantity = models.DecimalField(max_digits=12, decimal_places=3,default=0)
    expiry_date = models.DateField(null=True, blank=True)
    received_at = models.DateTimeField(auto_now_add=True)


class StockMovement(models.Model):
    class Type(models.TextChoices):
        IN = "in", "Kirim"
        OUT = "out", "Chiqim (sotuv)"
        TRANSFER = "transfer", "O'tkazma"
        WASTE = "waste", "Yaroqsiz (spisaniya)"

    product = models.ForeignKey(Product, on_delete=models.PROTECT, related_name="movements")

    movement_type = models.CharField(max_length=10, choices=Type.choices)

    quantity = models.DecimalField(max_digits=12, decimal_places=3)

    from_warehouse = models.ForeignKey(Warehouse, null=True, blank=True,
                                       on_delete=models.PROTECT, related_name="outgoing")
    
    to_warehouse = models.ForeignKey(Warehouse, null=True, blank=True,
                                     on_delete=models.PROTECT, related_name="incoming")
    
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)

    note = models.CharField(max_length=255, blank=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
