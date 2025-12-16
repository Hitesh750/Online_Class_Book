from django.urls import path
from .views import RegisterView, AvailabilityCreateView, AvailabilityListView, BookingCreateView, BookingListView

urlpatterns = [
    path('register/', RegisterView.as_view(), name='register'),
    path('availabilities/', AvailabilityListView.as_view(), name='availability_list'),
    path('availabilities/create/', AvailabilityCreateView.as_view(), name='availability_create'),
    path('bookings/create/', BookingCreateView.as_view(), name='booking_create'),
    path('bookings/', BookingListView.as_view(), name='booking_list'),
]