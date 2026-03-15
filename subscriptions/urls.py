from django.urls import path
from .views import (
    PlanListView, 
    SubscriptionDetailView, 
    CreateCheckoutSessionView,
    CancelSubscriptionView,
    UpgradeDowngradePlanView,
    BillingHistoryListView
)
from .webhooks import stripe_webhook

urlpatterns = [
    path('plans/', PlanListView.as_view(), name='plan-list'),
    path('me/', SubscriptionDetailView.as_view(), name='subscription-detail'),
    path('checkout/', CreateCheckoutSessionView.as_view(), name='checkout'),
    path('cancel/', CancelSubscriptionView.as_view(), name='cancel-subscription'),
    path('upgrade-downgrade/', UpgradeDowngradePlanView.as_view(), name='upgrade-downgrade'),
    path('history/', BillingHistoryListView.as_view(), name='billing-history'),
    path('webhook/', stripe_webhook, name='stripe-webhook'),
]
