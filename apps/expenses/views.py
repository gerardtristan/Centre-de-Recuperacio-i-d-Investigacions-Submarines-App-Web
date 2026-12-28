"""Pantalles de les despeses (T-M09-06, part sense fitxer, i T-M09-15; P-M09-A; RN-M09-09;
CA-M09-01). Sense permís, «no trobat»: ho comproven el decorador i els serveis.

- **Despesa nova** (MG1): formulari d'una columna, pensat per al mòbil. La factura s'adjuntarà amb
  la T-M09-25 (tipus de fitxer privat i xifratge, 051): fins llavors, la despesa neix «sense
  factura» i en surt l'avís (CA-M09-01).
- **Sense factura** (MG2, consulta): les despeses vives sense factura, la més antiga primer.
- **Documents d'una despesa** (T-M09-04b, 05 i 15; RN-M09-25): adjuntar la factura (MG1) o el
  comprovant del banc (MG2), i, per al tresorer (MG2 i C5), marcar-los il·legibles i pujar-ne la
  còpia emmascarada. Obrir-los és la vista `private_file` (C5, amb registre). Els serveis
  (`documents.py`) tornen a comprovar-ho tot.
- **Proveïdors i categories** (MG14, ENC-009 a; VC-33): crear-ne, corregir-los i desactivar-los. El
  servei (`catalogues.py`) torna a comprovar el permís.
- **Despeses i fitxa d'una despesa** (ENC-009 a2; D-06 a D-08): la llista amb l'estat; a la fitxa,
  pagar-la i anul·lar-la amb motiu (MG2) i corregir-la mentre és per pagar (MG1). Tornar a enviar
  un formulari no paga ni anul·la dues vegades: el servei bloqueja la fila i en comprova l'estat.
"""

from decimal import Decimal

from django import forms
from django.contrib import messages
from django.core.exceptions import ValidationError
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.utils.translation import gettext as _
from django.utils.translation import gettext_lazy
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_http_methods

from apps.core.charges import euros
from apps.core.listing import ListingForm, between
from apps.core.models import Department
from apps.core.money import EuroDecimalField
from apps.core.permission_catalog import SCOPE_ALL
from apps.core.permissions import has_perm, request_permissions, require_perm, scope_for
from apps.core.quick_add import DEPARTMENT, offer
from apps.treasury.models import TreasuryAccount

from . import allocation, catalogues, documents, services
from .models import (
    DocumentIllegibleMark,
    Expense,
    ExpenseAllocation,
    ExpenseAnnulment,
    ExpenseCategory,
    Supplier,
)

WITHOUT_INVOICE_URL = "administration:expenses_without_invoice"


def _euros(label, *, required=True):
    return EuroDecimalField(label=label, required=required, min_cents=0, max_cents=99_999_999_999)


class ExpenseForm(forms.Form):
    supplier = forms.ModelChoiceField(
        label=gettext_lazy("Proveïdor"),
        queryset=Supplier.objects.filter(active=True),
        empty_label=gettext_lazy("Tria un proveïdor"),
    )
    invoice_number = forms.CharField(
        label=gettext_lazy("Número de factura"), max_length=40, required=False
    )
    invoice_date = forms.DateField(
        label=gettext_lazy("Data de la factura"),
        widget=forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d"),
    )
    category = forms.ModelChoiceField(
        label=gettext_lazy("Categoria"),
        queryset=ExpenseCategory.objects.filter(active=True),
        empty_label=gettext_lazy("Tria una categoria"),
    )
    description = forms.CharField(label=gettext_lazy("Descripció"), max_length=200)
    amount = _euros(gettext_lazy("Import"))
    tax = _euros(gettext_lazy("IVA, si en porta"), required=False)
    department = forms.ModelChoiceField(
        label=gettext_lazy("Departament"),
        queryset=Department.objects.order_by("name"),
        empty_label=gettext_lazy("Tria un departament"),
    )

    def clean_invoice_date(self):
        invoice_date = self.cleaned_data["invoice_date"]
        if invoice_date > timezone.localdate():
            raise ValidationError(_("La data de la factura no pot ser futura."))
        return invoice_date


