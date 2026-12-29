"""Dades inventades per a les proves del 02: les files directes (`outing_data`) i les que passen
pels serveis (`a_course`, `an_outing`, `a_place`…)."""

import datetime
import itertools

from django.urls import reverse
from django.utils import timezone

from apps.activities import catalogue, services
from apps.activities.models import (
    Activity,
    EnvironmentalProject,
    EnvironmentalSubtype,
    OutingType,
    TrainingCatalogueEntry,
)
from apps.core.models import AuditEntry, Department, Person
from apps.licences.models import Licence, LicenceType

START = datetime.date(2027, 6, 14)
_numbers = itertools.count(1)


def outing_data(default_place, **fields):
    data = {
        "kind": Activity.Kind.ACTIVITY,
        "title": "Sortida inventada",
        "outing_type": OutingType.objects.get(name="Sortida de busseig"),
        "department": Department.objects.get(name=Department.GENERAL),
        "starts_on": START,
        "ends_on": START,
        "place": default_place,
        "max_places": 12,
        "registration_closes_at": timezone.make_aware(datetime.datetime(2027, 6, 10, 20)),
        "payment_window_hours": 72,
        "price_member_cents": 4500,
        "price_non_member_cents": 6000,
        "responsible": Person.objects.create(first_name="Responsable", origin="in_person"),
    }
    return {**data, **fields}


def at(hour):
    return timezone.make_aware(datetime.datetime.combine(START, datetime.time(hour)))


TODAY = datetime.date(2027, 5, 3)
NEXT_MONTH = datetime.date(2027, 6, 1)
STARTS, ENDS = datetime.date(2027, 6, 14), datetime.date(2027, 6, 15)
REASON = "Motiu inventat de proves"
S = Activity.Status


def moment(year, month, day, hour=0, minute=0):
    return timezone.make_aware(datetime.datetime(year, month, day, hour, minute))


CLOSES = moment(2027, 6, 10, 20)


def general():
    return Department.objects.get(name=Department.GENERAL)


def a_person(first_name="Responsable"):
    return Person.objects.create(first_name=first_name, last_name="Prova", origin="in_person")


def an_entry(manager, **fields):
    data = {
        "kind": TrainingCatalogueEntry.Kind.COURSE,
        "name": f"Curs inventat {next(_numbers)}",
        "default_places": 8,
        "price_member_cents": 4500,
        "price_non_member_cents": 6000,
        "department": general(),
        **fields,
    }
    return catalogue.create_entry(by=manager, today=TODAY, **data)


def a_place(manager, prices=(4500, 6000)):
    place = catalogue.create_place(by=manager, name=f"Lloc inventat {next(_numbers)}")
    if prices:
        catalogue.change_place_price(
            place,
            by=manager,
            price_member_cents=prices[0],
            price_non_member_cents=prices[1],
            valid_from=TODAY,
            note="Preu inicial inventat.",
            today=TODAY,
        )
    return place


def common_data(**fields):
    data = {
        "title": "Activitat inventada de proves",
        "starts_on": STARTS,
        "ends_on": ENDS,
        "registration_closes_at": CLOSES,
        **fields,
    }
    data.setdefault("responsible", a_person())
    return data


def a_course(manager, entry=None, **fields):
    entry = entry or an_entry(manager)
    return services.create_course(
        by=manager, catalogue_entry=entry, today=TODAY, **common_data(**fields)
    )


def a_licence(person, day, status="active"):
    """Una llicència inventada d'any natural que cobreix `day`."""
    kind, _created = LicenceType.objects.get_or_create(
        name="Aficionat anual (inventat)",
        defaults={"category": "amateur", "validity_rule": "calendar_year"},
    )
    return Licence.objects.create(
        person=person, licence_type=kind, validity_rule="calendar_year", status=status,
        origin="club", starts_on=day.replace(month=1, day=1), price_kind="member",
        expires_on=day.replace(month=12, day=31), price_cents=9000,
    )  # fmt: skip


def outing_type(name="Sortida de busseig"):
    return OutingType.objects.get(name=name)


def own_type(name="Immersió de prova (inventada)"):
    """Un tipus de busseig de la prova, sense cap llista de material. Al navegador, la neteja no
    torna a posar bé les files de les migracions: la llista d'un tipus inicial no s'hi canvia."""
    return OutingType.objects.get_or_create(name=name, default_department=general())[0]


def new_form(client, kind="Sortida de busseig", **fields) -> str:
    """El formulari d'una activitat nova, amb el tipus ja triat i encara sense desar res."""
    data = {"camps_de": "", "outing_type": outing_type(kind).pk, **fields}
    return client.post(reverse("administration:activity_outing_add"), data).content.decode()


def without_busseig(activity):
    """Treu les línies de «Busseig», que els tipus de busseig copien d'inici (P-1348): les proves
    que no parlen de material no n'han de respondre les preguntes. Una altra llista es queda."""
    from apps.equipment.models import ActivityTypicalEquipment, EquipmentListDefault

    defaults = EquipmentListDefault.objects.filter(outing_type=activity.outing_type_id)
    if defaults.filter(equipment_list__name="Busseig").exists():
        ActivityTypicalEquipment.objects.filter(activity=activity).delete()
    return activity


