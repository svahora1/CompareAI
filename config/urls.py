"""
URL configuration for config project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/5.0/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""
from django.contrib import admin
from django.urls import path
from products.views import home
from django.urls import path, include
from products import views
from products import views

urlpatterns = [
    path("admin/", admin.site.urls),

    # Homepage
    path("", views.home, name="home"),

    # Product search
    path("search/", views.product_search, name="product_search"),

    # Product matching (Database + eBay)
    path("compare/", views.find_similar_products, name="compare"),

    # Final product comparison and recommendation
    path(
        "comparison/",
        views.compare_products,
        name="compare_products"
    ),

    # Import products
    path("import/", views.import_product, name="import_product"),
]


