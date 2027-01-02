"""L'administració del conjunt «any» (docs/guies/dades-demo-any-administracio.md, apartat 19)."""

import re
from collections import Counter, defaultdict

from django.urls import reverse

from apps.accounts import shortcuts, tabs, work_queue
from apps.activities.models import Attendance
from apps.core import (
    business_settings,
    consents,
    demo_coverage,
    demo_year,
    demo_year_admin,
    notices,
    permission_matrix,
    texts,
)
from apps.core.models import (
    AuditEntry,
    ImportBatch,
    PermissionMatrixVersion,
    Role,
    Setting,
    SettingVersion,
)
from apps.core.permissions import active_role_codes, effective_permissions
from apps.treasury.tests.test_views import client_for

from .year_coherence import (  # noqa: F401 (les troben el CI i la càrrega)
    check_cada_carrec_pagat_te_pagament_i_moviment,
    check_cada_devolucio_te_el_seu_origen,
    check_cada_imatge_correspon_al_que_il_lustra,
    check_cada_peca_es_a_un_sol_lloc_i_disponible,
    check_cada_resultat_ambiental_quadra_amb_les_mesures,
    check_cada_vaixell_es_del_centre_del_lloc_i_a_la_seva_tarifa,
    check_cadascu_paga_el_preu_de_l_activitat,
    check_cadascu_te_el_nivell_la_llicencia_i_l_edat,
    check_cap_activitat_passa_de_l_aforament,
    check_cap_correu_de_debo,
    check_cap_data_fora_del_periode,
    check_cap_imatge_sense_text_ni_repetida,
    check_cap_moviment_en_un_periode_ja_tancat,
    check_el_banc_i_la_caixa_quadren,
    check_el_marge_congelat_es_el_d_ara,
    check_el_material_es_de_qui_hi_va,
    check_el_valid_fins_al_surt_de_l_ultima_quota_pagada,
    check_els_instructors_son_socis_titulats_i_amb_llicencia,
    check_hi_ha_101_socis,
    check_l_historial_de_cada_soci_no_te_forats,
    check_les_despeses_en_ordre_i_a_prop_de_l_activitat,
    check_les_hores_de_voluntariat_son_de_qui_hi_va_anar,
    check_ningu_a_dos_llocs_alhora,
    check_ningu_inscrit_abans_de_l_alta_ni_despres_de_la_baixa,
    check_s_inscriuen_a_temps_i_paguen_abans,
    check_sol_licitud_aprovacio_quota_i_pagament_en_ordre,
)


def _accounts(year):
    """{usuari: compte} dels de la taula 2.1."""
    return {row["Usuari"]: year.get("admin", row["Usuari"]) for row in demo_year.table("2.1")}


def _opens(client, address):
    # «localhost», perquè també val sense l'amfitrió de les proves de Django.
    page = client.get(address, headers={"host": "localhost"})
    if page.status_code in (302, 303) and page["Location"].startswith(address):  # la fitxa pròpia
        page = client.get(page["Location"], headers={"host": "localhost"})
    return page


def check_cada_compte_te_les_seves_dreceres(year):
    """Les de la taula 19.1, en l'ordre; totes surten i la pantalla s'obre. L'Inici, també."""
    written = defaultdict(list)
    for row in demo_year.table("19.1"):
        written[row["Compte"]].append((row["Nom"], row["Pantalla"]))
    accounts = _accounts(year)
    assert set(written) == set(accounts), "un compte sense cap drecera"
    for login, account in accounts.items():
        shown = shortcuts.visible(account, effective_permissions(account))
        assert [(s.name, s.path) for s in shown] == written[login], login
        client = client_for(account)
        home = _opens(client, "/gestio/")
        assert home.status_code == 200, login
        html = home.content.decode()
        for name, address in written[login]:
            assert name.replace("'", "&#x27;") in html, f"{login}: «{name}» no és a l'Inici"
            assert _opens(client, address).status_code == 200, f"{login}: {address}"


def check_cada_compte_te_pestanyes_fixades(year):
    """Les de la taula 19.2: surten amb el títol i la pantalla s'obre."""
    written = defaultdict(list)
    for row in demo_year.table("19.2"):
        written[row["Compte"]].append(demo_year_admin.address_of(year, row["Pantalla"]))
    accounts = _accounts(year)
    assert set(written) == set(accounts), "un compte sense cap pestanya fixada"
    for login, account in accounts.items():
        shown = tabs.pinned(account, effective_permissions(account))
        assert [tab["url"] for tab in shown] == written[login], login
        assert all(tab["title"] for tab in shown), login
        client = client_for(account)
        for address in written[login]:
            assert _opens(client, address).status_code == 200, f"{login}: {address}"


