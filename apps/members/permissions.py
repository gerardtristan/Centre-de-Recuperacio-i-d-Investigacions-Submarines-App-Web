"""Permís que exigeix cada ruta del 01 (T-M01-37; CA-RP-13; matriu inicial de la 059).

Un sol lloc per declarar què demana cada vista del mòdul. La prova per cel·la
(`apps/members/tests/test_route_permissions.py`) hi compara la resposta real de cada ruta per a
cada rol de la configuració inicial, i falla si apareix una ruta del 01 que no hi és. Les vistes
continuen comprovant el permís amb `permission_required` i els serveis, de nou, al servidor:
aquesta taula no dona ni treu cap accés.

- `PUBLIC`: ruta pública declarada (RN-40; la mateixa llista a `apps/core/tests/test_access.py`).
- `OWN`: àrea del soci amb el compte personal. Cap permís de rol (059, punt 4.2): l'objecte surt
  de la sessió i l'identificador d'un altre dona «no trobat».
- Administració: per a cada mètode, els permisos que calen tots alhora, amb `READ` (qualsevol
  abast, també «Cons.») o `WRITE` (un abast que no sigui només de consulta). Sense permís, la
  vista respon «no trobat» (404), també abans de comprovar el mètode.
"""

PUBLIC = "public"
OWN = "own"
READ, WRITE = False, True

M2 = "core.people.manage"  # de la 00: perfils d'altres persones i els seus comptes personals
P2 = "members.create_in_person"
P3A = "members.requests.view"
P3 = "members.requests.approve_join"
P4 = "members.list"
P5 = "members.edit"
P6 = "members.edit_join_date"
P7 = "members.requests.resolve_change"
P7A = "members.requests.cancel_supplement"
P8 = "members.fees.generate"
P9 = "members.unpaid.mark"
P10 = "members.fees.view"
P11 = "members.export"
P18 = "members.cluber_import.run"
P19 = "members.licence_record.manage"
P21 = "members.card.revoke"
P22 = "members.fees.exempt"
P23 = "members.fees.edit_instalments"  # T-M01-49c (P-413)
P24 = "members.non_members.view"  # RN-M01-109: llistat i fitxa de no soci
P25 = "members.users.contact"  # RN-M01-109: el telèfon i l'adreça d'un no soci
LC3 = "licences.declare_existing"  # del 06: «Ja en té una» (ENC-133)
AJ01 = "settings.section.members"  # ajustos de socis: «Cons.» veu, «Sí» edita (RN-RP-22)
AJ01_2 = "settings.edit.members.membership_types"  # T-M01-52 (P-376)


def _both(*needs):
    """GET i POST demanen el mateix (el permís es comprova abans que el mètode)."""
    return {"GET": needs, "POST": needs}


