# views_template.py — Django template-based views (Session auth)
# Bu faylni store/views.py ga qo'shing yoki alohida faylda saqlang

from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth import login, logout, authenticate
from django.contrib.auth.decorators import login_required, user_passes_test
from django.contrib import messages
from django.db.models import Q, Sum, Count
from django.core.paginator import Paginator
from django.views.decorators.http import require_http_methods

from .models import (
    CustomUser, Category, Product, Comment,
    Cart, CartItem, Order, OrderItem, ProductLike, RecentlyViewed
)


def is_admin(user):
    return user.is_staff








def register_view(request):
    if request.user.is_authenticated:
        return redirect('product-list')
    if request.method == 'POST':
        data = request.POST
        if data['password'] != data['password2']:
            messages.error(request, "Parollar mos kelmadi!")
            return render(request, 'auth/register.html')
        if CustomUser.objects.filter(username=data['username']).exists():
            messages.error(request, "Bu username band!")
            return render(request, 'auth/register.html')
        user = CustomUser.objects.create_user(
            username=data['username'],
            email=data.get('email', ''),
            password=data['password'],
            first_name=data.get('first_name', ''),
            last_name=data.get('last_name', ''),
            phone=data.get('phone', ''),
        )
        login(request, user)
        messages.success(request, f"Xush kelibsiz, {user.username}!")
        return redirect('product-list')
    return render(request, 'auth/register.html')


def login_view(request):
    if request.user.is_authenticated:
        return redirect('product-list')
    if request.method == 'POST':
        user = authenticate(
            request,
            username=request.POST['username'],
            password=request.POST['password']
        )
        if user:
            login(request, user)
            next_url = request.GET.get('next', 'product-list')
            return redirect(next_url)
        else:
            messages.error(request, "Username yoki parol noto'g'ri!")
    return render(request, 'auth/login.html')


def logout_view(request):
    if request.method == 'POST':
        logout(request)
    return redirect('login')


@login_required
def profile_view(request):
    if request.method == 'POST':
        user = request.user
        user.first_name = request.POST.get('first_name', '')
        user.last_name  = request.POST.get('last_name', '')
        user.email      = request.POST.get('email', '')
        user.phone      = request.POST.get('phone', '')
        user.bio        = request.POST.get('bio', '')
        if 'avatar' in request.FILES:
            user.avatar = request.FILES['avatar']
        user.save()
        messages.success(request, "Profil yangilandi!")
        return redirect('profile')
    return render(request, 'auth/profile.html')


@login_required
def change_password_view(request):
    if request.method == 'POST':
        user = request.user
        old  = request.POST.get('old_password')
        new1 = request.POST.get('new_password')
        new2 = request.POST.get('new_password2')
        if not user.check_password(old):
            messages.error(request, "Eski parol noto'g'ri!")
        elif new1 != new2:
            messages.error(request, "Yangi parollar mos kelmadi!")
        elif len(new1) < 8:
            messages.error(request, "Parol kamida 8 ta belgi bo'lishi kerak!")
        else:
            user.set_password(new1)
            user.save()
            login(request, user)  # session ni yangilash
            messages.success(request, "Parol muvaffaqiyatli o'zgartirildi!")
            return redirect('profile')
    return render(request, 'auth/change_password.html')









