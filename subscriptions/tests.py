import pytest
from django.urls import reverse
from rest_framework.test import APIClient
from django.contrib.auth import get_user_model
from subscriptions.models import Plan, Subscription

User = get_user_model()

@pytest.fixture
def api_client():
    return APIClient()

@pytest.fixture
def user():
    return User.objects.create_user(username='testuser', email='test@example.com', password='password123')

@pytest.fixture
def auth_client(api_client, user):
    api_client.force_authenticate(user=user)
    return api_client

@pytest.fixture
def plan():
    return Plan.objects.create(
        name="Pro Plan", 
        price="15.00", 
        interval="month", 
        stripe_price_id="price_123"
    )

@pytest.mark.django_db
def test_plan_list(api_client, plan):
    url = reverse('plan-list')
    response = api_client.get(url)
    assert response.status_code == 200
    assert len(response.data) == 1
    assert response.data[0]['name'] == 'Pro Plan'

@pytest.mark.django_db
def test_subscription_detail_unauthorized(api_client):
    url = reverse('subscription-detail')
    response = api_client.get(url)
    assert response.status_code == 401

@pytest.mark.django_db
def test_subscription_detail_authorized(auth_client, user):
    url = reverse('subscription-detail')
    response = auth_client.get(url)
    assert response.status_code == 200
    assert response.data['user'] == user.id

@pytest.mark.django_db
def test_checkout_missing_plan_id(auth_client):
    url = reverse('checkout')
    response = auth_client.post(url, {})
    assert response.status_code == 400
    assert 'error' in response.data

@pytest.mark.django_db
def test_cancel_subscription_no_stripe_sub(auth_client, user):
    url = reverse('cancel-subscription')
    Subscription.objects.create(user=user)
    response = auth_client.post(url)
    assert response.status_code == 400
    assert 'No active Stripe subscription' in response.data['error']
