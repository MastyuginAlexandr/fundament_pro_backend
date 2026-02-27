from django.urls import path
from . import views

app_name = 'fundament'

urlpatterns = [
    path('', views.index_view, name='index'),
    path('details/<int:soil_id>/', views.details_view, name='details'),
    path('calculation/<int:request_id>/', views.calculation_view, name='calculation'),
]
