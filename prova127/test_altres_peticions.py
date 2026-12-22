import pytest
from django.conf import settings

from apps.accounts.security import AREA_PERSONAL


@pytest.mark.parametrize("path", ["/service-worker.js", "/favicon.ico", "/manifest.json", "/static/manifest.json"])
def test_no_esborra_la_galeta(client, personal_account, login_as, path):
    login_as(personal_account, AREA_PERSONAL)
    client.session.flush()
    response = client.get(path)
    print(path, response.status_code, dict(response.cookies))
    assert settings.SESSION_COOKIE_NAME not in response.cookies
