from django.core.validators import MinValueValidator, RegexValidator
from django.db import models

sku_validator = RegexValidator(
    r"^[A-Z0-9-]{3,40}$", "Use 3 to 40 capital letters, numbers or hyphens."
)


class Category(models.Model):
    """A product group, such as Lighting. A category can sit under a parent."""

    name = models.CharField(max_length=100)
    parent = models.ForeignKey(
        "self", null=True, blank=True, on_delete=models.PROTECT,
        related_name="subcategories",
    )

    class Meta:
        ordering = ["name"]
        verbose_name_plural = "categories"

    def __str__(self):
        return self.name


class Product(models.Model):
    class Unit(models.TextChoices):
        PIECE = "PCS", "Piece"
        BOX = "BOX", "Box"
        KILOGRAM = "KG", "Kilogram"
        LITRE = "LTR", "Litre"
        METRE = "MTR", "Metre"

    class GstRate(models.IntegerChoices):
        ZERO = 0, "0%"
        FIVE = 5, "5%"
        TWELVE = 12, "12%"
        EIGHTEEN = 18, "18%"
        TWENTY_EIGHT = 28, "28%"

    sku = models.CharField(max_length=40, unique=True, validators=[sku_validator])
    name = models.CharField(max_length=200)
    category = models.ForeignKey(
        Category, on_delete=models.PROTECT, related_name="products"
    )
    description = models.TextField(blank=True)
    unit = models.CharField(max_length=5, choices=Unit.choices, default=Unit.PIECE)
    minimum_order_quantity = models.PositiveIntegerField(
        default=1, validators=[MinValueValidator(1)]
    )
    gst_percent = models.PositiveSmallIntegerField(
        choices=GstRate.choices, default=GstRate.EIGHTEEN
    )
    standard_price = models.DecimalField(
        max_digits=12, decimal_places=2, validators=[MinValueValidator(0)]
    )
    # Discontinued products stay in the database for old orders, but are hidden from new orders
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["name"]

    def save(self, *args, **kwargs):
        self.sku = self.sku.strip().upper()
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.sku} - {self.name}"