def check_els_ajustos_tenen_historial(year):
    """El valor vigent és el de l'última fila ja en vigor de la taula 19.3; la quota nova encara no
    hi ha entrat, i el tresorer i la junta en tenen l'avís."""
    settings, help_texts = demo_year.tables("19.3")
    saved = [row for row in settings if row["Queda"] == "Desat"]
    now = {row["Ajust"]: row for row in saved if not row["En vigor des de"]}
    for key, row in now.items():
        assert business_settings.get(key, year.today) == demo_year_admin.value_of(row), key
    counts = Counter(SettingVersion.objects.values_list("setting__key", flat=True))
    for key, rows in Counter(row["Ajust"] for row in saved).items():
        assert counts[key] >= rows, key
    for row in saved:
        if row["En vigor des de"]:
            key, new = row["Ajust"], demo_year_admin.value_of(row)
            starts_on = year.day(row["En vigor des de"])
            assert starts_on > year.today, key
            assert business_settings.get(key, year.today) != new, key
            assert business_settings.get(key, starts_on) == new, key
            for login in ("tresorer-demo", "junta-demo"):
                unread = notices.unread(year.get("admin", login))
                name = business_settings.setting_label(key)
                assert unread.filter(text__startswith=name).exists(), f"{login}: cap avís"
    refused = [row for row in settings if row["Queda"] == "Refusat"]
    for row in refused:
        denied = AuditEntry.objects.filter(
            action=business_settings.ACTION_DENIED, field=row["Ajust"],
            actor_account__login=row["Qui"],
        )  # fmt: skip
        assert denied.exists(), row["Ajust"]
    for row in help_texts:
        key = f"dashboard.help_text.{row['Indicador']}"
        assert business_settings.get(key, year.today) == row["Text"], key


def check_cap_interruptor_de_mes(year):
    """Només els de l'ordre, més els que el conjunt ja encenia. Els que es queden apagats
    a propòsit (cobrar el material, còpies del DNI, anonimitzar…) hi són sense cap excepció."""
    allowed = {row["Interruptor"] for row in demo_year.table("19.10")}
    turned_on = {
        setting.key
        for setting in Setting.objects.filter(value_type=Setting.ValueType.BOOLEAN)
        if business_settings.get(setting.key, year.today) and not setting.initial_value
    }
    assert turned_on <= allowed, f"interruptors encesos que no toquen: {turned_on - allowed}"


def check_els_textos_editats(year):
    """19.4 i 19.5: el text vigent és l'últim de la guia, i un de buit torna al de sempre."""
    last = {row["Text"]: row["Contingut"] for row in demo_year.table("19.4")}
    assert "" in last.values(), "falta un text que torni al de sempre"
    for key, written in last.items():
        expected = written.replace("<br>", "\n") or str(texts.text_entry(key).default)
        assert texts.current(key) == expected, key
    for row in demo_year.table("19.5"):
        text = consents.current_text(row["Text"])
        assert text.version >= 2, row["Text"]
        assert text.content.endswith(row["Paràgraf nou"]), row["Text"]


def check_la_matriu_de_permisos_queda_com_abans(year):
    """19.6: la prova i la tornada són una el contrari de l'altra, i la matriu d'ara és la inicial
    amb els canvis de la resta de versions (la web en dona, apartat 14) i cap més."""
    notes = [row["Nota"] for row in demo_year.table("19.6")]
    ours = PermissionMatrixVersion.objects.filter(note__in=notes).order_by("number")
    trial, back = (
        {(c["role"], c["permission"], c[first], c[then]) for c in version.diff}
        for version, (first, then) in zip(
            ours, (("before", "after"), ("after", "before")), strict=True
        )
    )
    assert trial and trial == back
    cells = permission_matrix.initial_cells()
    for version in PermissionMatrixVersion.objects.exclude(note__in=notes).order_by("number"):
        cells |= {(cell["role"], cell["permission"]): cell["after"] for cell in version.diff}
    expected = {key: scope for key, scope in cells.items() if scope is not None}
    assert permission_matrix.current_cells() == expected


def check_l_estructura_te_actius_i_desactivats(year):
    """19.11: cada element queda amb l'últim nom i l'últim estat de la guia."""
    kinds = {"Departament": "department", "Centre": "cost_centre", "Caixa": "treasury_account"}
    last = {}
    for row in demo_year.table("19.11"):
        kind, name = kinds[row["Què"].split()[0]], row["Nom"]
        _name, active = last.get((kind, name), (name.split("/")[-1], True))
        last[kind, name] = (row["Nom nou"] or _name, active and "desactiva" not in row["Què"])
    for (kind, name), expected in last.items():
        found = year.get(kind, name)
        assert (found.name, found.active) == expected, name


def check_cada_compte_te_avisos(year):
    """Per llegir i llegits, i els de la taula 19.7 hi són tots."""
    for login, account in _accounts(year).items():
        assert notices.unread_count(account), f"{login}: cap avís per llegir"
        assert notices.read(account).exists(), f"{login}: cap avís llegit"
    for row in demo_year.table("19.7"):
        account = year.get("admin", row["Per a"])
        assert notices.for_account(account).filter(title=row["Avís"]).exists(), row["Avís"]


