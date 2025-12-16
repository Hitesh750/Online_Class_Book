from rest_framework import generics
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated, AllowAny 
from .models import Availability, Booking, User
from .serializers import UserSerializer, AvailabilitySerializer, BookingSerializer
from rest_framework_simplejwt.authentication import JWTAuthentication
from rest_framework_simplejwt.views import TokenObtainPairView
from datetime import date, timedelta, datetime
from django.db.models import Q



class CustomTokenObtainPairView(TokenObtainPairView):
    permission_classes = [AllowAny]  

    def post(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        return Response({
            "access": serializer.validated_data["access"]
        })



class RegisterView(generics.CreateAPIView):
    queryset = User.objects.all()
    serializer_class = UserSerializer
    permission_classes = [AllowAny]  

# Teacher sets availability for next day
class AvailabilityCreateView(APIView):
    authentication_classes = [JWTAuthentication]
    permission_classes = [IsAuthenticated]

    def post(self, request):
        if request.user.role != 'teacher':
            return Response({'error': 'Only teachers can set availability'}, status=403)
        
        data = request.data.copy()
        data['teacher'] = request.user.id
        serializer = AvailabilitySerializer(data=data)
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data, status=201)
        return Response(serializer.errors, status=400)


# List availabilities (mainly for next day)
class AvailabilityListView(generics.ListAPIView):
    authentication_classes = [JWTAuthentication]
    permission_classes = [IsAuthenticated]
    serializer_class = AvailabilitySerializer

    def get_queryset(self):
        tomorrow = date.today() + timedelta(days=1)
        queryset = Availability.objects.filter(date=tomorrow)
        teacher_id = self.request.query_params.get('teacher_id')
        if teacher_id:
            queryset = queryset.filter(teacher_id=teacher_id)
        return queryset



class BookingCreateView(APIView):
    authentication_classes = [JWTAuthentication]
    permission_classes = [IsAuthenticated]

    def post(self, request):
        if request.user.role != 'student':
            return Response({'error': 'Only students can create bookings'}, status=403)
        
        data = request.data.copy()
        data['student'] = request.user.id

        # Auto-calculate end_time = start_time + 1 hour
        start_time_str = data.get('start_time')
        date_str = data.get('date')
        if start_time_str and date_str:
            try:
                start_dt = datetime.strptime(f"{date_str} {start_time_str}", "%Y-%m-%d %H:%M:%S")
                end_dt = start_dt + timedelta(hours=1)
                data['end_time'] = end_dt.strftime("%H:%M:%S")
            except ValueError:
                return Response({"error": "Invalid date or time format"}, status=400)
        
        serializer = BookingSerializer(data=data)
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data, status=201)
        return Response(serializer.errors, status=400)


# Teacher views their bookings
class BookingListView(APIView):
    authentication_classes = [JWTAuthentication]
    permission_classes = [IsAuthenticated]

    def get(self, request):
        if request.user.role != 'teacher':
            return Response({'error': 'Only teachers can view bookings'}, status=403)
        
        queryset = Booking.objects.filter(teacher=request.user)
        date_param = request.query_params.get('date')
        if date_param:
            queryset = queryset.filter(date=date_param)
        
        start_time_param = request.query_params.get('start_time')
        end_time_param = request.query_params.get('end_time')
        if start_time_param and end_time_param:
            queryset = queryset.filter(
                Q(start_time__gte=start_time_param) & Q(end_time__lte=end_time_param)
            )
        
        serializer = BookingSerializer(queryset, many=True)
        return Response(serializer.data)