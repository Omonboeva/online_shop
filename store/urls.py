from django.urls import path
from . import views

urlpatterns = [
    path('',             views.product_list_view,  name='product-list'),
    path('register/',    views.register_view,       name='register'),
    path('login/',       views.login_view,          name='login'),
    path('logout/',      views.logout_view,         name='logout'),
    path('profile/',     views.profile_view,        name='profile'),
    path('profile/change-password/', views.change_password_view, name='change-password'),

    path('products/',                   views.product_list_view,    name='product-list'),
    path('products/<int:pk>/',          views.product_detail_view,  name='product-detail'),
    path('products/<int:pk>/like/',     views.product_like_view,    name='product-like'),
    path('products/recently-viewed/',   views.recently_viewed_view, name='recently-viewed'),

    path('products/<int:product_id>/comment/add/', views.comment_create_view, name='comment-list'),
    path('comments/<int:pk>/edit/',                views.comment_edit_view,   name='comment-detail'),
    path('comments/<int:pk>/delete/',              views.comment_delete_view, name='comment-delete'),

    path('cart/',                views.cart_view,             name='cart'),
    path('cart/add/',            views.cart_add_view,         name='cart-add'),
    path('cart/items/<int:pk>/', views.cart_item_update_view, name='cart-item'),
    path('cart/clear/',          views.cart_clear_view,       name='cart-clear'),

    path('orders/',                  views.order_list_view,   name='order-list'),
    path('orders/create/',           views.order_create_view, name='order-create'),
    path('orders/<int:pk>/',         views.order_detail_view, name='order-detail'),
    path('orders/<int:pk>/cancel/',  views.order_cancel_view, name='order-cancel'),

    path('admin-panel/orders/',                    views.admin_orders_view,        name='admin-orders'),
    path('admin-panel/orders/<int:pk>/status/',    views.order_status_update_view, name='order-status'),
]