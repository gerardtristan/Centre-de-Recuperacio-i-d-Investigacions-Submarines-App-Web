"""Paquet de justificació d'un ajut (T-M09A-10a; P-M09A-F, pas 3; RN-M09A-11; CA-M09A-08 i 15).

`build_package(application, actor, requirement=None)`: de les despeses lligades vigents, només hi
entren les que tenen factura i comprovant del banc llegibles (RN-M09-25); la resta surten a
«excloses» amb el motiu. El ZIP porta les còpies amb l'IBAN emmascarat, excepte si la convocatòria
diu que no les accepta (`accepts_masked_proofs = no`): llavors, els originals (051). Un document
que el tresorer ha marcat que no porta dades bancàries de cap persona física (el compte del club o
d'una empresa) hi va en original (RN-M09-23 precisada per la 108, P-550; T-M09-33). Una despesa
sense la còpia emmascarada que cal també queda exclosa: cap IBAN d'una persona no surt sense que la
convocatòria ho demani (P-593). I la d'un altre departament, si l'ingrés que l'hi deixava entrar
s'ha anul·lat (RN-M09A-10; decisió 132). El ZIP es desa xifrat (GRANT_PACKAGE) i cada document
llegit queda al registre (`files.opened`); si n'hi ha d'excloses, el responsable i el tresorer en
reben l'avís.

`submit_package_version` (T-M09A-10b; RN-M09A-18 i 21; CA-M09A-16 i 20): la versió 1 passa la
sol·licitud a «justificada» i en queda el paquet congelat (`submitted_package`); les següents,
només amb un requeriment obert, que en queda respost. En enviar-lo es torna a mirar cada despesa
que porta: si alguna ja no hi pot anar, o hi aniria amb un altre document o unes altres dades, no
s'envia i se n'ha de generar un de nou (decisió 133).
Una despesa nova que el paquet no porta no l'atura. Mentre no s'ha enviat, un paquet que ja no és
vàlid tampoc no es pot descarregar (`can_download`; MAN-77, decisió 137); un d'enviat, sempre.
Si s'anul·la una despesa d'una versió enviada o se'n marca il·legible un document, el responsable i
el tresorer en reben l'avís i cap paquet no canvia (CA-M09A-16 i 24).

Un paquet sense cap despesa (ENC-037, MAN-49): el pla no el prohibeix, però generar-lo i enviar-lo
demanen `confirmed_empty`, i la confirmació queda al registre d'activitat."""

import csv
import hashlib
import io
import zipfile

from django.db import transaction
from django.db.models import Max
from django.urls import reverse
from django.utils.crypto import salted_hmac
from django.utils.translation import gettext as _
from django.utils.translation import gettext_lazy

from apps.core import audit, files, mail, notices
from apps.core.charges import euros
from apps.core.models import PrivateFile
from apps.core.permissions import has_perm
from apps.expenses import documents
from apps.expenses.models import Expense

from . import reminders
from .justification import JUSTIFY, _check_status, departments
from .models import GrantApplication, GrantCall, JustificationPackage, PackageSubmission
from .requirements import RequirementNotOpen, answer_requirement, is_open
from .services import GrantError, S, _move, require

PACKAGE_BUILT = "grants.package_built"
PACKAGE_SENT = "grants.package_sent"
NOTICE_TEMPLATE = "avis-ajut-paquet"
NOTICES = {  # el títol i el detall de cada avís a la safata (ENC-035 b)
    "excluded": (
        gettext_lazy("Hi ha despeses fora d'un paquet de justificació"),
        gettext_lazy(
            "Despeses que n'han quedat fora: %(count)s. Els motius són a la pantalla de la "
            "justificació."
        ),
    ),
    "annulled": (
        gettext_lazy("S'ha anul·lat una despesa d'un paquet enviat"),
        gettext_lazy(
            "Versió %(version)s: despesa %(expense_id)s, de %(amount)s. El paquet enviat no canvia."
        ),
    ),
    "illegible": (
        gettext_lazy("Un document d'un paquet enviat és il·legible"),
        gettext_lazy(
            "Versió %(version)s: «%(document)s» de la despesa %(expense_id)s. El paquet enviat no "
            "canvia."
        ),
    ),
}
OPEN_DOCUMENTS = "grants.documents.open"  # AJ12: el paquet només l'obren el tresorer i la junta
Document = documents.Document
_NAMES = {Document.INVOICE: "factura", Document.PAYMENT_PROOF: "comprovant"}
_FORMULA = ("=", "+", "-", "@")


