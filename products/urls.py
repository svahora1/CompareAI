
from django.urls import path
from . import views

urlpatterns = [
    path("", views.product_search, name="product_search"),
    path("search/", views.product_search, name="product_search_page"),
    path("compare/", views.compare_products, name="compare_products"),
    path("import/", views.import_product, name="import_product"),
]
