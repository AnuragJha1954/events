from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.authtoken.models import Token
from drf_yasg.utils import swagger_auto_schema
from drf_yasg import openapi
from .serializers import LoginSerializer

@swagger_auto_schema(
    method="post",
    operation_summary="User Login",
    operation_description="Login with email and password to get authentication token.",
    request_body=LoginSerializer,
    responses={
        200: openapi.Response(
            description="Login successful",
            examples={
                "application/json": {
                    "token": "1234567890abcdef...",
                    "user": {
                        "id": 1,
                        "email": "test@example.com",
                        "full_name": "Test User"
                    }
                }
            },
        ),
        400: "Invalid email or password",
    },
)
@api_view(["POST"])
@permission_classes([AllowAny])
def login_view(request):
    serializer = LoginSerializer(data=request.data)
    if serializer.is_valid():
        user = serializer.validated_data["user"]
        token, _ = Token.objects.get_or_create(user=user)
        return Response({
            "token": token.key,
            "user": {
                "id": user.id,
                "email": user.email,
                "full_name": user.full_name
            }
        })
    return Response(serializer.errors, status=400)
