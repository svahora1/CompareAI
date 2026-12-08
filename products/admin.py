from django.contrib import admin

# Register your models here.

from .models import Product


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = (
        "name",
        "brand",
        "category",
        "price",
        "currency",
        "website_name",
        "rating",
    )

    search_fields = ("name", "brand", "category", "website_name")
    list_filter = ("category", "website_name", "currency")
