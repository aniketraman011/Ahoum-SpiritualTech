import django_filters
from django.db.models import F

from .models import Session


class SessionFilter(django_filters.FilterSet):
    category = django_filters.CharFilter(field_name="category", lookup_expr="iexact")
    min_price = django_filters.NumberFilter(field_name="price_inr", lookup_expr="gte")
    max_price = django_filters.NumberFilter(field_name="price_inr", lookup_expr="lte")
    date_from = django_filters.DateFilter(field_name="start_time", lookup_expr="date__gte")
    date_to = django_filters.DateFilter(field_name="start_time", lookup_expr="date__lte")
    available_only = django_filters.BooleanFilter(method="filter_available_only")

    class Meta:
        model = Session
        fields = ["category", "min_price", "max_price", "date_from", "date_to", "available_only"]

    def filter_available_only(self, queryset, name, value):
        if value:
            return queryset.filter(seats_taken_annotated__lt=F("capacity"))
        return queryset
