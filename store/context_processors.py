from .models import RefundRequest


def navbar_context(request):
    pending_refunds_count = 0

    if request.user.is_authenticated:
        role = getattr(request.user, 'role', None)

        if request.user.is_staff or role == 'admin':
            pending_refunds_count = RefundRequest.objects.filter(
                status='pending'
            ).count()

        elif role == 'seller':
            pending_refunds_count = RefundRequest.objects.filter(
                status='pending',
                order__items__product__seller=request.user
            ).distinct().count()

    return {
        'pending_refunds_count': pending_refunds_count,
    }
