import random
from decimal import Decimal
from datetime import timedelta

from django.contrib.auth.models import AbstractUser
from django.core.validators import MinValueValidator, MaxValueValidator
from django.db import models
from django.utils import timezone





class CustomUser(AbstractUser):
    USER_ROLES = (
        ('user',   'Foydalanuvchi'),
        ('seller', 'Sotuvchi'),
        ('admin',  'Admin'),
    )

    phone  = models.CharField(max_length=20, blank=True)
    bio    = models.TextField(blank=True)
    avatar = models.ImageField(upload_to='avatars/', blank=True, null=True)
    role   = models.CharField(max_length=10, choices=USER_ROLES, default='user')

    @property
    def is_seller(self):
        return self.role == 'seller' or self.is_staff

    @property
    def is_admin_role(self):
        return self.role == 'admin' or self.is_staff

    def __str__(self):
        return f"{self.username} ({self.get_role_display()})"







class Card(models.Model):
    user        = models.ForeignKey(CustomUser, on_delete=models.CASCADE, related_name='cards')
    card_number = models.CharField(max_length=16, unique=True)
    pin_code    = models.CharField(max_length=4)
    balance     = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal('0.00'))
    created_at  = models.DateTimeField(auto_now_add=True)

    def masked(self):
        return f"**** **** **** {self.card_number[-4:]}"

    def __str__(self):
        return f"{self.card_number} — {self.user.username}"






class Transaction(models.Model):
    TYPES = [
        ('deposit',  'Kirim'),
        ('transfer', "O'tkazma"),
        ('withdraw', 'Chiqim'),
        ('purchase', 'Xarid'),
    ]
    from_card = models.ForeignKey(
        Card, on_delete=models.SET_NULL, null=True, blank=True, related_name='sent'
    )
    to_card   = models.ForeignKey(
        Card, on_delete=models.SET_NULL, null=True, blank=True, related_name='received'
    )
    amount    = models.DecimalField(max_digits=12, decimal_places=2)
    type      = models.CharField(max_length=10, choices=TYPES)
    date      = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-date']

    def __str__(self):
        return f"{self.get_type_display()} | {self.amount:,.0f} UZS"





class EmailOTP(models.Model):
    user       = models.OneToOneField(CustomUser, on_delete=models.CASCADE, related_name='otp')
    code       = models.CharField(max_length=6)
    created_at = models.DateTimeField(auto_now_add=True)

    def save(self, *args, **kwargs):
        if not self.code:
            self.code = str(random.randint(100000, 999999))
        super().save(*args, **kwargs)

    def is_expired(self):
        return timezone.now() > self.created_at + timedelta(minutes=10)

    def __str__(self):
        return f"{self.user.username} — {self.code}"





class Category(models.Model):
    name        = models.CharField(max_length=100)
    slug        = models.SlugField(unique=True)
    description = models.TextField(blank=True)
    created_at  = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name_plural = "Categories"

    def __str__(self):
        return self.name






class Product(models.Model):
    category    = models.ForeignKey(
        Category, on_delete=models.SET_NULL, null=True, related_name='products'
    )

    seller      = models.ForeignKey(
        CustomUser,
        on_delete=models.SET_NULL,
        null=True, blank=True,
        related_name='products',
        limit_choices_to={'role': 'seller'},
    )
    name        = models.CharField(max_length=200)
    slug        = models.SlugField(unique=True)
    description = models.TextField()
    price       = models.DecimalField(max_digits=10, decimal_places=2)
    stock       = models.PositiveIntegerField(default=0)
    image       = models.ImageField(upload_to='products/', blank=True, null=True)
    is_active   = models.BooleanField(default=True)
    views_count = models.PositiveIntegerField(default=0)
    created_at  = models.DateTimeField(auto_now_add=True)
    updated_at  = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.name





class ProductLike(models.Model):
    user       = models.ForeignKey(CustomUser, on_delete=models.CASCADE, related_name='likes')
    product    = models.ForeignKey(Product, on_delete=models.CASCADE, related_name='likes')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('user', 'product')

    def __str__(self):
        return f"{self.user} liked {self.product}"








class RecentlyViewed(models.Model):
    user      = models.ForeignKey(CustomUser, on_delete=models.CASCADE, related_name='recently_viewed')
    product   = models.ForeignKey(Product, on_delete=models.CASCADE, related_name='viewed_by')
    viewed_at = models.DateTimeField(auto_now=True)

    class Meta:
        unique_together = ('user', 'product')
        ordering        = ['-viewed_at']

    def __str__(self):
        return f"{self.user} viewed {self.product}"