def _pending(account, written):
    if written.startswith("cua "):
        return work_queue.sources()[written.removeprefix("cua ")].count(account)
    return sum(found.count() for _part, found in demo_coverage.querysets(written))


def check_cada_compte_troba_feina_en_entrar(year):
    """La taula 19.8: com a mínim, la que s'hi diu, i el compte obre la pantalla on es fa."""
    accounts, missing, clients = _accounts(year), [], {}
    rows = demo_year.table("19.8")
    assert {row["Compte"] for row in rows} == set(accounts), "un compte sense feina"
    for row in rows:
        login, account = row["Compte"], accounts[row["Compte"]]
        if (count := _pending(account, row["Com es compta"])) < int(row["Almenys"]):
            missing.append(f"{login}: {row['Feina']}: {count} de {row['Almenys']}")
        client = clients.setdefault(login, client_for(account))
        if (status := _opens(client, row["On"]).status_code) != 200:
            missing.append(f"{login}: {row['On']} respon {status}")
        key = row["Com es compta"].removeprefix("cua ")
        profiles = [work_queue.PROFILES.get(role, ()) for role in active_role_codes(account)]
        if key != row["Com es compta"] and any(profiles) and key not in sum(profiles, ()):
            missing.append(f"{login}: «{key}» no és a la seva cua")
    assert not missing, "\n".join(missing)


# Una línia que a la demostració no surt, i per què.
NO_ROW = "encara no té cap fila a les guies"
WITHOUT_CASE = {
    Role.Code.COURSES_MANAGER: {
        "homologations": "no té AC26: les porta la secretaria",
        "waiting": NO_ROW,
    },
    Role.Code.INSTRUCTOR: {"no_roll": NO_ROW, "to_assess": NO_ROW},
    Role.Code.HISTORY_DEPARTMENT: {"page_drafts": NO_ROW},
    Role.Code.COMMUNICATIONS_MANAGER: {
        "pages_to_review": "la revisió de pàgines és un interruptor apagat",
    },
}


def check_cada_linia_de_per_fer_ara_te_un_cas(year):
    """MAN-91: el dia de la càrrega, cada línia dels cinc perfils té un cas amb algun compte de la
    demostració, i la seva llista s'obre. Cursos i activitats són una sola línia en dues llistes."""
    roles = (
        Role.Code.COURSES_MANAGER,
        Role.Code.INSTRUCTOR,
        Role.Code.EQUIPMENT_MANAGER,
        Role.Code.COMMUNICATIONS_MANAGER,
        Role.Code.HISTORY_DEPARTMENT,
    )
    found, wrong = defaultdict(list), []
    with demo_year.simulated_clock(
        year.end
    ):  # «propers» i «ja acabades» es compten des d'aquell dia
        for account in _accounts(year).values():
            for role in active_role_codes(account) & set(roles):
                for key in work_queue.PROFILES[role]:
                    line = role, re.sub("_(course|activity)$", "", key)
                    found[line] += [(account, key)] * bool(work_queue.sources()[key].count(account))
    for (role, line), cases in found.items():
        if bool(cases) == (line in WITHOUT_CASE.get(role, {})):
            wrong.append(f"{role}: «{line}»: {len(cases)} casos")
        for account, key in cases[:1]:
            source = work_queue.sources()[key]
            address = reverse(source.route) + source.anchor
            page = client_for(account).get(address, headers={"host": "localhost"}, follow=True)
            if page.status_code != 200:
                wrong.append(f"{role}: {address} respon {page.status_code}")
    assert {role for role, _line in found} == set(roles), "un perfil sense compte"
    assert not wrong, "\n".join(wrong)


def check_les_importacions(year):
    """Una de confirmada i una de desfeta, i cap de Cluber: la que hi ha és només l'origen dels
    socis que ja hi eren el primer dia."""
    batches = ImportBatch.objects.exclude(
        kind=ImportBatch.Kind.CLUBER, created_at__date=demo_year.START
    )
    assert batches.filter(status=ImportBatch.Status.CONFIRMED).exists(), "cap importació"
    assert batches.filter(status=ImportBatch.Status.UNDONE).exists(), "cap de desfeta"
    assert not batches.filter(kind=ImportBatch.Kind.CLUBER).exists(), "n'hi ha una de Cluber"


def check_les_xerrades_d_historia(year):
    """19.9: fetes, del departament d'Història i amb assistents."""
    for row in demo_year.table("19.9"):
        talk = year.get("activity", row["Codi"])
        assert talk.department.name == "Història", row["Codi"]
        assert talk.status in ("done", "closed"), row["Codi"]
        came = Attendance.objects.filter(enrolment__activity=talk, present=True).count()
        assert came >= int(row["Assistents, almenys"]), f"{row['Codi']}: {came} assistents"