def _cents(value):
    return None if value is None else int(value * 100)


def _euros_of(cents):
    return None if cents is None else Decimal(cents).scaleb(-2)


def _initial(expense) -> dict:
    """Les dades d'una despesa per al formulari: per corregir-la o per copiar-la."""
    names = [name for name in ExpenseForm.base_fields if name not in ("amount", "tax")]
    initial = {name: getattr(expense, name) for name in names}
    initial.update(amount=_euros_of(expense.amount_cents), tax=_euros_of(expense.tax_cents))
    return initial


def _expense_data(form) -> dict:
    data = dict(form.cleaned_data)
    data["amount_cents"], data["tax_cents"] = _cents(data.pop("amount")), _cents(data.pop("tax"))
    return data


@never_cache
@require_http_methods(["GET", "POST"])
def new_view(request):
    # MG1 amb l'abast «tot»: amb «les seves activitats» cal el repartiment (com el menú).
    if require_perm(request, services.RECORD, write=True) != SCOPE_ALL:
        raise Http404
    # «Registra'n una de nova» d'una anul·lada (RN-M09-11): el formulari ve ple amb les seves dades.
    copy = request.GET.get("copia", "")
    annulled = Expense.objects.filter(status=Expense.Status.ANNULLED)
    original = annulled.filter(pk=copy).first() if copy.isdigit() else None
    form = ExpenseForm(request.POST or None, initial=_initial(original) if original else None)
    offer(request, form, department=DEPARTMENT)
    if request.method == "POST" and form.is_valid():
        try:
            expense = services.record_expense(by=request.user, **_expense_data(form))
        except ValidationError as error:
            form.add_error(None, error)
        else:
            messages.success(
                request,
                _("Despesa registrada (%(amount)s). Queda «sense factura» fins que s'adjunti.")
                % {"amount": euros(expense.amount_cents)},
            )
            # Sense MG2 no es veu «Despeses sense factura»: va als documents per adjuntar-hi la
            # factura (CA-M09-27).
            if has_perm(request.user, services.PAY):
                return redirect(WITHOUT_INVOICE_URL)
            return redirect("administration:expense_documents", expense.pk)
    return render(request, "expenses/new.html", {"form": form})


class WithoutInvoiceFilterForm(ListingForm):
    """Filtres de «Despeses sense factura»: el departament (T-DX-107), només els que hi surten, i
    la data de la factura (ENC-129). Sense cerca."""

    departament = forms.ChoiceField(label=gettext_lazy("Departament"), required=False)

    def __init__(self, request, departments):
        super().__init__(request, date_label=_("Data de la factura"))
        del self.fields["q"]
        self.fields["departament"].choices = [("", _("Tots"))] + [
            (str(d.pk), str(d)) for d in departments
        ]


@never_cache
@require_http_methods(["GET"])
def without_invoice_view(request):
    require_perm(request, services.PAY)
    expenses = (
        services.without_invoice()
        .select_related("supplier", "department")
        .order_by("invoice_date", "pk")
    )
    totals = {}  # departament → cèntims (Gastos, T-DX-107): l'anell mostra tota la llista
    for expense in expenses:
        totals[expense.department] = totals.get(expense.department, 0) + expense.amount_cents
    form = WithoutInvoiceFilterForm(request, sorted(totals, key=str))
    data = form.filters
    chosen = data.get("departament")
    shown = expenses.filter(between(data, "invoice_date"))
    if chosen:
        shown = shown.filter(department=chosen)
    rows = [
        {
            "expense": row,
            "amount": euros(row.amount_cents),
            "illegible": row.invoice_file_id is not None,  # sense factura amb fitxer: il·legible
        }
        for row in shown
    ]
    context = {
        "rows": rows,
        "form": form,
        "by_department": bool(chosen),
        "filtered": bool(any(data.values()) or form.errors),
        "total": euros(sum(e.amount_cents for e in shown)),
        "segments": [(str(d), cents) for d, cents in totals.items()],
        "can_record": has_perm(request.user, services.RECORD, write=True),
    }
    return render(request, "expenses/without_invoice.html", context)


