"""Safata d'avisos dins la plataforma (ENC-004; P-1200 A; design-system §6.36).

Un avís és d'un sol compte (`core.Notice`), llegit o no. Els mòduls el creen amb `create` quan
ja envien el correu: el correu no canvia. Regles:
- només un compte actiu d'una persona activa en rep; un de desactivat o anonimitzat, cap;
- el text és net (la pantalla l'escapa) i no porta mai dades d'una altra persona: ho garanteix
  qui el crea, amb el mateix text que el correu a la persona;
- l'enllaç és un camí de la plataforma i la pantalla de destí torna a comprovar el permís;
- obrir la safata no marca res: ho fan `mark_read` i `mark_all_read` (un POST), només sobre avisos
  del compte, i no els esborren.
"""

from django.http import Http404
from django.utils import timezone

from . import mail
from .models import Notice, Person
from .permissions import accounts_with_perm


def create(account, title, text="", url="") -> Notice | None:
    """Un avís per a `account`, o `None` si el compte no en pot rebre."""
    if url and (not url.startswith("/") or url.startswith("//")):
        raise ValueError("L'enllaç d'un avís ha de ser un camí de la plataforma.")
    if not account.is_active or account.person.status != Person.Status.ACTIVE:
        return None
    title = str(title)[: Notice._meta.get_field("title").max_length]  # mai un error per la mida
    return Notice.objects.create(account=account, title=title, text=text, url=url)


def send_to_editors(code, template, context, *, title, text="", url="") -> int:
    """L'avís intern «a qui pot fer X» (079): la safata de cada compte d'administrador que ara té
    el permís `code` amb edició i un correu per adreça. Cap dada personal. Torna els correus."""
    sent = set()
    for account in accounts_with_perm(code, write=True):
        create(account, title, text, url)
        address = account.notification_email
        if address and address not in sent:
            mail.queue_email(template, to=address, person=account.person, context=context)
            sent.add(address)
    return len(sent)


def create_for_person(person, title, text="", url="") -> Notice | None:
    """L'avís al compte personal de la persona; sense compte (un convidat), cap."""
    account = person.accounts.filter(kind="personal").first()
    return create(account, title, text, url) if account else None


def for_account(account):
    """Tots els avisos del compte, els més nous primer."""
    return Notice.objects.filter(account=account)


def unread(account):
    return for_account(account).filter(read_at__isnull=True)


def unread_count(account) -> int:
    """Per al comptador del menú i de l'Inici: el calcula el servidor amb el compte de la sessió."""
    if not getattr(account, "is_authenticated", False):
        return 0
    return unread(account).count()


def mark_read(account, pk) -> Notice:
    """Marca com a llegit un avís del compte; el d'un altre compte és «no trobat»."""
    notice = Notice.objects.filter(account=account, pk=pk).first()
    if notice is None:
        raise Http404
    if notice.read_at is None:
        notice.read_at = timezone.now()
        notice.save(update_fields=["read_at"])
    return notice


def mark_all_read(account, pks) -> int:
    """«Marca-ho tot com a llegit» (ENC-059): els avisos sense llegir de `pks`, els que la pàgina
    ensenyava. Un que ha arribat després, o el d'un altre compte, no es toca."""
    return unread(account).filter(pk__in=pks).update(read_at=timezone.now())
