from django.contrib import admin
from .models import Property, Amenity, PropertyImage, PropertyReport


class PropertyImageInline(admin.TabularInline):
    model = PropertyImage
    extra = 3


@admin.register(Property)
class PropertyAdmin(admin.ModelAdmin):
    inlines = [PropertyImageInline]
    list_display = ('title', 'owner', 'property_type', 'rent', 'is_available', 'is_suspended', 'report_count')
    list_filter = ('property_type', 'is_available', 'is_suspended')
    search_fields = ('title', 'address', 'owner__username')
    actions = ['suspend_properties', 'unsuspend_properties']

    def report_count(self, obj):
        return obj.reports.count()
    report_count.short_description = 'Reports'

    def suspend_properties(self, request, queryset):
        queryset.update(is_suspended=True)
    suspend_properties.short_description = "Suspend selected properties"

    def unsuspend_properties(self, request, queryset):
        queryset.update(is_suspended=False)
    unsuspend_properties.short_description = "Unsuspend selected properties"


@admin.register(PropertyReport)
class PropertyReportAdmin(admin.ModelAdmin):
    list_display = ('property', 'reporter', 'reason', 'is_reviewed', 'created_at')
    list_filter = ('reason', 'is_reviewed', 'created_at')
    search_fields = ('property__title', 'reporter__username', 'description')
    actions = ['mark_as_reviewed']

    def mark_as_reviewed(self, request, queryset):
        queryset.update(is_reviewed=True)
    mark_as_reviewed.short_description = "Mark selected reports as reviewed"


admin.site.register(Amenity)