Document = DocumentIllegibleMark.Document
# Document → permís per pujar-lo (com `documents._FIELDS`).
UPLOAD_PERMISSION = {Document.INVOICE: services.RECORD, Document.PAYMENT_PROOF: services.PAY}
DONE = {
    "attach": gettext_lazy("Document desat. Només l'obren el tresorer i la junta."),
    "masked": gettext_lazy("Còpia emmascarada desada."),
    "not_needed": gettext_lazy("Desat. El paquet de justificació portarà l'original."),
    "needed": gettext_lazy("Desat. Aquest document necessita la còpia emmascarada."),
    "illegible": gettext_lazy("Document marcat com a il·legible. Qui l'havia pujat en rep l'avís."),
}


def _post_documents(request, expense):
    document, action = request.POST.get("document"), request.POST.get("action")
    if document not in UPLOAD_PERMISSION or action not in DONE:
        raise Http404
    uploaded = request.FILES.get("fitxer")
    try:
        if action in ("not_needed", "needed"):  # T-M09-33 (P-550)
            documents.set_masking_not_needed(expense, document, value=action == "not_needed",
                                             by=request.user, request=request)  # fmt: skip
        elif action == "illegible":
            reason = request.POST.get("motiu", "")
            documents.mark_illegible(expense, document, reason=reason, by=request.user,
                                     request=request)  # fmt: skip
        elif uploaded is None:
            raise ValidationError(_("Tria un fitxer."))
        elif action == "attach":
            documents.attach(expense, document, uploaded, by=request.user, request=request)
        else:
            documents.attach_masked_copy(expense, document, uploaded, by=request.user,
                                         request=request)  # fmt: skip
    except ValidationError as error:
        messages.error(request, " ".join(error.messages))
    else:
        messages.success(request, DONE[action])


@never_cache
@require_http_methods(["GET", "POST"])
def documents_view(request, pk):
    perms = request_permissions(request)
    can = {code: scope_for(request.user, code, permissions=perms) == SCOPE_ALL
           for code in (services.RECORD, services.PAY)}  # fmt: skip
    if not documents.sees_expenses(request.user, permissions=perms):
        raise Http404
    expense = get_object_or_404(Expense.objects.select_related("supplier", "department"), pk=pk)
    if request.method == "POST":
        _post_documents(request, expense)
        return redirect("administration:expense_documents", expense.pk)
    can_open = has_perm(request.user, documents.OPEN_DOCUMENTS, permissions=perms)
    live = expense.status != Expense.Status.ANNULLED
    rows = []
    for document, permission in UPLOAD_PERMISSION.items():
        file = getattr(expense, f"{document}_file")
        destroyed = file is not None and file.deleted_at is not None  # RN-M09-31
        if destroyed:
            file = None
        illegible = file is not None and documents.illegible(expense, document)
        rows.append({
            "code": document,
            "label": Document(document).label,
            "file": file,
            "destroyed": destroyed,
            "illegible": illegible,
            "masking": documents.masking_status(expense, document) if file is not None else "",
            "can_upload": live
            and can[permission]
            and not destroyed
            and (file is None or illegible),
        })  # fmt: skip
    context = {
        "expense": expense,
        "amount": euros(expense.amount_cents),
        "rows": rows,
        "can_open": can_open,
        # «Despeses sense factura» s'obre amb MG2, també «Cons.»: la mateixa comprovació que la
        # redirecció després de registrar una despesa.
        "can_list": has_perm(request.user, services.PAY, permissions=perms),
        "treasurer": live and can[services.PAY] and can_open,
        "accept": ",".join(sorted(documents.DOCUMENT_TYPES)),
    }
    return render(request, "expenses/documents.html", context)


