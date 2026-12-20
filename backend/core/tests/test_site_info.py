from django.test import override_settings


@override_settings(CONTACT_EMAIL="admin@example.com")
def test_site_info_is_readable_without_login(client):
    response = client.get("/api/v1/site/")

    assert response.status_code == 200
    assert response.json() == {"contact_email": "admin@example.com"}
