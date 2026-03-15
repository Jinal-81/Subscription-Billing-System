from celery import shared_task
from django.core.mail import send_mail
from django.conf import settings

@shared_task
def send_payment_failed_email(user_email, invoice_id):
    subject = 'Payment Failed for Your Subscription'
    message = f'Your recent payment for invoice {invoice_id} failed. Please update your payment method to avoid cancellation.'
    from_email = getattr(settings, 'DEFAULT_FROM_EMAIL', 'noreply@saas.com')
    
    send_mail(
        subject,
        message,
        from_email,
        [user_email],
        fail_silently=False,
    )
    return True

@shared_task
def send_subscription_canceled_email(user_email):
    subject = 'Your Subscription has been Canceled'
    message = f'Your subscription has been canceled. We are sorry to see you go.'
    from_email = getattr(settings, 'DEFAULT_FROM_EMAIL', 'noreply@saas.com')
    
    send_mail(
        subject,
        message,
        from_email,
        [user_email],
        fail_silently=False,
    )
    return True
