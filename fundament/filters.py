import django_filters
from django.db import models
from .models import Soil, Foundation


class SoilFilter(django_filters.FilterSet):
    name = django_filters.CharFilter(field_name='name', lookup_expr='icontains')
    resistance = django_filters.NumberFilter(field_name='resistance', lookup_expr='exact')
    resistance_min = django_filters.NumberFilter(field_name='resistance', lookup_expr='gte')
    resistance_max = django_filters.NumberFilter(field_name='resistance', lookup_expr='lte')

    class Meta:
        model = Soil
        fields = ['name', 'resistance', 'resistance_min', 'resistance_max']


class FoundationFilter(django_filters.FilterSet):
    status = django_filters.ChoiceFilter(choices=Foundation.STATUS_CHOICES)
    formed_at_from = django_filters.DateFilter(field_name='formed_at__date', lookup_expr='gte')
    formed_at_to = django_filters.DateFilter(field_name='formed_at__date', lookup_expr='lte')

    class Meta:
        model = Foundation
        fields = ['status', 'formed_at_from', 'formed_at_to']