class SupplierForm(forms.Form):
    name = forms.CharField(label=gettext_lazy("Nom"), max_length=140)
    tax_id = forms.CharField(label=gettext_lazy("NIF o CIF"), max_length=20, required=False)


class CategoryForm(forms.Form):
    name = forms.CharField(label=gettext_lazy("Nom"), max_length=80)


class NewCategoryForm(CategoryForm):
    is_material_rental = forms.BooleanField(
        label=gettext_lazy(
            "És lloguer de material: al marge, substitueix l'estimació del material"
        ),
        required=False,
    )


# Secció → model, prefix del formulari i botons de crear i de desar una correcció.
SECTIONS = {
    "proveidor": (Supplier, "p", "nou_proveidor", "desa_proveidor"),
    "categoria": (ExpenseCategory, "c", "nova_categoria", "desa_categoria"),
}


def _editing(request, post) -> dict:
    """L'element que es corregeix de cada secció: el del botó «Desa» o el de `?edita=p12`."""
    target, editing = request.GET.get("edita", ""), {}
    for kind, (model, prefix, _new, save_key) in SECTIONS.items():
        if post is not None:
            pk = post.get(save_key, "")
        else:
            pk = target.removeprefix(prefix) if target.startswith(prefix) else ""
        if pk:
            editing[kind] = get_object_or_404(model, pk=int(pk) if pk.isdigit() else 0)
    return editing


def _section_form(kind, post, editing):
    """El formulari de la secció: el d'un element que es corregeix (`?edita=` o el POST) o el
    d'un de nou."""
    model, prefix, new_key, save_key = SECTIONS[kind]
    obj = editing.get(kind)
    if obj is not None:
        bound = post if post and save_key in post else None
        initial = {name: getattr(obj, name) for name in catalogues.FIELDS[model]}
        form_class = SupplierForm if model is Supplier else CategoryForm
        return form_class(bound, initial=initial, prefix=prefix)
    form_class = SupplierForm if model is Supplier else NewCategoryForm
    return form_class(post if post and new_key in post else None, prefix=prefix)


def _post_catalogue(request, post, forms_, editing) -> bool:
    """Una acció: activar o desactivar, crear o corregir. Torna si es recarrega la pantalla (amb
    `False`, hi ha un error al formulari)."""
    who = {"by": request.user, "request": request}
    if "actiu" in post:
        model = SECTIONS.get(post.get("classe"), (None,))[0]
        if model is None:
            raise Http404
        obj = get_object_or_404(model, pk=post.get("id"))
        try:
            catalogues.set_active(obj, post["actiu"] == "1", **who)
        except ValidationError as error:
            messages.error(request, " ".join(error.messages))
            return True
        messages.success(request, _("Desat. Les despeses ja registrades no canvien."))
        return True
    for kind, (model, _prefix, new_key, save_key) in SECTIONS.items():
        if new_key not in post and save_key not in post:
            continue
        form = forms_[kind]
        if not form.is_valid():
            return False
        try:
            if kind in editing:
                catalogues.update(editing[kind], **who, **form.cleaned_data)
            else:
                catalogues.create(model, **who, **form.cleaned_data)
        except ValidationError as error:
            form.add_error(None, error)
            return False
        messages.success(request, _("Desat."))
        return True
    raise Http404