def product_list_view(request):
    qs = Product.objects.filter(is_active=True).select_related('category')
    categories = Category.objects.all()

    search    = request.GET.get('search', '')
    category  = request.GET.get('category', '')
    min_price = request.GET.get('min_price', '')
    max_price = request.GET.get('max_price', '')
    sort      = request.GET.get('sort', '')

    if search:
        qs = qs.filter(Q(name__icontains=search) | Q(description__icontains=search))
    if category:
        qs = qs.filter(category__slug=category)
    if min_price:
        qs = qs.filter(price__gte=min_price)
    if max_price:
        qs = qs.filter(price__lte=max_price)

    sort_map = {
        'price_asc':  'price',
        'price_desc': '-price',
        'newest':     '-created_at',
    }
    qs = qs.order_by(sort_map.get(sort, '-created_at'))

    liked_ids = set()
    if request.user.is_authenticated:
        liked_ids = set(ProductLike.objects.filter(user=request.user).values_list('product_id', flat=True))

    for p in qs:
        p.is_liked = p.pk in liked_ids
        p.likes_count = p.likes.count()
        p.comments_count = p.comments.count()

    paginator = Paginator(qs, 20)
    page = request.GET.get('page', 1)
    products = paginator.get_page(page)

    cart_count = 0
    if request.user.is_authenticated:
        try:
            cart_count = request.user.cart.items.count()
        except: pass

    return render(request, 'products/list.html', {
        'products': products,
        'categories': categories,
        'cart_count': cart_count,
    })


def product_detail_view(request, pk):
    product = get_object_or_404(Product, pk=pk, is_active=True)

    if request.user.is_authenticated:
        RecentlyViewed.objects.update_or_create(
            user=request.user, product=product
        )

    product.is_liked = False
    if request.user.is_authenticated:
        product.is_liked = ProductLike.objects.filter(user=request.user, product=product).exists()
    product.likes_count = product.likes.count()

    related = Product.objects.filter(
        category=product.category, is_active=True
    ).exclude(pk=pk)[:4]

    cart_count = 0
    if request.user.is_authenticated:
        try: cart_count = request.user.cart.items.count()
        except: pass

    return render(request, 'products/detail.html', {
        'product': product,
        'related_products': related,
        'cart_count': cart_count,
    })


@login_required
def product_like_view(request, pk):
    product = get_object_or_404(Product, pk=pk)
    like, created = ProductLike.objects.get_or_create(user=request.user, product=product)
    if not created:
        like.delete()
    return redirect(request.META.get('HTTP_REFERER', 'product-list'))


@login_required
def recently_viewed_view(request):
    items = RecentlyViewed.objects.filter(
        user=request.user
    ).select_related('product').order_by('-viewed_at')[:20]
    return render(request, 'products/recently_viewed.html', {'recently_viewed': items})







@login_required
def comment_create_view(request, product_id):
    product = get_object_or_404(Product, pk=product_id)
    if request.method == 'POST':
        text   = request.POST.get('text', '').strip()
        rating = int(request.POST.get('rating', 5))
        if text:
            Comment.objects.create(
                user=request.user,
                product=product,
                text=text,
                rating=max(1, min(5, rating)),
            )
            messages.success(request, "Sharh qo'shildi!")
    return redirect('product-detail', pk=product_id)


@login_required
def comment_edit_view(request, pk):
    comment = get_object_or_404(Comment, pk=pk)
    if comment.user != request.user and not request.user.is_staff:
        messages.error(request, "Ruxsat yo'q!")
        return redirect('product-list')
    if request.method == 'POST':
        comment.text   = request.POST.get('text', '').strip()
        comment.rating = int(request.POST.get('rating', comment.rating))
        comment.save()
        messages.success(request, "Sharh yangilandi!")
        return redirect('product-detail', pk=comment.product.pk)
    return render(request, 'products/comment_edit.html', {'comment': comment})


@login_required
def comment_delete_view(request, pk):
    comment = get_object_or_404(Comment, pk=pk)
    if comment.user != request.user and not request.user.is_staff:
        messages.error(request, "Ruxsat yo'q!")
        return redirect('product-list')
    product_pk = comment.product.pk
    if request.method == 'POST':
        comment.delete()
        messages.success(request, "Sharh o'chirildi!")
    return redirect('product-detail', pk=product_pk)














def get_or_create_cart(user):
    cart, _ = Cart.objects.get_or_create(user=user)
    return cart


@login_required
def cart_view(request):
    cart = get_or_create_cart(request.user)
    cart_count = cart.items.count()
    return render(request, 'cart/cart.html', {'cart': cart, 'cart_count': cart_count})


