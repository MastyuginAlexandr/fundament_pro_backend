from django.contrib import admin
from .models import Soil, Foundation, FoundationSoil


@admin.register(Soil)
class SoilAdmin(admin.ModelAdmin):
    list_display = ('id', 'name', 'resistance', 'category', 'is_deleted', 'created_at')
    list_filter = ('is_deleted', 'category', 'created_at')
    search_fields = ('name', 'description')
    readonly_fields = ('created_at',)


@admin.register(Foundation)
class FoundationAdmin(admin.ModelAdmin):
    list_display = ('id', 'status', 'creator', 'required_load', 'created_at', 'completed_at')
    list_filter = ('status', 'created_at', 'completed_at')
    search_fields = ('creator__username',)
    readonly_fields = ('created_at',)
    raw_id_fields = ('creator', 'moderator')


@admin.register(FoundationSoil)
class FoundationSoilAdmin(admin.ModelAdmin):
    list_display = ('foundation', 'soil', 'depth')
    list_filter = ('foundation__status',)
    raw_id_fields = ('foundation', 'soil')
