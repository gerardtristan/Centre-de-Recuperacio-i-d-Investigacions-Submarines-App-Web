"""Ampliació de les dades de demostració (MILLORES C4): més socis en cada estat, persones que no
ho són, catàleg, llocs i titulacions, i la guia amb els comptes. Només dades inventades."""

from io import StringIO
from pathlib import Path

import pytest
from django.core.management import call_command
from django.test import override_settings

from apps.accounts.models import Account
from apps.activities.models import (
    Activity,
    CertificationAgency,
    CertificationLevel,
    DiverCertification,
    Enrolment,
    EnvironmentalResult,
    OutingType,
    Place,
    TrainingCatalogueEntry,
)
from apps.core.management.commands.seed_demo_data import PASSWORD
from apps.core.models import Person
from apps.members import demo_rich
from apps.members.models import Member

pytestmark = pytest.mark.django_db
DEV = override_settings(SETTINGS_MODULE="config.settings.dev", DEBUG=True)
GUIDE = Path(__file__).parents[3] / "docs" / "guies" / "dades-demo.md"


@pytest.fixture
def output(tmp_path):
    out = StringIO()
    with DEV:
        call_command("seed_demo_data", "--cluber-file", str(tmp_path / "cluber.csv"), stdout=out)
    return out.getvalue()


def test_the_ages_depend_only_on_the_seed():
    assert demo_rich.ages(1954) == demo_rich.ages(1954)
    assert demo_rich.ages(1954) != demo_rich.ages(7)
    assert len(demo_rich.ages(1954)) == len(demo_rich.MEMBERS)


def test_the_rich_demo_data(output):
    """Una sola ordre: el seed tarda uns minuts i aquí es comprova tot el que afegeix."""
    S = Member.Status
    assert Member.objects.get(person__contact_email="aina.escorpora@example.org").status == S.ACTIVE
    states = {m.status for m in Member.objects.all()}
    assert {S.ACTIVE, S.PENDING, S.UNPAID, S.LEFT} <= states
    guests = Person.objects.filter(id_document_number__startswith="PROVAN")
    assert guests.count() == len(demo_rich.NON_MEMBERS)
    assert not Member.objects.filter(person__in=guests).exists()
    assert "socis més" in output and "no són sòcies" in output
    for person in Person.objects.all():  # tot és inventat
        assert person.contact_email == "" or person.contact_email.endswith("@example.org")
        assert person.id_document_number == "" or person.id_document_number.startswith("PROVA")

    certifications = DiverCertification.objects.all()
    assert {DiverCertification.Source.DECLARED, DiverCertification.Source.IMPORTED} <= {
        c.source for c in certifications
    }
    assert certifications.filter(verified_at__isnull=False).exists()
    assert certifications.filter(verified_at__isnull=True).exists()
    assert certifications.filter(speciality__isnull=False).exists()
    assert len({c.agency_id for c in certifications if c.agency_id}) >= 2
    assert certifications.filter(person__member__isnull=True).exists()  # d'una persona no sòcia
    assert CertificationAgency.objects.count() >= 3 and CertificationLevel.objects.count() >= 7
    assert TrainingCatalogueEntry.objects.filter(name__startswith="Bussejador").count() == 3
    assert TrainingCatalogueEntry.objects.filter(kind="speciality").count() >= 4
    assert Place.objects.count() >= 8
    assert OutingType.objects.filter(name__startswith="Bateig").exists()

    # Activitats de tots els tipus i estats (MILLORES C4, segona part).
    status = {a.status for a in Activity.objects.filter(title__contains="(prova)")}
    assert status == {s.value for s in Activity.Status} - {Activity.Status.CLOSED}
    kinds = {a.kind for a in Activity.objects.filter(status="done", title__contains="(prova)")}
    assert kinds == {"course", "activity"}
    assert Enrolment.objects.filter(status="waitlisted").exists()
    assert Enrolment.objects.filter(status="pending_payment").exists()
    assert Enrolment.objects.filter(person__in=guests).exists()  # convidats inscrits
    assert EnvironmentalResult.objects.count() >= 2
    assert certifications.filter(source="club_course").count() >= 3  # titulacions del club
    assert Activity.objects.filter(
        title__contains="(prova)", outing_type__name="Bateig de mar (prova)"
    )  # noqa: E501
    assert "activitats" in output and "inscripcions més" in output

    guide = GUIDE.read_text(encoding="utf-8")  # la guia diu tots els comptes
    assert PASSWORD in guide
    for account in Account.objects.all():
        assert account.login in guide, account.login
