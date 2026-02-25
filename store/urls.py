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

    path('admin-panel/orders/',                 views.admin_orders_view,        name='admin-orders'),
    path('admin-panel/orders/<int:pk>/status/', views.order_status_update_view, name='order-status'),

    # ── Wishlist ──────────────────────────────────────────
    path('wishlist/',                          views.wishlist_view,            name='wishlist'),
    path('wishlist/toggle/<int:product_id>/',  views.wishlist_toggle_view,     name='wishlist-toggle'),
    path('wishlist/to-cart/<int:item_id>/',    views.wishlist_add_to_cart_view,name='wishlist-to-cart'),

    # ── Taqqoslash ────────────────────────────────────────
    path('compare/',                           views.compare_view,             name='compare'),
    path('compare/add/<int:product_id>/',      views.compare_add_view,         name='compare-add'),
    path('compare/remove/<int:product_id>/',   views.compare_remove_view,      name='compare-remove'),
    path('compare/clear/',                     views.compare_clear_view,       name='compare-clear'),

    # ── Q&A ───────────────────────────────────────────────
    path('products/<int:product_id>/ask/',      views.question_create_view,  name='question-create'),
    path('questions/<int:question_id>/answer/', views.answer_create_view,    name='answer-create'),
    path('questions/<int:pk>/delete/',          views.question_delete_view,  name='question-delete'),

    # ── Kupon ─────────────────────────────────────────────
    path('coupon/apply/',  views.apply_coupon_view, name='coupon-apply'),
    path('coupon/remove/', views.remove_coupon_view, name='coupon-remove'),

    # ── Refund ────────────────────────────────────────────
    path('orders/<int:order_id>/refund/',            views.refund_request_view,      name='refund-request'),
    path('admin-panel/refunds/',                     views.admin_refunds_view,       name='admin-refunds'),       # ✅ admin/ emas!
    path('admin-panel/refunds/<int:pk>/update/',     views.admin_refund_update_view, name='admin-refund-update'), # ✅ admin/ emas!

    # ── Manzillar ─────────────────────────────────────────
    path('addresses/',                   views.address_list_view,        name='address-list'),
    path('addresses/add/',               views.address_create_view,      name='address-create'),
    path('addresses/<int:pk>/edit/',     views.address_edit_view,        name='address-edit'),
    path('addresses/<int:pk>/delete/',   views.address_delete_view,      name='address-delete'),
    path('addresses/<int:pk>/default/',  views.address_set_default_view, name='address-default'),

    # ── Email tasdiqlash ──────────────────────────────────
    path('verify-email/<uuid:token>/', views.verify_email_view,        name='verify-email'),
    path('resend-verification/',       views.resend_verification_view, name='resend-verification'),

    # ── Faollik tarixi ────────────────────────────────────
    path('activity/', views.activity_log_view, name='activity-log'),
]