@login_required
def cart_add_view(request):
    if request.method == 'POST':
        product_id = request.POST.get('product')
        quantity   = int(request.POST.get('quantity', 1))
        product    = get_object_or_404(Product, pk=product_id, is_active=True)
        cart       = get_or_create_cart(request.user)

        item, created = CartItem.objects.get_or_create(cart=cart, product=product)
        if not created:
            item.quantity += quantity
        else:
            item.quantity = quantity
        item.save()
        messages.success(request, f"'{product.name}' savatga qo'shildi!")
    return redirect(request.META.get('HTTP_REFERER', 'cart'))


@login_required
def cart_item_update_view(request, pk):
    item = get_object_or_404(CartItem, pk=pk, cart__user=request.user)
    if request.method == 'POST':
        quantity = int(request.POST.get('quantity', 1))
        if quantity <= 0:
            item.delete()
        else:
            item.quantity = quantity
            item.save()
    return redirect('cart')


@login_required
def cart_clear_view(request):
    if request.method == 'POST':
        cart = get_or_create_cart(request.user)
        cart.items.all().delete()
        messages.success(request, "Savat tozalandi!")
    return redirect('cart')








@login_required
def order_create_view(request):
    cart = get_or_create_cart(request.user)
    if not cart.items.exists():
        messages.error(request, "Savat bo'sh!")
        return redirect('cart')

    if request.method == 'POST':
        address = request.POST.get('address', '').strip()
        if not address:
            messages.error(request, "Manzil kiritilishi shart!")
            return render(request, 'create.html', {'cart': cart})

        order = Order.objects.create(
            user=request.user,
            address=address,
            total_price=cart.get_total()
        )
        for item in cart.items.select_related('product'):
            OrderItem.objects.create(
                order=order,
                product=item.product,
                product_name=item.product.name,
                price=item.product.price,
                quantity=item.quantity,
            )
            item.product.stock -= item.quantity
            item.product.save()

        cart.items.all().delete()
        messages.success(request, f"Buyurtma #{order.id} muvaffaqiyatli yaratildi!")
        return redirect('order-detail', pk=order.pk)

    return render(request, 'create.html', {'cart': cart})


@login_required
def order_list_view(request):
    orders = Order.objects.filter(user=request.user).prefetch_related('items__product').order_by('-created_at')
    return render(request, 'order_list.html', {'orders': orders})


@login_required
def order_detail_view(request, pk):
    if request.user.is_staff:
        order = get_object_or_404(Order, pk=pk)
    else:
        order = get_object_or_404(Order, pk=pk, user=request.user)
    return render(request, 'order_detail.html', {'order': order})


@login_required
def order_cancel_view(request, pk):
    order = get_object_or_404(Order, pk=pk, user=request.user)
    if request.method == 'POST':
        if order.status in ('pending', 'processing'):
            order.status = 'cancelled'
            order.save()
            messages.success(request, "Buyurtma bekor qilindi!")
        else:
            messages.error(request, "Bu buyurtmani bekor qilib bo'lmaydi!")
    return redirect('order-detail', pk=pk)


@user_passes_test(is_admin)
def admin_orders_view(request):
    orders = Order.objects.all().select_related('user').prefetch_related('items').order_by('-created_at')

    status_filter = request.GET.get('status', '')
    search        = request.GET.get('search', '')

    if status_filter:
        orders = orders.filter(status=status_filter)
    if search:
        orders = orders.filter(
            Q(id__icontains=search) | Q(user__username__icontains=search) | Q(user__first_name__icontains=search)
        )

    # Stats
    all_orders = Order.objects.all()
    stats = {
        'total':      all_orders.count(),
        'pending':    all_orders.filter(status='pending').count(),
        'processing': all_orders.filter(status='processing').count(),
        'shipped':    all_orders.filter(status='shipped').count(),
        'delivered':  all_orders.filter(status='delivered').count(),
        'cancelled':  all_orders.filter(status='cancelled').count(),
        'revenue':    all_orders.filter(status='delivered').aggregate(s=Sum('total_price'))['s'] or 0,
    }

    paginator = Paginator(orders, 20)
    page = request.GET.get('page', 1)
    orders_page = paginator.get_page(page)

    return render(request, 'orders.html', {
        'orders': orders_page,
        'stats': stats,
        'current_status': status_filter,
    })


