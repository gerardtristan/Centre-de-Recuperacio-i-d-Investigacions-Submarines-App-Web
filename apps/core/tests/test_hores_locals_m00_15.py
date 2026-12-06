"""T-M00-15: el nom (`__str__`) dels registres amb data i hora es llegeix en hora local
(Europa/Madrid), no en UTC: a l'administració de Django, als registres i als desplegables. Una
hora d'hivern (UTC+1) i una d'estiu (UTC+2), totes dues a les 00:30 locals del dia següent en UTC.
Objectes sense desar: el nom no ha de tocar la base de dades."""

import datetime

import pytest

from apps.accounts.models import AccountInvitation, EmailLinkRequest, FailedLogin
from apps.activities.models import Activity, Session
from apps.core.models import AuditEntry, GuestLink, SettingVersion
from apps.grants.models import JustificationPackage
from apps.members.models import MemberCard
from apps.website.models import ContactMessage, ContactReason, Page, ScheduledAction

UTC = datetime.UTC
# (moment en UTC, data local, hora local)
MOMENTS = [
    (datetime.datetime(2026, 1, 15, 23, 30, tzinfo=UTC), "2026-01-16", "00:30"),  # hivern
    (datetime.datetime(2026, 7, 15, 22, 30, tzinfo=UTC), "2026-07-16", "00:30"),  # estiu
]


def _dmy(iso):
    year, month, day = iso.split("-")
    return f"{day}/{month}/{year}"


def _cases(moment):
    return [
        (EmailLinkRequest(purpose="reset", created_at=moment), "{d} {t}"),
        (FailedLogin(ip_address="192.0.2.1", created_at=moment), "{d} {t}"),
        (AccountInvitation(person_id=1, created_at=moment), "{d}"),
        (Session(activity=Activity(title="Curs"), starts_at=moment), "{dmy} {t}"),
        (AuditEntry(action="prova", created_at=moment), "{d} {t}:00"),
        (GuestLink(charge_id=1, created_at=moment), "{d}"),
        (SettingVersion(setting_id=1, changed_at=moment), "{d}"),
        (JustificationPackage(application_id=1, generated_at=moment), "{dmy} {t}"),
        (MemberCard(member_id=1, issued_at=moment), "{d}"),
        (ScheduledAction(page=Page(title="Inici"), action="publish", run_at=moment), "{dmy} {t}"),
        (ContactMessage(reason=ContactReason(name="Cursos"), created_at=moment), "{dmy}"),
    ]


@pytest.mark.parametrize(("moment", "day", "time"), MOMENTS, ids=["hivern", "estiu"])
def test_names_show_the_local_date_and_time(moment, day, time):
    for obj, expected in _cases(moment):
        text = expected.format(d=day, t=time, dmy=_dmy(day))
        assert text in str(obj), (type(obj).__name__, str(obj))