def _cell(value) -> str:
    """Un text de CSV que un full de càlcul no executa com a fórmula."""
    text = str(value)
    return f"'{text}" if text.startswith(_FORMULA) else text


def _exclusion(expense, masked, allowed) -> str | None:
    if expense.status == Expense.Status.ANNULLED:
        return _("Anul·lada")
    if expense.department_id not in allowed:
        return _("El seu departament no té cap ingrés d'aquest ajut")
    for document in (Document.INVOICE, Document.PAYMENT_PROOF):
        label = Document(document).label
        if getattr(expense, f"{document}_file_id") is None:
            return _("Sense %(document)s") % {"document": label.lower()}
        if getattr(expense, f"{document}_file").deleted_at is not None:
            return _("Document destruït")
        if documents.illegible(expense, document):
            return _("%(document)s il·legible") % {"document": label}
        if masked and documents.shareable_file(expense, document) is None:
            return _("%(document)s sense còpia emmascarada") % {"document": label}
    return None


class EmptyPackage(GrantError):
    """El paquet no porta cap despesa i ningú no ho ha confirmat (ENC-037)."""


def _empty_reason(included: int, confirmed: bool) -> str:
    """El motiu per al registre: buit si el paquet porta despeses; si no, la confirmació."""
    if included:
        return ""
    if not confirmed:
        raise EmptyPackage(_("Aquest paquet no porta cap despesa: confirma que el vols així."))
    return _("Sense cap despesa, confirmat")


def _links(application):
    return (
        application.expense_links.filter(removed_at__isnull=True)
        .select_related("expense__supplier")
        .order_by("expense__invoice_date", "expense_id")
    )


def _masked(application) -> bool:
    return application.call.accepts_masked_proofs != GrantCall.MaskedProofs.NO


def would_be_empty(application) -> bool:
    """Si el paquet que es generaria ara no portaria cap despesa."""
    masked, allowed = _masked(application), departments(application)
    return all(_exclusion(link.expense, masked, allowed) for link in _links(application))


def _files(expense, masked) -> dict:
    """El fitxer de cada document que va al paquet: el que es pot compartir o, si la convocatòria
    no accepta còpies tapades, l'original."""
    return {
        document: documents.shareable_file(expense, document)
        if masked
        else getattr(expense, f"{document}_file")
        for document in _NAMES
    }


def _row(link) -> list:
    """La línia de la despesa al llistat."""
    expense = link.expense
    return [expense.pk, str(expense.supplier), expense.invoice_number,
            expense.invoice_date.isoformat(), link.amount_cents]  # fmt: skip


def _content(link, masked) -> dict:
    """Què porta el paquet d'una despesa, per saber en enviar-lo si ha canviat. Del llistat, només
    una empremta amb clau: el paquet no s'esborra i el nom del proveïdor sí (RN-M09-31)."""
    row = salted_hmac("apps.grants.package.listing", str(_row(link)), algorithm="sha256")
    chosen = {document: str(file.pk) for document, file in _files(link.expense, masked).items()}
    return {"files": chosen, "listing": row.hexdigest()}