@user_passes_test(is_admin)
def order_status_update_view(request, pk):
    order = get_object_or_404(Order, pk=pk)
    if request.method == 'POST':
        new_status = request.POST.get('status')
        valid = [s[0] for s in Order.STATUS_CHOICES]
        if new_status in valid:
            order.status = new_status
            order.save()
            messages.success(request, f"Buyurtma #{order.id} statusi yangilandi!")
    return redirect(request.META.get('HTTP_REFERER', 'admin-orders'))




from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required, user_passes_test
from django.contrib import messages
from django.core.mail import send_mail
from django.conf import settings
from django.utils import timezone
from django.db.models import Avg, Q
from django.contrib.auth import login

from .models import Product, Order
from .models import (
    Wishlist, CompareList, ProductQuestion, ProductAnswer,
    Coupon, RefundRequest, DeliveryAddress,
    EmailVerificationToken, ActivityLog
)


def get_client_ip(request):
    x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
    if x_forwarded_for:
        return x_forwarded_for.split(',')[0]
    return request.META.get('REMOTE_ADDR')


def log_activity(user, action, description='', request=None):
    ip = get_client_ip(request) if request else None
    ActivityLog.objects.create(user=user, action=action, description=description, ip_address=ip)


def is_admin(user):
    return user.is_staff


# ════════════════════════════════════════
# 1. WISHLIST
# ════════════════════════════════════════
@login_required
def wishlist_view(request):
    items = Wishlist.objects.filter(user=request.user).select_related('product__category')
    cart_count = 0
    try:
        cart_count = request.user.cart.items.count()
    except:
        pass
    return render(request, 'wishlist.html', {
        'wishlist_items': items,
        'cart_count': cart_count,
    })


@login_required
def wishlist_toggle_view(request, product_id):
    product = get_object_or_404(Product, pk=product_id)
    item, created = Wishlist.objects.get_or_create(user=request.user, product=product)
    if not created:
        item.delete()
        messages.info(request, f"'{product.name}' wishlistdan olib tashlandi.")
    else:
        log_activity(request.user, 'wishlist_add', f"'{product.name}' qo'shildi", request)
        messages.success(request, f"'{product.name}' wishlistga qo'shildi! ❤️")
    return redirect(request.META.get('HTTP_REFERER', 'wishlist'))


@login_required
def wishlist_add_to_cart_view(request, item_id):
    """Wishlistdan to'g'ridan-to'g'ri savatga qo'shish"""
    from .models import Cart, CartItem
    wish_item = get_object_or_404(Wishlist, pk=item_id, user=request.user)
    cart, _ = Cart.objects.get_or_create(user=request.user)
    cart_item, created = CartItem.objects.get_or_create(cart=cart, product=wish_item.product)
    if not created:
        cart_item.quantity += 1
        cart_item.save()
    messages.success(request, f"'{wish_item.product.name}' savatga qo'shildi!")
    return redirect('wishlist')


# ════════════════════════════════════════
# 2. MAHSULOT TAQQOSLASH
# ════════════════════════════════════════
@login_required
def compare_view(request):
    compare_list, _ = CompareList.objects.get_or_create(user=request.user)
    products = compare_list.products.all().select_related('category')

    # Reyting hisoblash
    for p in products:
        p.avg_rating = p.comments.aggregate(avg=Avg('rating'))['avg'] or 0
        p.review_count = p.comments.count()

    return render(request, 'compare.html', {
        'products': products,
        'can_add_more': products.count() < 3,
    })


