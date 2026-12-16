"""«Les meves factures» diu on és el rebut de la quota i quins pagaments tenen factura (T-DX-229;
auditoria de disseny P-989, opció A), amb un text que es pot editar: l'ajust
`members.invoices_receipt_notice`. No canvia res de la facturació. Només dades inventades."""

from django.urls import reverse

from apps.core.models import Setting
from apps.members import settings as values

from .test_member_requests import marta, personal_client  # noqa: F401 (fixture)


def test_my_invoices_say_where_the_fee_receipt_is_with_a_configurable_text(marta):  # noqa: F811
    client = personal_client(marta[1])
    page = client.get(reverse("invoicing:my_invoices")).content.decode()
    assert "Les meves quotes" in page  # el valor inicial diu on és el rebut
    Setting.objects.filter(key=values.INVOICES_RECEIPT_NOTICE).update(
        initial_value="Text de prova del rebut."
    )
    page = client.get(reverse("invoicing:my_invoices")).content.decode()
    assert "Text de prova del rebut." in page
