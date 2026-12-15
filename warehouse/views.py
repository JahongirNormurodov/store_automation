from decimal import Decimal

from django.db.models import Sum, F
from django.db.models.functions import Coalesce
from django.utils import timezone
from datetime import timedelta

from rest_framework import viewsets, mixins, permissions, status
from rest_framework.decorators import action
from rest_framework.exceptions import PermissionDenied
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.permissions import IsManager, IsManagerOrCashier
from .models import Product, Warehouse, StockMovement, Batch, Category, Stock
from .serializers import (
    ProductSerializer,
    ProductCashierSerializer,
    BatchSerializer,
    WarehouseSerializer,
    CategorySerializer,
    StockSerializer,
    StockMovementCreateSerializer,
    StockMovementSerializer,
    LowStockSerializer,
)


# ---------- CATEGORY ----------

class CategoryViewSet(viewsets.ModelViewSet):
    queryset = Category.objects.all()
    serializer_class = CategorySerializer

    def get_permissions(self):
        if self.action in ("list", "retrieve"):
            return [IsManagerOrCashier()]
        return [IsManager()]          # yaratish, tahrirlash, o'chirish


# ---------- WAREHOUSE ----------

class WarehouseViewSet(viewsets.ModelViewSet):
    queryset = Warehouse.objects.all()
    serializer_class = WarehouseSerializer

    def get_permissions(self):
        if self.action in ("list", "retrieve"):
            return [IsManagerOrCashier()]
        return [IsManager()]


# ---------- PRODUCT ----------

class ProductViewSet(viewsets.ModelViewSet):
    queryset = Product.objects.select_related("category")

    def get_permissions(self):
        if self.action in ("list", "retrieve"):
            return [IsManagerOrCashier()]
        return [IsManager()]

    def get_serializer_class(self):
        if self.request.user.role == "manager":
            return ProductSerializer
        return ProductCashierSerializer

    def get_queryset(self):
        qs = super().get_queryset()
        # Kassir faqat faol mahsulotlarni ko'radi
        if self.request.user.role != "manager":
            qs = qs.filter(is_active=True)
        # Qidiruv: /products/?search=sut  yoki  ?barcode=123
        search = self.request.query_params.get("search")
        barcode = self.request.query_params.get("barcode")
        if search:
            qs = qs.filter(name__icontains=search)
        if barcode:
            qs = qs.filter(barcode=barcode)
        return qs

    def perform_destroy(self, instance):
        # Butunlay o'chirmaymiz, faqat yashiramiz
        instance.is_active = False
        instance.save()

    @action(detail=True, methods=["patch"], url_path="set-prices")
    def set_prices(self, request, pk=None):
        """Faqat narxlarni o'zgartirish: PATCH /products/5/set-prices/"""
        product = self.get_object()
        serializer = ProductSerializer(
            product, data=request.data, partial=True, context={"request": request}
        )
        serializer.is_valid(raise_exception=True)
        # Faqat narx maydonlari o'zgarsin
        allowed = {k: v for k, v in serializer.validated_data.items()
                   if k in ("cost_price", "sell_price")}
        for field, value in allowed.items():
            setattr(product, field, value)
        product.save(update_fields=list(allowed.keys()) or None)
        return Response(ProductSerializer(product, context={"request": request}).data)


# ---------- STOCK (faqat o'qish) ----------

class StockViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = Stock.objects.select_related("product", "warehouse")
    serializer_class = StockSerializer
    permission_classes = [IsManagerOrCashier]

    def get_queryset(self):
        qs = super().get_queryset()
        warehouse = self.request.query_params.get("warehouse")
        if warehouse:
            qs = qs.filter(warehouse_id=warehouse)
        return qs


# ---------- BATCH (faqat o'qish) ----------

class BatchViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = Batch.objects.select_related("product", "warehouse").filter(quantity__gt=0)
    serializer_class = BatchSerializer
    permission_classes = [IsManager]


# ---------- STOCK MOVEMENT ----------

class StockMovementViewSet(mixins.CreateModelMixin,
                           mixins.ListModelMixin,
                           mixins.RetrieveModelMixin,
                           viewsets.GenericViewSet):
    """Faqat yaratish va ko'rish. PUT/PATCH/DELETE yo'q: tarix o'zgarmas."""
    permission_classes = [IsManagerOrCashier]

    def get_queryset(self):
        qs = StockMovement.objects.select_related(
            "product", "from_warehouse", "to_warehouse", "created_by"
        ).order_by("-created_at")
        # Kassir faqat o'zi qilgan harakatlarni ko'radi
        if self.request.user.role != "manager":
            qs = qs.filter(created_by=self.request.user)
        return qs

    def get_serializer_class(self):
        if self.action == "create":
            return StockMovementCreateSerializer
        return StockMovementSerializer

    def perform_create(self, serializer):
        user = self.request.user
        movement_type = serializer.validated_data["movement_type"]
        # Kassir faqat sotuv (OUT) qila oladi
        if user.role != "manager" and movement_type != StockMovement.Type.OUT:
            raise PermissionDenied("Cashier only can sell products.")
        serializer.save()


# ---------- DASHBOARD ----------

class ManagerDashboardView(APIView):
    """Manager uchun ogohlantirishlar: kam qoldiq va muddat."""
    permission_classes = [IsManager]

    def get(self, request):
        days = int(request.query_params.get("days", 7))
        today = timezone.localdate()

        low_stock = (
            Product.objects.filter(is_active=True)
            .annotate(total=Coalesce(Sum("stocks__quantity"), Decimal("0")))
            .filter(total__lte=F("min_quantity"))
        )

        expiring = Batch.objects.filter(
            quantity__gt=0,
            expiry_date__isnull=False,
            expiry_date__lte=today + timedelta(days=days),
        ).select_related("product", "warehouse").order_by("expiry_date")

        expired = expiring.filter(expiry_date__lt=today)

        return Response({
            "low_stock": LowStockSerializer(low_stock, many=True).data,
            "expiring_soon": BatchSerializer(expiring.exclude(expiry_date__lt=today), many=True).data,
            "expired": BatchSerializer(expired, many=True).data,
        })


    