@login_required
def compare_add_view(request, product_id):
    product = get_object_or_404(Product, pk=product_id)
    compare_list, _ = CompareList.objects.get_or_create(user=request.user)
    if compare_list.products.count() >= 3:
        messages.warning(request, "Taqqoslash ro'yxatiga maksimum 3 ta mahsulot qo'shish mumkin!")
    elif product in compare_list.products.all():
        messages.info(request, "Bu mahsulot allaqachon taqqoslash ro'yxatida!")
    else:
        compare_list.products.add(product)
        messages.success(request, f"'{product.name}' taqqoslashga qo'shildi!")
    return redirect(request.META.get('HTTP_REFERER', 'compare'))


@login_required
def compare_remove_view(request, product_id):
    compare_list, _ = CompareList.objects.get_or_create(user=request.user)
    product = get_object_or_404(Product, pk=product_id)
    compare_list.products.remove(product)
    messages.info(request, f"'{product.name}' taqqoslashdan olib tashlandi.")
    return redirect('compare')


@login_required
def compare_clear_view(request):
    compare_list, _ = CompareList.objects.get_or_create(user=request.user)
    compare_list.products.clear()
    messages.success(request, "Taqqoslash ro'yxati tozalandi!")
    return redirect('compare')


# ════════════════════════════════════════
# 3. SAVOL/JAVOB (Q&A)
# ════════════════════════════════════════
@login_required
def question_create_view(request, product_id):
    product = get_object_or_404(Product, pk=product_id)
    if request.method == 'POST':
        text = request.POST.get('text', '').strip()
        if text:
            ProductQuestion.objects.create(
                product=product,
                user=request.user,
                text=text,
            )
            messages.success(request, "Savolingiz qabul qilindi! Tez orada javob beramiz.")
        else:
            messages.error(request, "Savol matni bo'sh bo'lishi mumkin emas!")
    return redirect('product-detail', pk=product_id)


@login_required
def answer_create_view(request, question_id):
    question = get_object_or_404(ProductQuestion, pk=question_id)
    if request.method == 'POST':
        text = request.POST.get('text', '').strip()
        if text:
            ProductAnswer.objects.create(
                question=question,
                user=request.user,
                text=text,
                is_staff_answer=request.user.is_staff,
            )
            messages.success(request, "Javobingiz qo'shildi!")
    return redirect('product-detail', pk=question.product.pk)


@login_required
def question_delete_view(request, pk):
    question = get_object_or_404(ProductQuestion, pk=pk)
    if question.user != request.user and not request.user.is_staff:
        messages.error(request, "Ruxsat yo'q!")
        return redirect('product-list')
    product_pk = question.product.pk
    if request.method == 'POST':
        question.delete()
        messages.success(request, "Savol o'chirildi!")
    return redirect('product-detail', pk=product_pk)


# ════════════════════════════════════════
# 4. KUPON / PROMO KOD
# ════════════════════════════════════════
@login_required
def apply_coupon_view(request):
    """AJAX yoki form orqali kupon tekshirish"""
    if request.method == 'POST':
        code = request.POST.get('coupon_code', '').strip().upper()
        try:
            coupon = Coupon.objects.get(code=code)
            valid, msg = coupon.is_valid()
            if valid:
                from .models import Cart
                try:
                    cart = request.user.cart
                    total = cart.get_total()
                    if total < coupon.min_order_amount:
                        messages.error(request, f"Kupon uchun minimal buyurtma: {coupon.min_order_amount:,.0f} so'm")
                    else:
                        discount = coupon.calculate_discount(total)
                        request.session['coupon_code'] = code
                        request.session['coupon_discount'] = float(discount)
                        messages.success(request, f"Kupon qo'llanildi! Chegirma: {discount:,.0f} so'm 🎉")
                except:
                    messages.error(request, "Savat topilmadi!")
            else:
                messages.error(request, f"Kupon xato: {msg}")
        except Coupon.DoesNotExist:
            messages.error(request, "Bunday kupon mavjud emas!")
    return redirect(request.META.get('HTTP_REFERER', 'cart'))


