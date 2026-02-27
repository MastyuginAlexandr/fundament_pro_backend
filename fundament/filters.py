import django_filters
from django.db import models
from .models import Soil, Foundation


class SoilFilter(django_filters.FilterSet):
    name = django_filters.CharFilter(field_name='name', lookup_expr='icontains')

    class Meta:
        model = Soil
        fields = ['name']


class FoundationFilter(django_filters.FilterSet):
    status = django_filters.ChoiceFilter(choices=Foundation.STATUS_CHOICES)
    formed_at_from = django_filters.DateTimeFilter(field_name='formed_at', lookup_expr='gte')
    formed_at_to = django_filters.DateTimeFilter(field_name='formed_at', lookup_expr='lte')

    class Meta:
        model = Foundation
        fields = ['status', 'formed_at_from', 'formed_at_to']