@never_cache
@require_http_methods(["GET", "POST"])
def catalogues_view(request):
    perms = request_permissions(request)
    require_perm(request, catalogues.CATALOGUES)
    can_edit = has_perm(request.user, catalogues.CATALOGUES, write=True, permissions=perms)
    post = request.POST if request.method == "POST" else None
    if post is not None and not can_edit:
        raise Http404
    editing = _editing(request, post) if can_edit else {}
    forms_ = {kind: _section_form(kind, post, editing) for kind in SECTIONS}
    if post is not None and _post_catalogue(request, post, forms_, editing):
        response = redirect("administration:expense_catalogues")
        response.status_code = 303  # tornar enrere no torna a enviar el formulari
        return response
    context = {
        "suppliers": Supplier.objects.order_by("-active", "name"),
        "categories": ExpenseCategory.objects.order_by("-active", "name"),
        "forms": forms_,
        "editing": editing,
        "can_edit": can_edit,
    }
    return render(request, "expenses/catalogues.html", context)


# --- Despeses i fitxa d'una despesa (ENC-009 a2; D-06 a D-08; RN-M09-11) ----------------------


def _expense_access(request) -> dict:
    """Veure-les: MG1 amb l'abast «tot» o MG2 (també de consulta); sense, «no trobat». Torna què
    pot fer: corregir (MG1 «tot») i pagar o anul·lar (MG2 «tot»). Els serveis ho tornen a mirar."""
    perms = request_permissions(request)
    can = {code: scope_for(request.user, code, permissions=perms) == SCOPE_ALL
           for code in (services.RECORD, services.PAY)}  # fmt: skip
    if not (can[services.RECORD] or has_perm(request.user, services.PAY, permissions=perms)):
        raise Http404
    return {"correct": can[services.RECORD], "pay": can[services.PAY]}


def _see(expense):
    response = redirect("administration:expense", expense.pk)
    response.status_code = 303  # tornar enrere no torna a enviar el formulari
    return response


class StatusFilterForm(forms.Form):
    estat = forms.ChoiceField(
        label=gettext_lazy("Estat"),
        required=False,
        choices=[("", gettext_lazy("Totes")), *Expense.Status.choices],
    )


@never_cache
@require_http_methods(["GET"])
def list_view(request):
    can = _expense_access(request)
    form = StatusFilterForm(request.GET)
    status = form.cleaned_data["estat"] if form.is_valid() else ""
    expenses = Expense.objects.select_related("supplier", "department")
    if status:
        expenses = expenses.filter(status=status)
    # shortcut: sense paginació; quan n'hi hagi uns quants centenars, cal paginar-la.
    rows = [{"expense": e, "amount": euros(e.amount_cents)} for e in expenses]
    context = {"rows": rows, "form": form, "filtered": bool(status), "can_record": can["correct"]}
    return render(request, "expenses/list.html", context)


def not_future(value):
    """Com un traspàs o un arqueig (P-224): una data mal escrita aniria a un altre període."""
    if value > timezone.localdate():
        raise ValidationError(_("Aquesta data no pot ser futura."))


class PayForm(forms.Form):
    account = forms.ModelChoiceField(
        TreasuryAccount.objects.filter(
            active=True, kind__in=(TreasuryAccount.Kind.BANK, TreasuryAccount.Kind.CASH)
        ).order_by("name"),
        label=gettext_lazy("Compte des d'on es paga"),
        empty_label=gettext_lazy("Tria un compte"),
    )
    value_date = forms.DateField(
        label=gettext_lazy("Data de valor"),
        validators=[not_future],
        widget=forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d"),
    )


class AnnulForm(forms.Form):
    reason = forms.CharField(
        label=gettext_lazy("Motiu"),
        max_length=500,
        widget=forms.Textarea(attrs={"rows": 3}),
        help_text=gettext_lazy("Queda al registre d'activitat. No hi posis dades personals."),
        error_messages={"required": gettext_lazy("Per anul·lar una despesa cal el motiu.")},
    )
    value_date = forms.DateField(
        label=gettext_lazy("Data del contramoviment"),
        required=False,
        validators=[not_future],
        widget=forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d"),
        help_text=gettext_lazy("Si la deixes buida, avui. No pot ser d'un període tancat."),
    )


