from rest_framework import generics ,status ,permissions
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.views import TokenObtainPairView
from .models import User

from .permissions import IsManager

from .serializers import (
    LogoutSerializer, MyTokenObtainPairSerializer,
    RegisterSerializer, UserSerializer,
)

class RegisterView(generics.CreateAPIView):
    queryset = User.objects.all()
    serializer_class = RegisterSerializer
    permission_classes = [AllowAny]

class LoginView(TokenObtainPairView):
    serializer_class = MyTokenObtainPairSerializer


class LogoutView(APIView):
    def post(self,request):
        serializer = LogoutSerializer(data = request.data)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(status=status.HTTP_205_RESET_CONTENT)


class MeView(generics.RetrieveUpdateAPIView):
    serializer_class = UserSerializer

    def get_object(self):
        return self.request.user
    
class UserListView(generics.ListAPIView):
    """Faqat manager barcha foydalanuvchilarni ko'radi."""
    queryset = User.objects.all()
    serializer_class = UserSerializer
    permission_classes = [IsManager]

