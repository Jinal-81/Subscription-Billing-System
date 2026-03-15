import stripe
from django.conf import settings
from rest_framework import generics, status
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated, AllowAny
from .models import Plan, Subscription, BillingHistory
from .serializers import PlanSerializer, SubscriptionSerializer, BillingHistorySerializer

stripe.api_key = settings.STRIPE_SECRET_KEY

class PlanListView(generics.ListAPIView):
    queryset = Plan.objects.all()
    serializer_class = PlanSerializer
    permission_classes = (AllowAny,)

class SubscriptionDetailView(generics.RetrieveAPIView):
    serializer_class = SubscriptionSerializer
    permission_classes = (IsAuthenticated,)

    def get_object(self):
        obj, created = Subscription.objects.get_or_create(user=self.request.user)
        return obj

class CreateCheckoutSessionView(APIView):
    permission_classes = (IsAuthenticated,)

    def post(self, request, *args, **kwargs):
        plan_id = request.data.get('plan_id')
        try:
            plan = Plan.objects.get(id=plan_id)
        except Plan.DoesNotExist:
            return Response({'error': 'Invalid plan ID'}, status=status.HTTP_400_BAD_REQUEST)
        
        subscription, created = Subscription.objects.get_or_create(user=request.user)
        
        # Determine stripe customer
        customer_id = subscription.stripe_customer_id
        if not customer_id:
            customer = stripe.Customer.create(
                email=request.user.email,
                metadata={'user_id': request.user.id}
            )
            customer_id = customer['id']
            subscription.stripe_customer_id = customer_id
            subscription.save()

        try:
            checkout_session = stripe.checkout.Session.create(
                customer=customer_id,
                payment_method_types=['card'],
                line_items=[
                    {
                        'price': plan.stripe_price_id,
                        'quantity': 1,
                    },
                ],
                mode='subscription',
                success_url='http://localhost:8000/success?session_id={CHECKOUT_SESSION_ID}',
                cancel_url='http://localhost:8000/cancel',
                metadata={'plan_id': plan.id, 'user_id': request.user.id}
            )
            return Response({'checkout_url': checkout_session.url})
        except Exception as e:
            return Response({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

class CancelSubscriptionView(APIView):
    permission_classes = (IsAuthenticated,)

    def post(self, request):
        try:
            subscription = Subscription.objects.get(user=request.user)
            if subscription.stripe_subscription_id:
                stripe.Subscription.modify(
                    subscription.stripe_subscription_id,
                    cancel_at_period_end=True
                )
                subscription.cancel_at_period_end = True
                subscription.save()
                return Response({'status': 'Subscription set to cancel at period end.'})
            return Response({'error': 'No active Stripe subscription'}, status=400)
        except Exception as e:
            return Response({'error': str(e)}, status=500)

class UpgradeDowngradePlanView(APIView):
    permission_classes = (IsAuthenticated,)

    def post(self, request):
        new_plan_id = request.data.get('plan_id')
        try:
            new_plan = Plan.objects.get(id=new_plan_id)
            subscription = Subscription.objects.get(user=request.user)

            if not subscription.stripe_subscription_id:
                return Response({'error': 'No active Stripe subscription to upgrade/downgrade'}, status=status.HTTP_400_BAD_REQUEST)

            stripe_sub = stripe.Subscription.retrieve(subscription.stripe_subscription_id)
            
            stripe.Subscription.modify(
                subscription.stripe_subscription_id,
                items=[{
                    'id': stripe_sub['items']['data'][0].id,
                    'price': new_plan.stripe_price_id,
                }],
                proration_behavior='always_invoice',
            )

            subscription.plan = new_plan
            subscription.save()
            return Response({'status': 'Subscription updated successfully.', 'new_plan': new_plan.name})
            
        except Exception as e:
            return Response({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

class BillingHistoryListView(generics.ListAPIView):
    serializer_class = BillingHistorySerializer
    permission_classes = (IsAuthenticated,)

    def get_queryset(self):
        return BillingHistory.objects.filter(user=self.request.user).order_by('-created_at')
