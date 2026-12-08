from django.db import models

# Create your models here.
class Product(models.Model):
    name = models.CharField(max_length=200)
    brand = models.CharField(max_length=100, blank=True)
    category = models.CharField(max_length=100, blank=True)
    description = models.TextField(blank=True)

    price = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        null=True,
        blank=True
    )
    currency = models.CharField(max_length=10, default="CAD")

    website_name = models.CharField(max_length=200)
    product_url = models.URLField(max_length=1000)
    image_url = models.URLField(max_length=1000, blank=True)

    rating = models.DecimalField(
        max_digits=3,
        decimal_places=2,
        null=True,
        blank=True
    )
    condition = models.CharField(
        max_length=50,
        default="New",
        blank=True
    )
    review_count = models.PositiveIntegerField(default=0)

    specifications = models.JSONField(default=dict, blank=True)

    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.name} - {self.website_name}"

    class Meta:
        ordering = ["name"]