ACTIONS = {"paga": PayForm, "anulla": AnnulForm}


def _act(request, expense, action, data) -> str:
    if action == "paga":
        services.pay(expense, account=data["account"], value_date=data["value_date"],
                     by=request.user)  # fmt: skip
        return _("Despesa pagada. El moviment ja és a la tresoreria.")
    services.annul(expense, reason=data["reason"], value_date=data.get("value_date"),
                   by=request.user)  # fmt: skip
    return _("Despesa anul·lada.")


@never_cache
@require_http_methods(["GET", "POST"])
def detail_view(request, pk):
    can = _expense_access(request)
    expense = get_object_or_404(
        Expense.objects.select_related(
            "supplier", "category", "department", "cost_centre", "paid_movement__account"
        ),
        pk=pk,
    )
    action = request.POST.get("accio") if request.method == "POST" else None
    if action is not None and (action not in ACTIONS or not can["pay"]):
        raise Http404
    forms_ = {
        name: form_class(request.POST if name == action else None, prefix=name)
        for name, form_class in ACTIONS.items()
    }
    forms_["paga"].initial["value_date"] = timezone.localdate()
    if expense.status != Expense.Status.PAID:
        del forms_["anulla"].fields["value_date"]  # sense moviment, no hi ha contramoviment
    if action is not None and forms_[action].is_valid():
        try:
            done = _act(request, expense, action, forms_[action].cleaned_data)
        except services.ExpenseLocked as error:  # ja feta: el formulari s'ha tornat a enviar
            messages.error(request, " ".join(error.messages))
            return _see(expense)
        except ValidationError as error:
            forms_[action].add_error(None, error)
        else:
            messages.success(request, done)
            return _see(expense)
    allocations = list(ExpenseAllocation.objects.filter(expense=expense).select_related("activity"))
    context = {
        "expense": expense,
        "amount": euros(expense.amount_cents),
        "tax": None if expense.tax_cents is None else euros(expense.tax_cents),
        "annulment": ExpenseAnnulment.objects.filter(expense=expense)
        .select_related("reversal_movement")
        .first(),
        "forms": forms_,
        "can": can,
        # ENC-009 c (D-16): el repartiment entre activitats i el que queda al departament.
        "allocations": allocations,
        "unallocated": euros(expense.amount_cents - sum(a.amount_cents for a in allocations)),
        "can_allocate": has_perm(request.user, allocation.ALLOCATE, write=True),
    }
    return render(request, "expenses/detail.html", context)


@never_cache
@require_http_methods(["GET", "POST"])
def edit_view(request, pk):
    """D-06: corregir una despesa per pagar (MG1 «tot»). Només es desen els camps que canvien,
    cadascun al registre amb el valor anterior; tornar a enviar el formulari no canvia res."""
    if require_perm(request, services.RECORD, write=True) != SCOPE_ALL:
        raise Http404
    expense = get_object_or_404(Expense, pk=pk)
    if expense.status != Expense.Status.TO_PAY:
        messages.error(
            request, _("Una despesa pagada o anul·lada no es corregeix: s'anul·la i se'n registra "
                       "una de nova.")
        )  # fmt: skip
        return _see(expense)
    form = ExpenseForm(request.POST or None, initial=_initial(expense))
    offer(request, form, department=DEPARTMENT)
    if request.method == "POST" and form.is_valid():
        data = _expense_data(form)
        changes = {name: value for name, value in data.items() if getattr(expense, name) != value}
        try:
            services.update_expense(expense, by=request.user, **changes)
        except ValidationError as error:
            form.add_error(None, error)
        else:
            messages.success(request, _("Desat.") if changes else _("No hi havia cap canvi."))
            return _see(expense)
    return render(request, "expenses/new.html", {"form": form, "expense": expense})
