"""P-992 (decisió 117; auditoria del disseny, F14 i P1-2a): cada ajust desat té nom i permís
d'edició al catàleg, i les opcions d'un ajust de llista tenen el nom en català com a dada."""

import pytest
from django.core.exceptions import ValidationError
from django.urls import reverse

from apps.core import business_settings as service
from apps.core import permissions, texts
from apps.core.models import Role, RolePermission, Setting
from apps.core.tests.test_guest_links import admin_client

pytestmark = pytest.mark.django_db
R = Role.Code
SWITCH = "payments.card_unconfirmed_review_enabled"
MINUTES = "payments.card_unconfirmed_minutes"
MODE = "activities.default_requirements_mode"


def test_every_saved_setting_has_its_edit_permission_in_the_catalog():
    """Els textos editables (T-M00-08) tenen el nom a `texts` i els edita qui té «Sí» a l'àrea."""
    missing = [
        setting.key
        for setting in Setting.objects.all()
        if service.permission_code(setting.key) not in permissions.CATALOG
        and not texts.is_editable(setting)
    ]
    assert missing == []


def test_the_new_entries_add_no_cell_so_only_the_whole_section_edits_them():
    """P-992 A: «assignada només a qui ja té "Sí" a tot l'apartat»; la matriu no canvia."""
    new = ["activities.environment_photos_enabled", "website.youtube_enabled",
           "website.client_exception_enabled", "website.join_emails_enabled"]  # fmt: skip
    for key in new:
        perm = permissions.CATALOG[service.permission_code(key)]
        assert not perm.initial and not perm.protected
        assert perm.requires == (service.section_code(key.split(".")[0]),)
        assert not RolePermission.objects.filter(permission_code=perm.code).exists()


def test_every_choice_setting_names_each_option_in_catalan():
    for setting in Setting.objects.filter(value_type=Setting.ValueType.CHOICE):
        labels = service.choice_labels(setting)
        assert all(isinstance(choice, list) for choice in setting.choices), setting.key
        assert all(label and label != code for code, label in labels.items())
        assert setting.initial_value in labels


def test_p_982_the_two_card_settings_and_who_edits_them(make_admin):
    switch = Setting.objects.get(key=SWITCH)
    minutes = Setting.objects.get(key=MINUTES)
    assert (switch.module, switch.value_type) == ("payments", "boolean")
    assert switch.initial_value is False  # l'interruptor, apagat (D2)
    assert (minutes.value_type, minutes.initial_value, minutes.min_value, minutes.max_value) == (
        "integer", 30, 5, 1440,
    )  # fmt: skip
    for setting in (switch, minutes):
        for role in (R.TREASURER, R.ADMINISTRATOR):
            assert service.can_edit(make_admin(role), setting)
        assert not service.can_edit(make_admin(R.PRESIDENT), setting)
    with pytest.raises(ValidationError):
        service.change(MINUTES, 4, make_admin(R.TREASURER))


def test_the_list_has_names_and_no_keys_and_the_key_is_in_technical_details(make_admin):
    client = admin_client(make_admin(R.ADMINISTRATOR))
    html = client.get(reverse("administration:settings_section", args=["activities"])).content
    html = html.decode()
    assert "Fotos de les sortides de medi ambient" in html
    assert ">activities." not in html and "clau-partible" not in html  # la clau, només a l'URL
    assert "<strong>Avís</strong>" in html and "Bloqueig" in html and ">warn<" not in html
    assert "VC-" not in html
    detail = reverse("administration:setting_detail", args=["activities", MODE])
    page = client.get(detail).content.decode()
    technical = page.index('<details class="alternatives">')
    assert page.index("Detalls tècnics") > technical
    assert page.index(MODE) > technical  # la clau només dins del plegable


def test_a_choice_is_offered_and_saved_by_its_code_with_its_catalan_name(make_admin):
    manager = make_admin(R.COURSES_MANAGER)
    detail = reverse("administration:setting_detail", args=["activities", MODE])
    client = admin_client(manager)
    assert '<option value="block">Bloqueig</option>' in client.get(detail).content.decode()
    assert client.post(detail, {"value": "block", "note": ""}).status_code == 302
    assert service.get(MODE) == "block"
    assert service.display_value(Setting.objects.get(key=MODE), "block") == "Bloqueig"


def test_p_988_a_cancellation_text_per_activity_kind_with_one_permission():
    rows = Setting.objects.filter(key__startswith="activities.cancellation_text.").order_by("key")
    from apps.activities.models import Activity  # un tipus nou necessita el seu text

    assert [s.key.rsplit(".", 1)[1] for s in rows] == sorted(Activity.Kind.values)
    for setting in rows:
        assert (setting.module, setting.value_type, setting.initial_value) == (
            "activities", "text", "",
        )  # fmt: skip
        assert setting.max_length == 500
        assert service.permission_code(setting.key) == "settings.edit.activities.cancellation_text"
    perm = permissions.CATALOG["settings.edit.activities.cancellation_text"]
    assert perm.description == "Política de cancel·lació" and not perm.initial
    assert not RolePermission.objects.filter(permission_code=perm.code).exists()


def test_p_988_the_row_says_the_kind_and_an_empty_text_is_valid(make_admin):
    client = admin_client(make_admin(R.ADMINISTRATOR))
    html = client.get(reverse("administration:settings_section", args=["activities"])).content
    assert "Política de cancel·lació: Sortida" in html.decode()
    service.validate_value(Setting.objects.get(key="activities.cancellation_text.course"), "")
