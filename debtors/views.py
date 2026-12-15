from decimal import Decimal, InvalidOperation
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from django.db import transaction
from django.utils import timezone

from accounts.permissions import IsManager, IsCashier, IsClientUser
from accounts.models import User
from .models import Debt, DebtHistory
from .serializers import DebtSerializer, DebtHistorySerializer

class ManagerDebtListView(APIView):
    """
    Menejer dashboard'i uchun barcha qarzdorlar ro'yxati (Qidiruv va Filtr bilan).
    URL: GET /api/v1/debtors/manager/list/
    """
    permission_classes = [IsAuthenticated, IsManager]

    def get(self, request):
        debts = Debt.objects.filter(total_debt__gt=0).order_by('-total_debt')
        
        # Telefon raqami yoki ismi bo'yicha qidirish (phone_number ga to'g'irlandi)
        search_query = request.query_params.get('search')
        if search_query:
            debts = debts.filter(user__phone_number__icontains=search_query) | debts.filter(user__first_name__icontains=search_query)

        # Bloklanganlik bo'yicha filtr
        blocked_filter = request.query_params.get('is_blocked')
        if blocked_filter is not None:
            debts = debts.filter(is_blocked=blocked_filter.lower() == 'true')

        serializer = DebtSerializer(debts, many=True)
        return Response(serializer.data, status=status.HTTP_200_OK)


class ManagerUpdateLimitView(APIView):
    """
    Menejer tomonidan mijozning qarz limiti yoki blok holatini o'zgartirish.
    URL: PATCH /api/v1/debtors/manager/update/<int:user_id>/
    """
    permission_classes = [IsAuthenticated, IsManager]

    def patch(self, request, user_id):
        try:
            debt_profile = Debt.objects.get(user_id=user_id)
        except Debt.DoesNotExist:
            return Response({"error": "Qarz hisobi topilmadi"}, status=status.HTTP_404_NOT_FOUND)

        # Faqat max_limit yoki is_blocked maydonlarini yangilashga ruxsat beramiz
        serializer = DebtSerializer(debt_profile, data=request.data, partial=True)
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data, status=status.HTTP_200_OK)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class CashierPayDebtView(APIView):
    """
    Kassir mijoz olib kelgan pulni qabul qilib, qarzni yopishi (Kamaytirishi).
    URL: POST /api/v1/debtors/cashier/pay/
    """
    permission_classes = [IsAuthenticated, IsCashier]

    @transaction.atomic
    def post(self, request):
        client_phone = request.data.get("client_phone")
        raw_amount = request.data.get("amount") # Mijoz to'layotgan summa
        comment = request.data.get("comment", "")

        if not client_phone or not raw_amount:
            return Response({"error": "Telefon raqami va summa kiritilishi shart!"}, status=status.HTTP_400_BAD_REQUEST)

        try:
            pay_amount = Decimal(str(raw_amount))
            if pay_amount <= 0:
                return Response({"error": "To'lov summasi noldan katta bo'lishi kerak!"}, status=status.HTTP_400_BAD_REQUEST)
            
            # phone_number ishlatildi
            client = User.objects.get(phone_number=client_phone, role='USER')
            debt_profile = Debt.objects.get(user=client)
        except (User.DoesNotExist, Debt.DoesNotExist):
            return Response({"error": "Bunday qarzdor mijoz topilmadi!"}, status=status.HTTP_404_NOT_FOUND)
        except (ValueError, InvalidOperation):
            return Response({"error": "Summa raqam ko'rinishida bo'lishi shart!"}, status=status.HTTP_400_BAD_REQUEST)

        if debt_profile.total_debt < pay_amount:
            return Response({"error": f"To'lov summasi joriy qarzdan ko'p! Maksimal to'lov: {debt_profile.total_debt} so'm"}, status=status.HTTP_400_BAD_REQUEST)

        # 1. Qarz balansini kamaytirish
        debt_profile.total_debt -= pay_amount
        debt_profile.last_payment_date = timezone.now()
        
        # Agar qarz to'liq yopilsa, avtomatik blokdan chiqarish mantiqi
        if debt_profile.total_debt == 0:
            debt_profile.is_blocked = False
            
        debt_profile.save()

        # 2. Qarz harakatlari tarixiga (Log) yozish
        DebtHistory.objects.create(
            user=client,
            amount=pay_amount,
            transaction_type='PAID', # To'landi
            cashier=request.user,     # Amaliyotni bajargan kassa xodimi
            comment=comment
        )

        return Response({
            "message": "Qarz muvaffaqiyatli to'landi.",
            "remaining_debt": str(debt_profile.total_debt)
        }, status=status.HTTP_200_OK)


class ClientDebtProfileView(APIView):
    """
    Mijoz o'zining shaxsiy veb-sahifasiga kirganda faqat o'z qarzini ko'rishi.
    URL: GET /api/v1/debtors/client/my-debt/
    """
    permission_classes = [IsAuthenticated, IsClientUser]

    def get(self, request):
        try:
            debt_profile = Debt.objects.get(user=request.user)
            histories = DebtHistory.objects.filter(user=request.user)[:10] # Oxirgi 10 ta harakat tarixlari
            
            profile_serializer = DebtSerializer(debt_profile)
            history_serializer = DebtHistorySerializer(histories, many=True)
            
            return Response({
                "profile": profile_serializer.data,
                "recent_history": history_serializer.data
            }, status=status.HTTP_200_OK)
        except Debt.DoesNotExist:
            return Response({"error": "Sizda qarz hisobi mavjud emas."}, status=status.HTTP_404_NOT_FULL_FOUND if hasattr(status, 'HTTP_404_NOT_FOUND') else status.HTTP_404_NOT_FOUND)