@login_required
def remove_coupon_view(request):
    request.session.pop('coupon_code', None)
    request.session.pop('coupon_discount', None)
    messages.info(request, "Kupon olib tashlandi.")
    return redirect('cart')


# ════════════════════════════════════════
# 5. BUYURTMA QAYTARISH (REFUND)
# ════════════════════════════════════════
@login_required
def refund_request_view(request, order_id):
    order = get_object_or_404(Order, pk=order_id, user=request.user)

    # Faqat delivered holat uchun
    if order.status != 'delivered':
        messages.error(request, "Faqat yetkazib berilgan buyurtmalarni qaytarish mumkin!")
        return redirect('order-detail', pk=order_id)

    # Allaqachon so'rov bor mi?
    if RefundRequest.objects.filter(order=order, status__in=['pending', 'approved']).exists():
        messages.warning(request, "Bu buyurtma uchun qaytarish so'rovi allaqachon mavjud!")
        return redirect('order-detail', pk=order_id)

    if request.method == 'POST':
        reason = request.POST.get('reason', '').strip()
        if not reason:
            messages.error(request, "Sabab kiritilishi shart!")
            return render(request, 'refund_request.html', {'order': order})

        refund = RefundRequest.objects.create(
            order=order,
            user=request.user,
            reason=reason,
        )
        log_activity(request.user, 'refund_request', f"Buyurtma #{order.id}", request)
        messages.success(request, f"Qaytarish so'rovi #{refund.id} yuborildi. Adminlar ko'rib chiqadi.")
        return redirect('order-detail', pk=order_id)

    return render(request, 'refund_request.html', {'order': order})


@user_passes_test(is_admin)
def admin_refunds_view(request):
    refunds = RefundRequest.objects.all().select_related('order', 'user').order_by('-created_at')
    status_filter = request.GET.get('status', '')
    if status_filter:
        refunds = refunds.filter(status=status_filter)
    return render(request, 'admin_refunds.html', {
        'refunds': refunds,
        'current_status': status_filter,
    })


@user_passes_test(is_admin)
def admin_refund_update_view(request, pk):
    refund = get_object_or_404(RefundRequest, pk=pk)
    if request.method == 'POST':
        new_status = request.POST.get('status')
        admin_note = request.POST.get('admin_note', '')
        valid_statuses = ['pending', 'approved', 'rejected', 'completed']
        if new_status in valid_statuses:
            refund.status = new_status
            refund.admin_note = admin_note
            refund.save()
            messages.success(request, f"Refund #{refund.id} statusi yangilandi!")
    return redirect('admin-refunds')


# ════════════════════════════════════════
# 6. YETKAZIB BERISH MANZILLARI
# ════════════════════════════════════════
@login_required
def address_list_view(request):
    addresses = DeliveryAddress.objects.filter(user=request.user)
    return render(request, 'address_list.html', {'addresses': addresses})


@login_required
def address_create_view(request):
    if request.method == 'POST':
        addr = DeliveryAddress.objects.create(
            user=request.user,
            title=request.POST.get('title', 'Manzil'),
            full_name=request.POST.get('full_name', ''),
            phone=request.POST.get('phone', ''),
            city=request.POST.get('city', ''),
            district=request.POST.get('district', ''),
            street=request.POST.get('street', ''),
            zip_code=request.POST.get('zip_code', ''),
            is_default=request.POST.get('is_default') == 'on',
        )
        messages.success(request, f"'{addr.title}' manzili qo'shildi!")
        next_url = request.POST.get('next', 'address-list')
        return redirect(next_url)
    return render(request, 'address_form.html', {'action': 'Qo\'shish'})