class Comment(models.Model):
    user       = models.ForeignKey(CustomUser, on_delete=models.CASCADE, related_name='comments')
    product    = models.ForeignKey(Product, on_delete=models.CASCADE, related_name='comments')
    text       = models.TextField()
    rating     = models.PositiveSmallIntegerField(
        validators=[MinValueValidator(1), MaxValueValidator(5)], default=5
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.user} - {self.product} ({self.rating}★)"






class Cart(models.Model):
    user       = models.OneToOneField(CustomUser, on_delete=models.CASCADE, related_name='cart')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def get_total(self):
        return sum(item.get_subtotal() for item in self.items.all())

    def __str__(self):
        return f"{self.user.username}'s cart"


class CartItem(models.Model):
    cart     = models.ForeignKey(Cart, on_delete=models.CASCADE, related_name='items')
    product  = models.ForeignKey(Product, on_delete=models.CASCADE)
    quantity = models.PositiveIntegerField(default=1)

    def get_subtotal(self):
        return self.product.price * self.quantity

    def __str__(self):
        return f"{self.quantity}x {self.product.name}"






class Order(models.Model):
    STATUS_CHOICES = [
        ('pending',    'Kutilmoqda'),
        ('processing', 'Jarayonda'),
        ('shipped',    'Yetkazilmoqda'),
        ('delivered',  'Yetkazildi'),
        ('cancelled',  'Bekor qilindi'),
    ]
    user           = models.ForeignKey(CustomUser, on_delete=models.CASCADE, related_name='orders')
    status         = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    total_price    = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    address        = models.TextField()
    paid_with_card = models.ForeignKey(
        Card, on_delete=models.SET_NULL, null=True, blank=True, related_name='orders'
    )
    created_at  = models.DateTimeField(auto_now_add=True)
    updated_at  = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"Order #{self.id} - {self.user.username} ({self.status})"


class OrderItem(models.Model):
    order        = models.ForeignKey(Order, on_delete=models.CASCADE, related_name='items')
    product      = models.ForeignKey(Product, on_delete=models.SET_NULL, null=True)
    product_name = models.CharField(max_length=200)
    price        = models.DecimalField(max_digits=10, decimal_places=2)
    quantity     = models.PositiveIntegerField()

    def get_subtotal(self):
        return self.price * self.quantity

    def __str__(self):
        return f"{self.quantity}x {self.product_name}"







class Wishlist(models.Model):
    user     = models.ForeignKey(CustomUser, on_delete=models.CASCADE, related_name='wishlist_items')
    product  = models.ForeignKey(Product, on_delete=models.CASCADE, related_name='wishlisted_by')
    added_at = models.DateTimeField(auto_now_add=True)
    note     = models.CharField(max_length=200, blank=True)

    class Meta:
        unique_together = ('user', 'product')
        ordering        = ['-added_at']

    def __str__(self):
        return f"{self.user.username} → {self.product.name}"







class CompareList(models.Model):
    user       = models.OneToOneField(CustomUser, on_delete=models.CASCADE, related_name='compare_list')
    products   = models.ManyToManyField(Product, blank=True)
    updated_at = models.DateTimeField(auto_now=True)

    def count(self):
        return self.products.count()

    def __str__(self):
        return f"{self.user.username} compare list"






class ProductQuestion(models.Model):
    product    = models.ForeignKey(Product, on_delete=models.CASCADE, related_name='questions')
    user       = models.ForeignKey(CustomUser, on_delete=models.CASCADE, related_name='questions')
    text       = models.TextField()
    is_active  = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"Savol: {self.text[:50]}"


class ProductAnswer(models.Model):
    question        = models.ForeignKey(ProductQuestion, on_delete=models.CASCADE, related_name='answers')
    user            = models.ForeignKey(CustomUser, on_delete=models.CASCADE, related_name='answers')
    text            = models.TextField()
    is_staff_answer = models.BooleanField(default=False)
    created_at      = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['created_at']

    def __str__(self):
        return f"Javob: {self.text[:50]}"