def an_outing(manager, *, busseig=False, **fields):
    """Amb `busseig`, porta el material de «Busseig», com una de debò."""
    classification = {
        "outing_type": fields.pop("outing_type", None) or outing_type(),
        "subtype": fields.pop("subtype", None),
        "project": fields.pop("project", None),
    }
    if "place" not in fields:
        fields["place"] = a_place(manager)
    data = {"max_places": 12, **fields}
    outing = services.create_outing(
        by=manager, today=TODAY, **classification, **common_data(**data)
    )
    return outing if busseig else without_busseig(outing)


def entries_of(activity, action):
    return AuditEntry.objects.filter(
        action=action, target_type="activities.activity", target_id=str(activity.pk)
    )


def raise_price(manager, entry, valid_from):
    return catalogue.change_prices(
        entry,
        by=manager,
        price_member_cents=5000,
        price_non_member_cents=6500,
        valid_from=valid_from,
        note="Puja el preu (nota inventada).",
        today=TODAY,
    )


def cleaning():
    return EnvironmentalSubtype.objects.get(name="Neteja")


def a_project():
    return EnvironmentalProject.objects.create(
        name=f"Projecte inventat {next(_numbers)}", objective="Objectiu.", department=general()
    )


# --- Inscripcions (T-M02-11) ---------------------------------------------------------------------

PUBLISHED = moment(2027, 5, 20, 9)
BEFORE_DEADLINE = moment(2027, 6, 1, 9)  # inscripcions obertes
AFTER_DEADLINE = moment(2027, 6, 11, 9)  # CLOSES ja ha passat


def a_member(first="Sòcia", *, status="active", account=True):
    """Una persona sòcia inventada. Torna el compte personal actiu (o la persona, amb
    `account=False`)."""
    from apps.members.models import Member, MembershipType

    person = Person.objects.create(first_name=first, last_name="Prova", origin="web")
    Member.objects.create(
        person=person,
        member_number=9000 + next(_numbers),
        type=MembershipType.objects.get(code="full"),
        status=status,
        joined_on=datetime.date(2019, 3, 12),
    )
    return a_personal_account(person) if account else person


def a_personal_account(person=None):
    """Compte personal actiu (d'una persona no sòcia, si no se'n dona cap)."""
    from apps.accounts.models import Account

    person = person or a_person("Convidada")
    account = Account.objects.create_personal(person, f"persona{next(_numbers)}@example.org")
    account.status = Account.Status.ACTIVE
    account.save()
    return account


def opened(manager, activity):
    from apps.activities import states

    states.publish(activity, by=manager, now=PUBLISHED)
    activity.refresh_from_db()
    return activity


def an_open_outing(manager, **fields):
    """Sortida publicada, amb les inscripcions obertes fins a `CLOSES`."""
    return opened(manager, an_outing(manager, **fields))


def desk_url(activity, step=""):
    args = [activity.pk, step] if step else [activity.pk]
    return reverse("administration:activity_desk_enrolment", args=args)


# La política de privacitat de les proves, d'abans de qualsevol paper signat.
POLICY_PUBLISHED = timezone.make_aware(datetime.datetime(2026, 11, 1))


def desk_post(client, activity, step="", data=None, query=""):
    """Un pas, amb l'identificador de l'esborrany d'ara, com l'envia la pàgina."""
    draft = client.session.get("desk_enrolment", {}).get("id", "")
    return client.post(desk_url(activity, step) + query, {"id": draft, **(data or {})})


def desk_shows(client, *people):
    """Com si la cerca del selector hagués ensenyat aquestes persones."""
    session = client.session
    session["desk_enrolment_people"] = [int(pk) for pk in people if str(pk).isdecimal()]
    session.save()


def at_the_desk(client, activity, person=None, *, material=None, options=None, **data):
    """La inscripció presencial, pas a pas (ENC-144): una persona que ja té fitxa o les dades d'una
    de nova. Torna la primera resposta amb errors o la de «Confirma la inscripció»."""
    if person:
        desk_shows(client, person)
        data = {"persona": person, "dades_de": person, **data}
    response = desk_post(client, activity, "", data, "?nou=0" if person else "?nou=1")
    if response.status_code != 303:
        return response
    desk_post(client, activity, "material", material)
    desk_post(client, activity, "opcions", options)
    page = client.get(desk_url(activity, "resum")).context
    seen = {"id": page["id"], "vist": page["seen"]}
    return client.post(desk_url(activity, "resum"), seen)


def an_open_course(manager, entry=None, **fields):
    """Curs obert i encara sense sessions: cada prova hi posa les seves. Publicar-lo pel servei en
    demanaria una (RN-M02-62), i això es prova a part."""
    course = a_course(manager, entry, **fields)
    Activity.objects.filter(pk=course.pk).update(status=S.OPEN, published_at=PUBLISHED)
    course.refresh_from_db()
    return course
