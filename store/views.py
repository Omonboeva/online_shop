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