@transaction.atomic
def build_package(
    application, actor, requirement=None, *, confirmed_empty=False
) -> JustificationPackage:
    require(actor, JUSTIFY)
    require(actor, OPEN_DOCUMENTS)
    application = (
        GrantApplication.objects.select_for_update().select_related("call").get(pk=application.pk)
    )
    _check_status(application, requirement)
    masked, allowed = _masked(application), departments(application)
    items, excluded, rows = [], [], []
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as archive:
        for link in _links(application):
            expense = link.expense
            reason = _exclusion(expense, masked, allowed)
            if reason:
                excluded.append({"expense": expense.pk, "amount_cents": link.amount_cents,
                                 "reason": reason})  # fmt: skip
                continue
            hashes = {}
            for document, file in _files(expense, masked).items():
                content = files.open_decrypted(actor, file)
                hashes[document] = hashlib.sha256(content).hexdigest()
                extension = file.download_name.rsplit(".", 1)[-1]
                archive.writestr(f"despesa-{expense.pk}/{_NAMES[document]}.{extension}", content)
            items.append({"expense": expense.pk, "amount_cents": link.amount_cents,
                          "sha256": hashes, **_content(link, masked)})  # fmt: skip
            rows.append(_row(link))
        totals = {
            "included_cents": sum(i["amount_cents"] for i in items),
            "excluded_cents": sum(e["amount_cents"] for e in excluded),
            "included": len(items),
            "excluded": len(excluded),
        }
        listing = io.StringIO()
        writer = csv.writer(listing)
        header = [_("Despesa"), _("Proveïdor"), _("Factura"), _("Data"), _("Imputat (cèntims)")]
        writer.writerow(header)
        writer.writerows([_cell(v) for v in row] for row in rows)
        writer.writerow([])
        writer.writerow([_("Total imputat (cèntims)"), "", "", "", totals["included_cents"]])
        archive.writestr("llistat.csv", listing.getvalue())
    reason = _empty_reason(len(items), confirmed_empty)
    content = buffer.getvalue()
    file = files.store(
        content,
        owner=actor.person,
        kind=PrivateFile.Kind.GRANT_PACKAGE,
        content_type="application/zip",
        download_name=f"justificacio-ajut-{application.pk}.zip",
    )
    package = JustificationPackage.objects.create(
        application=application, generated_by=actor, file=file, masked=masked,
        sha256=hashlib.sha256(content).hexdigest(), totals=totals, excluded=excluded, items=items,
    )  # fmt: skip
    audit.record(PACKAGE_BUILT, actor=actor, target=application, reason=reason,
                 details={"package": package.pk, "masked": masked, **totals})  # fmt: skip
    if excluded:
        _notify(application, "excluded", count=len(excluded))
    return package


class PackageAlreadySent(GrantError):
    """Aquest paquet ja és una versió enviada (`PackageSubmission.package` és únic)."""


def _notify(application, kind, **context) -> None:
    """Avís al responsable i al tresorer (RN-M09A-11 i 18): només la sol·licitud, la convocatòria i
    els números i l'import; cap document ni dada personal. `kind`: excluded, annulled o
    illegible. Per correu i a la safata: allà, un avís igual que encara no s'ha llegit no es
    repeteix."""
    context = {"kind": kind, "application_id": application.pk, "call": application.call.name,
               "body": application.call.body, **context}  # fmt: skip
    for address, person in reminders.addresses(application.responsible).items():
        mail.queue_email(NOTICE_TEMPLATE, to=address, person=person, context=context)
    title, detail = NOTICES[kind]
    text = _("«%(call)s» (%(body)s), sol·licitud %(application_id)s.") % context
    text = f"{text} {detail % context}"
    for account in reminders.accounts(application.responsible):
        if notices.unread(account).filter(title=title, text=text).exists():
            continue
        url = ""
        if has_perm(account, JUSTIFY):
            url = reverse("administration:grant_justification", args=[application.pk])
        notices.create(account, title, text, url=url)


class PackageOutdated(GrantError):
    """Una despesa del paquet ha canviat: se n'ha de generar un de nou (ENC-117)."""


def current_state(application) -> dict:
    """Com aniria ara cada despesa lligada a un paquet nou: {despesa: (import imputat, motiu per
    quedar-ne fora, contingut)}."""
    masked, allowed = _masked(application), departments(application)
    state = {}
    for link in _links(application):
        reason = _exclusion(link.expense, masked, allowed)
        content = None if reason else _content(link, masked)
        state[link.expense_id] = (link.amount_cents, reason, content)
    return state