ROUTES = {
    # --- Públiques ---
    "members:join": PUBLIC,
    "members:card_verify": PUBLIC,
    # --- Àrea del soci (P12 a P16: accions pròpies) ---
    "members:profile": OWN,
    "members:accept_policies": OWN,
    "members:declare_expiry": OWN,
    "members:consent": OWN,
    "members:change_email": OWN,
    "members:birth_date": OWN,
    "members:erase": OWN,
    "members:export_data": OWN,
    "members:fees": OWN,
    "members:fee_detail": OWN,
    "members:fee_instalments": OWN,  # T-M01-49: triar els terminis d'una quota pròpia
    "members:card": OWN,
    "members:card_renew": OWN,
    "members:card_physical": OWN,  # decisió 119: el carnet físic del propi carnet
    "members:change_type": OWN,
    # 079 (RN-M01-93, punt 4): retirar el pas a simpatitzant propi mentre és pendent. Només POST.
    "members:change_type_withdraw": OWN,
    "members:leave": OWN,
    # --- Administració ---
    "administration:cluber_preview": _both((P18, READ)),
    "administration:cluber_undo": _both((P18, WRITE)),  # ENC-001: desfer la importació final
    "administration:join_in_person": _both((P2, WRITE)),
    "administration:join_requests": _both((P3A, READ)),
    "administration:join_request_detail": _both((P3A, READ)),
    "administration:join_approve": _both((P3, WRITE)),
    "administration:join_reject": _both((P3, WRITE)),
    "administration:members_list": _both((P4, READ)),
    "administration:member_detail": _both((P4, READ)),
    # ENC-123: el permís de cada secció (P10, P19, C2…) el torna a comprovar la vista.
    "administration:member_section": _both((P4, READ)),
    "administration:members_export": _both((P11, READ), (P4, READ)),
    "administration:member_edit": _both((P5, WRITE), (P4, READ)),
    # P6 demana P4 sencer: «dades mínimes» no veu la data d'alta.
    "administration:member_join_date": _both((P6, WRITE), (P4, WRITE)),
    # 079 (RN-M01-87): tornar a enviar la invitació del compte personal.
    "administration:member_invite": _both((M2, WRITE), (P4, READ)),
    # 079 (A-21, RN-M01-92): revocar el carnet d'un soci amb motiu.
    "administration:member_card_revoke": _both((P21, WRITE), (P4, READ)),
    # Decisió 119 (punt 6): les comandes de carnet físic, amb P21 (la secretaria).
    "administration:physical_card_orders": _both((P21, WRITE), (P4, READ)),
    "administration:physical_card_delivered": _both((P21, WRITE), (P4, READ)),
    # 081, punt 24 (P-52): restabliment presencial del doble factor del compte personal.
    "administration:member_totp_reset": _both((M2, WRITE), (P4, READ)),
    # 081, punt 16: C1 el comprova el servei (`birth_date.can_check`).
    "administration:member_birth_date_check": _both((P5, WRITE), (P4, READ)),
    # ENC-043: C2 el comprova el servei (`member_edit.can_withdraw_images`).
    "administration:member_images_withdraw": _both((P5, WRITE), (P4, READ)),
    # T-M01-40 (RN-M01-72 i RN-M01-94; 085): eximir o anul·lar una quota des de la fitxa.
    "administration:member_fee_exempt": _both((P22, WRITE), (P4, READ), (P10, READ)),
    "administration:member_fee_cancel": _both((P22, WRITE), (P4, READ), (P10, READ)),
    "administration:member_fee_instalments": _both((P23, WRITE), (P4, READ), (P10, READ)),
    "administration:member_fee_choose_instalments": _both((P23, WRITE), (P4, READ), (P10, READ)),
    "administration:fees": _both((P10, READ)),
    "administration:non_members": _both((P24, READ)),  # RN-M01-109; el POST porta la cerca
    # Sense P24, també l'obre P25 per a qui és a les seves activitats: ho comprova la vista
    # (`non_members.visibility_for`), i cada secció torna a demanar el seu permís.
    "administration:non_member_detail": _both((P24, READ)),
    "administration:non_member_section": _both((P24, READ)),
    "administration:non_member_edit": _both((M2, WRITE), (P24, READ)),
    "administration:fee_mark_unpaid": _both((P9, WRITE)),
    "administration:fee_unmark_unpaid": _both((P9, WRITE)),
    # 079 (A-17, RN-M01-89): marcar com a revisat el pagament d'un soci de baixa.
    "administration:fee_payment_reviewed": _both((P8, WRITE), (P10, READ)),
    # ENC-133 (decisió 134): només porta al formulari del 06, que demana LC3.
    "administration:licence_add": _both((LC3, WRITE), (P4, READ)),
    "administration:licence_edit": _both((P19, WRITE), (P4, READ)),
    "administration:licence_bulk_confirm": _both((P19, WRITE), (P4, READ)),
    "administration:member_requests": _both((P3A, READ)),
    "administration:member_request_detail": {
        "GET": ((P3A, READ),),
        # Resoldre; anul·lar el suplement vençut és a `ACTIONS`.
        "POST": ((P3A, READ), (P7, WRITE)),
    },
    # 075 (RN-M01-83, CA-M01-84): també P4, per veure el nom del soci.
    "administration:member_leave_create": _both((P7, WRITE), (P4, READ)),
    # T-M01-52: tipus de soci; desar demana tots dos permisos (`types.can_edit`).
    "administration:membership_types": {
        "GET": ((AJ01, READ),),
        "POST": ((AJ01, READ), (AJ01_2, WRITE)),
    },
    "administration:membership_type_edit": {
        "GET": ((AJ01, READ),),
        "POST": ((AJ01, READ), (AJ01_2, WRITE)),
    },
}

# Accions d'un POST que no demanen el permís de la ruta sinó **un** dels de la llista (qualsevol).
ACTIONS = {
    # 075 (RN-M01-82, CA-M01-83): P7a o P8 amb edició, a més de P3a per veure la sol·licitud.
    ("administration:member_request_detail", "cancel_supplement"): ((P7A, WRITE), (P8, WRITE)),
}