@login_required
def address_edit_view(request, pk):
    addr = get_object_or_404(DeliveryAddress, pk=pk, user=request.user)
    if request.method == 'POST':
        addr.title      = request.POST.get('title', addr.title)
        addr.full_name  = request.POST.get('full_name', addr.full_name)
        addr.phone      = request.POST.get('phone', addr.phone)
        addr.city       = request.POST.get('city', addr.city)
        addr.district   = request.POST.get('district', addr.district)
        addr.street     = request.POST.get('street', addr.street)
        addr.zip_code   = request.POST.get('zip_code', addr.zip_code)
        addr.is_default = request.POST.get('is_default') == 'on'
        addr.save()
        messages.success(request, "Manzil yangilandi!")
        return redirect('address-list')
    return render(request, 'address_form.html', {'action': 'Tahrirlash', 'address': addr})


@login_required
def address_delete_view(request, pk):
    addr = get_object_or_404(DeliveryAddress, pk=pk, user=request.user)
    if request.method == 'POST':
        addr.delete()
        messages.success(request, "Manzil o'chirildi!")
    return redirect('address-list')


@login_required
def address_set_default_view(request, pk):
    addr = get_object_or_404(DeliveryAddress, pk=pk, user=request.user)
    DeliveryAddress.objects.filter(user=request.user, is_default=True).update(is_default=False)
    addr.is_default = True
    addr.save()
    messages.success(request, f"'{addr.title}' asosiy manzil qilib belgilandi!")
    return redirect('address-list')


# ════════════════════════════════════════
# 7. EMAIL TASDIQLASH
# ════════════════════════════════════════
def send_verification_email(user, request):
    token, _ = EmailVerificationToken.objects.get_or_create(user=user)
    verify_url = request.build_absolute_uri(f'/verify-email/{token.token}/')
    send_mail(
        subject='Email manzilingizni tasdiqlang',
        message=f"""
Assalomu alaykum, {user.first_name or user.username}!

Email manzilingizni tasdiqlash uchun quyidagi havolani bosing:
{verify_url}

Havola 24 soat amal qiladi.

Agar siz ro'yxatdan o'tmagan bo'lsangiz, bu xatni e'tiborsiz qoldiring.
        """,
        from_email=settings.DEFAULT_FROM_EMAIL,
        recipient_list=[user.email],
        fail_silently=False,
    )


def verify_email_view(request, token):
    try:
        token_obj = EmailVerificationToken.objects.get(token=token)
        if token_obj.is_expired():
            messages.error(request, "Tasdiqlash havolasi muddati tugagan! Qayta yuborish uchun kiriting.")
            return redirect('resend-verification')
        user = token_obj.user
        user.is_email_verified = True  # CustomUser modelingizga bu fieldni qo'shing
        user.save()
        token_obj.delete()
        messages.success(request, "Email muvaffaqiyatli tasdiqlandi! ✅")
        login(request, user)
        return redirect('product-list')
    except EmailVerificationToken.DoesNotExist:
        messages.error(request, "Noto'g'ri yoki eskirgan havola!")
        return redirect('product-list')


@login_required
def resend_verification_view(request):
    user = request.user
    if getattr(user, 'is_email_verified', False):
        messages.info(request, "Email allaqachon tasdiqlangan!")
        return redirect('profile')
    if not user.email:
        messages.error(request, "Profilingizda email manzil yo'q!")
        return redirect('profile')
    try:
        send_verification_email(user, request)
        messages.success(request, f"Tasdiqlash xati {user.email} ga yuborildi!")
    except Exception as e:
        messages.error(request, f"Xat yuborishda xato: {e}")
    return redirect('profile')


# ════════════════════════════════════════
# 8. FAOLLIK TARIXI
# ════════════════════════════════════════
@login_required
def activity_log_view(request):
    logs = ActivityLog.objects.filter(user=request.user)
    action_filter = request.GET.get('action', '')
    if action_filter:
        logs = logs.filter(action=action_filter)
    action_choices = ActivityLog.ACTION_TYPES
    return render(request, 'auth/activity_log.html', {
        'logs': logs[:50],
        'action_choices': action_choices,
        'current_action': action_filter,
    })