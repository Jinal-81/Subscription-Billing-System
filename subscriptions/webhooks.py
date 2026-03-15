import json
import stripe
from django.conf import settings
from django.http import HttpResponse
from django.views.decorators.csrf import csrf_exempt
from .models import Subscription, Plan, BillingHistory
from .tasks import send_payment_failed_email, send_subscription_canceled_email
from django.contrib.auth import get_user_model
import datetime

User = get_user_model()
stripe.api_key = settings.STRIPE_SECRET_KEY

@csrf_exempt
def stripe_webhook(request):
    payload = request.body
    sig_header = request.META.get('HTTP_STRIPE_SIGNATURE')
    event = None

    try:
        event = stripe.Webhook.construct_event(
            payload, sig_header, settings.STRIPE_WEBHOOK_SECRET
        )
    except ValueError as e:
        return HttpResponse(status=400)
    except stripe.error.SignatureVerificationError as e:
        return HttpResponse(status=400)

    # Handle the event
    if event['type'] == 'checkout.session.completed':
        session = event['data']['object']
        handle_checkout_session(session)
    elif event['type'] == 'invoice.payment_succeeded':
        invoice = event['data']['object']
        handle_invoice_payment_succeeded(invoice)
    elif event['type'] == 'invoice.payment_failed':
        invoice = event['data']['object']
        handle_invoice_payment_failed(invoice)
    elif event['type'] == 'customer.subscription.deleted':
        subscription = event['data']['object']
        handle_subscription_deleted(subscription)
    elif event['type'] == 'customer.subscription.updated':
        subscription = event['data']['object']
        handle_subscription_updated(subscription)

    return HttpResponse(status=200)

def handle_checkout_session(session):
    client_reference_id = session.get('client_reference_id')
    metadata = session.get('metadata', {})
    user_id = metadata.get('user_id')
    plan_id = metadata.get('plan_id')
    
    if user_id and plan_id:
        try:
            user = User.objects.get(id=user_id)
            plan = Plan.objects.get(id=plan_id)
            subscription = Subscription.objects.get(user=user)
            subscription.stripe_subscription_id = session.get('subscription')
            subscription.plan = plan
            subscription.status = 'active'
            subscription.save()
        except:
            pass

def handle_invoice_payment_succeeded(invoice):
    customer_id = invoice.get('customer')
    try:
        sub = Subscription.objects.get(stripe_customer_id=customer_id)
        sub.status = 'active'
        sub.save()

        BillingHistory.objects.create(
            user=sub.user,
            stripe_invoice_id=invoice.get('id'),
            amount_paid=invoice.get('amount_paid') / 100.0,
            currency=invoice.get('currency'),
            status='paid',
            invoice_pdf=invoice.get('hosted_invoice_url')
        )
    except Subscription.DoesNotExist:
        pass

def handle_invoice_payment_failed(invoice):
    customer_id = invoice.get('customer')
    try:
        sub = Subscription.objects.get(stripe_customer_id=customer_id)
        sub.status = 'past_due'
        sub.save()

        BillingHistory.objects.create(
            user=sub.user,
            stripe_invoice_id=invoice.get('id'),
            amount_paid=invoice.get('amount_due') / 100.0,
            currency=invoice.get('currency'),
            status='failed',
            invoice_pdf=invoice.get('hosted_invoice_url')
        )
        send_payment_failed_email.delay(sub.user.email, invoice.get('id'))
    except Subscription.DoesNotExist:
        pass

def handle_subscription_deleted(stripe_sub):
    try:
        sub = Subscription.objects.get(stripe_subscription_id=stripe_sub.get('id'))
        sub.status = 'canceled'
        sub.save()
        send_subscription_canceled_email.delay(sub.user.email)
    except Subscription.DoesNotExist:
        pass

def handle_subscription_updated(stripe_sub):
    try:
        sub = Subscription.objects.get(stripe_subscription_id=stripe_sub.get('id'))
        sub.status = stripe_sub.get('status')
        sub.current_period_end = datetime.datetime.fromtimestamp(stripe_sub.get('current_period_end'), tz=datetime.timezone.utc)
        sub.cancel_at_period_end = stripe_sub.get('cancel_at_period_end')
        sub.save()
    except Subscription.DoesNotExist:
        pass
