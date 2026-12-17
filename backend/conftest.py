import pytest
from rest_framework.test import APIClient

from accounts.tests.factories import PASSWORD, StaffUserFactory, UserFactory  # noqa: F401


@pytest.fixture
def api_client():
    return APIClient()


@pytest.fixture
def user(db):
    return UserFactory()


@pytest.fixture
def other_user(db):
    return UserFactory()


@pytest.fixture
def staff_user(db):
    return StaffUserFactory()
