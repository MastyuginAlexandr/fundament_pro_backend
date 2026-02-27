from django.urls import path
from . import views

app_name = 'fundament'

urlpatterns = [
    path('', views.index_view, name='index'),
    path('details/<int:soil_id>/', views.details_view, name='details'),
    path('foundation/<int:foundation_id>/', views.foundation_view, name='foundation'),
    path('add-to-foundation/', views.add_to_foundation_view, name='add_to_foundation'),
    path('delete-foundation/<int:foundation_id>/', views.delete_foundation_view, name='delete_foundation'),
]
