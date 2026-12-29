from django.core.exceptions import ValidationError
from decimal import Decimal

from django.core.validators import (
    MaxValueValidator,
    MinValueValidator,
    RegexValidator,
)
from django.db import models

sku_validator = RegexValidator(
    r"^[A-Z0-9-]{3,40}$", "Use 3 to 40 capital letters, numbers or hyphens."
)


def validate_barcode(value):
    """Accept EAN-8, UPC-A, EAN-13 or GTIN-14 numbers with a correct check digit."""
    if not value.isdigit() or len(value) not in (8, 12, 13, 14):
        raise ValidationError("Enter 8, 12, 13 or 14 digits.")
    digits = [int(d) for d in value]
    body, check = digits[:-1], digits[-1]
    # Digits are weighted 3 and 1 alternately, starting from the right
    total = sum(d * (3 if (len(body) - i) % 2 == 1 else 1) for i, d in enumerate(body))
    if (10 - total % 10) % 10 != check:
        raise ValidationError("The barcode check digit is wrong.")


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
    barcode = models.CharField(
        max_length=14, unique=True, null=True, blank=True,
        validators=[validate_barcode],
    )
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


class ProductImage(models.Model):
    """A photo of a product. The file is stored under a random name."""

    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name="images")
    stored_name = models.CharField(max_length=80, unique=True)
    original_name = models.CharField(max_length=255)
    content_type = models.CharField(max_length=30)
    size = models.PositiveIntegerField()
    uploaded_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["uploaded_at", "pk"]


class ProductSpecification(models.Model):
    """One detail about a product, such as Wattage = 9 W."""

    product = models.ForeignKey(
        Product, on_delete=models.CASCADE, related_name="specifications"
    )
    name = models.CharField(max_length=80)
    value = models.CharField(max_length=200)

    class Meta:
        ordering = ["name"]
        constraints = [
            models.UniqueConstraint(
                fields=["product", "name"], name="products_spec_unique_name"
            )
        ]

    def __str__(self):
        return f"{self.name}: {self.value}"


class PriceRule(models.Model):
    """A special price for every distributor, every dealer, or one customer.

    Rules are chosen by get_price() in pricing.py.
    """

    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name="price_rules")
    # Either one customer, or a customer type, never both
    customer = models.ForeignKey(
        "network.Customer", null=True, blank=True,
        on_delete=models.PROTECT, related_name="price_rules",
    )
    customer_type = models.CharField(
        max_length=20, blank=True,
        choices=[("DISTRIBUTOR", "Distributor"), ("DEALER", "Dealer")],
    )
    price = models.DecimalField(
        max_digits=12, decimal_places=2, validators=[MinValueValidator(0)]
    )
    valid_from = models.DateField()
    valid_to = models.DateField(null=True, blank=True)  # empty means no end date
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-valid_from", "-pk"]
        constraints = [
            models.CheckConstraint(
                condition=(
                    models.Q(customer__isnull=False, customer_type="")
                    | (models.Q(customer__isnull=True) & ~models.Q(customer_type=""))
                ),
                name="products_price_one_target",
            ),
            models.CheckConstraint(
                condition=(
                    models.Q(valid_to__isnull=True)
                    | models.Q(valid_to__gte=models.F("valid_from"))
                ),
                name="products_price_valid_dates",
            ),
        ]

    def __str__(self):
        target = self.customer or self.get_customer_type_display()
        return f"{self.product.sku}: {self.price} for {target}"


class QuantityDiscount(models.Model):
    """A discount for buying at least a set quantity of one product."""

    product = models.ForeignKey(
        Product, on_delete=models.CASCADE, related_name="quantity_discounts"
    )
    min_quantity = models.PositiveIntegerField(validators=[MinValueValidator(1)])
    discount_percent = models.DecimalField(
        max_digits=5, decimal_places=2,
        validators=[MinValueValidator(Decimal("0")), MaxValueValidator(Decimal("100"))],
    )
    valid_from = models.DateField()
    valid_to = models.DateField(null=True, blank=True)  # empty means no end date
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["min_quantity", "pk"]
        constraints = [
            models.CheckConstraint(
                condition=(
                    models.Q(valid_to__isnull=True)
                    | models.Q(valid_to__gte=models.F("valid_from"))
                ),
                name="products_discount_valid_dates",
            ),
        ]

    def __str__(self):
        return f"{self.product.sku}: {self.discount_percent}% for {self.min_quantity}+"