class Coupon(models.Model):
    DISCOUNT_TYPE = [
        ('percent', 'Foiz (%)'),
        ('fixed',   'Belgilangan summa'),
    ]
    code             = models.CharField(max_length=50, unique=True)
    discount_type    = models.CharField(max_length=10, choices=DISCOUNT_TYPE, default='percent')
    discount_value   = models.DecimalField(max_digits=10, decimal_places=2)
    min_order_amount = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    max_uses         = models.PositiveIntegerField(default=100)
    used_count       = models.PositiveIntegerField(default=0)
    is_active        = models.BooleanField(default=True)
    valid_from       = models.DateTimeField(default=timezone.now)
    valid_until      = models.DateTimeField(null=True, blank=True)
    created_at       = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        sym = '%' if self.discount_type == 'percent' else " so'm"
        return f"{self.code} ({self.discount_value}{sym})"

    def is_valid(self):
        now = timezone.now()
        if not self.is_active:
            return False, "Kupon faol emas"
        if self.used_count >= self.max_uses:
            return False, "Kupon limiti tugagan"
        if self.valid_until and now > self.valid_until:
            return False, "Kupon muddati tugagan"
        if now < self.valid_from:
            return False, "Kupon hali faol emas"
        return True, "OK"

    def calculate_discount(self, total):
        valid, _ = self.is_valid()
        if not valid:
            return Decimal('0')
        if self.discount_type == 'percent':
            return round(total * self.discount_value / 100, 2)
        return min(self.discount_value, total)






class RefundRequest(models.Model):
    STATUS_CHOICES = [
        ('pending',   'Kutilmoqda'),
        ('approved',  'Qabul qilindi'),
        ('rejected',  'Rad etildi'),
        ('completed', 'Bajarildi'),
    ]
    order      = models.ForeignKey(Order, on_delete=models.CASCADE, related_name='refund_requests')
    user       = models.ForeignKey(CustomUser, on_delete=models.CASCADE, related_name='refund_requests')
    reason     = models.TextField()
    status     = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    admin_note = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"Refund #{self.id} — Buyurtma #{self.order.id}"






class DeliveryAddress(models.Model):
    user       = models.ForeignKey(CustomUser, on_delete=models.CASCADE, related_name='addresses')
    title      = models.CharField(max_length=100)
    full_name  = models.CharField(max_length=150)
    phone      = models.CharField(max_length=20)
    city       = models.CharField(max_length=100)
    district   = models.CharField(max_length=100, blank=True)
    street     = models.CharField(max_length=200)
    zip_code   = models.CharField(max_length=20, blank=True)
    is_default = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-is_default', '-created_at']

    def save(self, *args, **kwargs):
        if self.is_default:
            DeliveryAddress.objects.filter(user=self.user, is_default=True).update(is_default=False)
        super().save(*args, **kwargs)

    def full_address(self):
        parts = [self.city]
        if self.district:
            parts.append(self.district)
        parts.append(self.street)
        return ', '.join(parts)

    def __str__(self):
        return f"{self.user.username} — {self.title}: {self.city}"









class ActivityLog(models.Model):
    ACTION_TYPES = [
        ('login',           '🔑 Tizimga kirdi'),
        ('logout',          '🚪 Chiqdi'),
        ('register',        "📝 Ro'yxatdan o'tdi"),
        ('order_create',    '🛒 Buyurtma berdi'),
        ('order_cancel',    '❌ Buyurtmani bekor qildi'),
        ('comment',         '💬 Sharh qoldirdi'),
        ('wishlist_add',    "❤️ Wishlistga qo'shdi"),
        ('profile_update',  '👤 Profilni yangiladi'),
        ('password_change', "🔒 Parolni o'zgartirdi"),
        ('refund_request',  "↩️ Qaytarish so'radi"),
        ('transfer',        "💸 Pul o'tkazdi"),
        ('deposit',         "💰 Hisobni to'ldirdi"),
        ('order_paid',      "✅ Buyurtma to'landi"),
        ('pay_failed',      "❌ To'lov amalga oshmadi"),
    ]

    user       = models.ForeignKey(
        CustomUser,
        on_delete=models.CASCADE,
        related_name='activity_logs'
    )
    action     = models.CharField(max_length=30, choices=ACTION_TYPES)
    description= models.TextField(blank=True, default='')
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']
        verbose_name      = 'Faoliyat'
        verbose_name_plural = 'Faoliyatlar'

    def __str__(self):
        return f"{self.user.username} — {self.get_action_display()} — {self.created_at:%d.%m.%Y %H:%M}"
