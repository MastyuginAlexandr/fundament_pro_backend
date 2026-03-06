from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import (
    SoilViewSet, FoundationViewSet, FoundationSoilViewSet, UserViewSet
)

app_name = 'fundament'

router = DefaultRouter()
router.register(r'soils', SoilViewSet, basename='soil')
router.register(r'foundations', FoundationViewSet, basename='foundation')
router.register(r'foundation-soils', FoundationSoilViewSet, basename='foundation-soil')
router.register(r'users', UserViewSet, basename='user')

urlpatterns = [
    path('', include(router.urls)),
    path('foundation-soils/<int:foundation_id>/<int:soil_id>/', 
         FoundationSoilViewSet.as_view({'put': 'update', 'delete': 'destroy'}), 
         name='foundation-soil-detail'),
]