def changes_since(package, state) -> list[str]:
    """Què ha canviat, segons `current_state`, a les despeses que porta; buida, encara és vàlid."""
    changes = []
    for item in package.items:
        amount, reason, now = state.get(item["expense"], (None, None, None))
        if amount is None:
            reason = _("ja no és lligada a l'ajut")
        elif amount != item["amount_cents"]:
            reason = _("l'import imputat ha canviat")
        elif not reason:
            # Un paquet d'abans d'aquesta comprovació no ho porta: també se'n genera un de nou.
            if item.get("files") != now["files"]:
                reason = _("un document ha canviat")
            elif item.get("listing") != now["listing"]:
                reason = _("les dades de la factura han canviat")
        if reason:
            changes.append(
                _("Despesa núm. %(ref)s (%(reason)s).") % {"ref": item["expense"], "reason": reason}
            )
    return changes


def can_download(file) -> bool:
    """Condició del ZIP (`files.register_access_guard`): enviat, és un document històric i s'obre
    sempre; sense enviar, només si encara és vàlid."""
    package = (
        JustificationPackage.objects.filter(file=file, submission__isnull=True)
        .select_related("application__call")
        .first()
    )
    return package is None or not changes_since(package, current_state(package.application))


def _check_current(application, package) -> None:
    # El pany, per ordre: una anul·lació o un document nou alhora esperen que s'hagi enviat.
    expenses = Expense.objects.filter(pk__in=[item["expense"] for item in package.items])
    list(expenses.select_for_update().order_by("pk"))
    if changes := changes_since(package, current_state(application)):
        raise PackageOutdated(
            _("Aquest paquet ja no és vàlid. Genera'n un de nou. Què ha canviat: %(changes)s")
            % {"changes": " ".join(changes)}
        )


@transaction.atomic
def submit_package_version(
    application, package, *, sent_on, by, requirement=None, confirmed_empty=False
):
    require(by, JUSTIFY)
    application = (
        GrantApplication.objects.select_for_update().select_related("call").get(pk=application.pk)
    )
    if package.application_id != application.pk:
        raise GrantError(_("Aquest paquet no és d'aquesta sol·licitud."))
    if PackageSubmission.objects.filter(package=package).exists():
        raise PackageAlreadySent(_("Aquest paquet ja s'ha enviat: genera'n un de nou."))
    if application.status == S.GRANTED and requirement is None:
        version = 1
    elif application.status == S.JUSTIFIED and is_open(requirement, application):
        latest = application.submissions.aggregate(v=Max("version"))["v"]
        version = latest + 1
    elif application.status == S.JUSTIFIED:
        raise RequirementNotOpen(_("Una versió nova demana un requeriment obert."))
    else:
        raise GrantError(_("Només es justifica un ajut concedit."))
    _check_current(application, package)
    reason = _empty_reason(package.totals["included"], confirmed_empty)
    submission = PackageSubmission.objects.create(
        application=application, package=package, version=version, requirement=requirement,
        sent_on=sent_on, sent_by=by,
    )  # fmt: skip
    if version == 1:
        application.submitted_package, application.justified_on = package, sent_on
        _move(application, S.JUSTIFIED, reason="", by=by)
    else:
        answer_requirement(requirement, answered_on=sent_on, by=by)
    audit.record(PACKAGE_SENT, actor=by, target=application, reason=reason,
                 details={"package": package.pk, "version": version})  # fmt: skip
    return submission


def _sent_versions_with(expense_id):
    """Les versions enviades que porten la despesa (JSON `items` del paquet)."""
    return PackageSubmission.objects.filter(
        package__items__contains=[{"expense": expense_id}]
    ).select_related("application__call", "application__responsible", "package")


def on_expense_annulled(sender, expense, **kwargs) -> None:
    """Subscriptor del senyal del 09 (RN-M09A-18; CA-M09A-16): avís; cap paquet no canvia."""
    for submission in _sent_versions_with(expense.pk):
        cents = next(
            i["amount_cents"] for i in submission.package.items if i["expense"] == expense.pk
        )
        _notify(submission.application, "annulled", version=submission.version,
                expense_id=expense.pk, amount=euros(cents))  # fmt: skip


def on_document_marked_illegible(sender, expense, document, **kwargs) -> None:
    """Subscriptor de `documents.document_marked_illegible` (RN-M09A-18; CA-M09A-24)."""
    for submission in _sent_versions_with(expense.pk):
        _notify(submission.application, "illegible", version=submission.version,
                expense_id=expense.pk, document=str(Document(document).label))  # fmt: skip
