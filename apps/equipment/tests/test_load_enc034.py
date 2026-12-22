"""ENC-034 (a): càrrega inicial de l'inventari (T-M03-17; P-M03-G; CA-M03-17; MT13). Només dades
inventades."""

import datetime
from decimal import Decimal

import pytest
from django.core import signing
from django.core.exceptions import ValidationError
from django.http import Http404

from apps.accounts.models import Account
from apps.core.imports import bank_statement
from apps.core.models import AccountRole, AuditEntry, ImportBatch, ImportLine, Person, Role
from apps.core.tests.conftest import make_admin  # noqa: F401 (fixture)
from apps.equipment import imports, inventory
from apps.equipment.models import EquipmentItem, EquipmentType
from apps.equipment.views import _csv
from conftest import CommittedDataTestCase, run_together

pytestmark = pytest.mark.django_db
R = Role.Code
HEADER = "Codi;Tipus;Talla o litres;Data de compra;Propera revisió"


def sheet(*rows, header=HEADER, encoding="utf-8"):
    return "\r\n".join([header, *rows]).encode(encoding)


def token(by, *rows):
    return imports.preview(sheet(*rows), by=by)["token"]


def load(by, *rows, **options):
    return imports.confirm(token(by, *rows), by=by, **options)


def results(by, *rows):
    lines = imports.preview(sheet(*rows), by=by)["lines"]
    return [(line["result"], " ".join(str(text) for text in line["errors"])) for line in lines]


@pytest.fixture
def keeper(make_admin):  # noqa: F811
    return make_admin(R.EQUIPMENT_MANAGER)


def test_a_row_without_type_is_an_error_and_nothing_is_written_before_confirming(keeper):
    """CA-M03-17."""
    preview = imports.preview(
        sheet("A-1;;M;;", "A-2;Jaquet;M;03/02/2021;", ";ampolla;12,5;;01/09/2027"), by=keeper
    )
    first, second, third = preview["lines"]
    assert first["row"] == 2 and first["result"] == "error"
    assert first["errors"] == ["Falta el tipus de material."]
    assert (second["result"], third["result"]) == ("new", "new")
    assert preview["counts"] == {"new": 2, "existing": 0, "error": 1}
    assert preview["types"] == [("Ampolla", 1), ("Jaquet", 1)] and preview["without_code"] == 1
    assert not EquipmentItem.objects.exists() and not ImportBatch.objects.exists()

    assert imports.confirm(preview["token"], by=keeper, exclude_errors=True) == 2
    jacket, tank = EquipmentItem.objects.order_by("pk")
    assert (jacket.code, jacket.size, jacket.purchased_on) == (
        "A-2", "M", datetime.date(2021, 2, 3),
    )  # fmt: skip
    assert (tank.code, tank.litres) == ("MAT-0001", Decimal("12.5"))
    assert tank.next_review_on == datetime.date(2027, 9, 1) and tank.status == "available"
    batch = ImportBatch.objects.get()
    assert (batch.kind, batch.new_count, batch.excluded_count) == ("equipment", 2, 1)
    assert {jacket.import_batch, tank.import_batch} == {batch}
    assert list(batch.lines.order_by("row").values_list("row", "result")) == [
        (2, ImportLine.Result.EXCLUDED),
        (3, ImportLine.Result.NEW),
        (4, ImportLine.Result.NEW),
    ]
    assert inventory.history(tank).get().action == inventory.ITEM_CREATED
    assert AuditEntry.objects.filter(action=imports.LOADED, actor_account=keeper).count() == 1


def test_an_unknown_or_inactive_type_shows_its_name_and_is_not_created(keeper):
    EquipmentType.objects.filter(name="Màscara").update(active=False)
    before = EquipmentType.objects.count()
    unknown, inactive, known = results(
        keeper, "A-1;Trineu inventat;M;;", "A-2;Màscara;;;", "A-3;JAQUET;M;;"
    )
    assert unknown[0] == "error" and "«Trineu inventat»" in unknown[1]
    assert inactive[0] == "error" and "«Màscara»" in inactive[1]
    assert known == ("new", "")
    assert EquipmentType.objects.count() == before


@pytest.mark.parametrize(
    ("row", "text"),
    [
        ("A-1;Ampolla;dotze;;01/09/2027", "litres"),
        ("A-1;Ampolla;12;;", "Falta la data de la propera revisió"),
        ("A-1;Jaquet;;;", "talla"),
        ("A-1;Jaquet;M;2021-02-03;", "«2021-02-03»"),
        ("A-1;Jaquet;M;31/02/2021;", "«31/02/2021»"),
        (f"{'x' * 21};Jaquet;M;;", "20 caràcters"),
        ("MAT-1234567;Jaquet;M;;", "sis xifres"),
        ("A-1;Jaquet;M", "columnes"),
    ],
)
def test_a_wrong_row_says_why(keeper, row, text):
    [(result, reason)] = results(keeper, row)
    assert result == "error" and text in reason


def test_automatic_codes_never_meet_a_code_of_the_file(keeper):
    """Condició del PILOT: el comptador és a 6 i el fitxer porta «MAT-0007»."""
    jacket = EquipmentType.objects.get(name="Jaquet")
    for _number in range(6):
        inventory.create_item(equipment_type=jacket, size="M", by=keeper)
    load(keeper, ";Jaquet;S;;", "mat-0007;Jaquet;M;;", ";Jaquet;L;;")
    loaded = EquipmentItem.objects.filter(import_batch__isnull=False)
    assert dict(loaded.values_list("size", "code")) == {
        "S": "MAT-0008", "M": "mat-0007", "L": "MAT-0009",
    }  # fmt: skip
    after = inventory.create_item(equipment_type=jacket, size="M", by=keeper)
    assert after.code == "MAT-0010"


@pytest.mark.parametrize(
    "excluded",
    [
        ("MAT-0007;Trineu inventat;;;",),  # tipus desconegut
        ("mat-0007;Ampolla;12;;",),  # falta la revisió
        ("MAT-0007;Jaquet;M;;", "MAT-0007;Jaquet;L;;"),  # codi repetit
        ("MAT-0007;Jaquet;M",),  # falten columnes
        (";MAT-0007;Jaquet;M;;",),  # una columna de més al davant
    ],
)
def test_an_automatic_code_never_takes_the_code_of_an_excluded_row(keeper, excluded):
    """Si el prengués, la fila corregida sortiria com a «ja hi és» i la peça no entraria mai."""
    for number in range(1, 7):
        EquipmentItem.objects.create(
            code=f"MAT-{number:04d}", type=EquipmentType.objects.get(name="Màscara")
        )
    load(keeper, *excluded, ";Jaquet;S;;", exclude_errors=True)
    assert EquipmentItem.objects.get(size="S").code == "MAT-0008"
    assert load(keeper, "MAT-0007;Jaquet;M;;") == 1


def test_a_code_with_too_many_digits_does_not_make_the_numbering_jump(keeper):
    load(keeper, "MAT-1234567;Jaquet;M;;", ";Jaquet;S;;", exclude_errors=True)
    assert EquipmentItem.objects.get().code == "MAT-0001"


def test_a_code_repeated_in_the_file_is_an_error_in_all_its_rows(keeper):
    found = results(keeper, "A-1;Jaquet;M;;", "a-1;Jaquet;L;;", "A-2;Jaquet;L;;", ";Jaquet;L;;")
    assert [result for result, _text in found] == ["error", "error", "new", "new"]
    assert "més d'un cop" in found[0][1] and "més d'un cop" in found[1][1]


def test_a_piece_already_in_the_inventory_is_never_overwritten(keeper):
    jacket = EquipmentType.objects.get(name="Jaquet")
    piece = inventory.create_item(equipment_type=jacket, size="M", code="A-1", by=keeper)
    assert load(keeper, "a-1;Ampolla;12;;01/09/2027", "A-2;Jaquet;L;;") == 1
    piece.refresh_from_db()
    assert (piece.type, piece.size, piece.import_batch) == (jacket, "M", None)
    assert ImportBatch.objects.get().duplicate_count == 1


def test_the_same_content_is_not_loaded_twice(keeper):
    """Sense codis, dues càrregues del mateix full duplicarien les peces; tampoc en un altre joc
    de caràcters."""
    row = ";Jaquet;Mà;;"
    waiting = token(keeper, row)
    load(keeper, row)
    for encoding in ("utf-8", "utf-8-sig", "cp1252"):
        with pytest.raises(ValidationError, match="ja s'ha carregat"):
            imports.preview(sheet(row, encoding=encoding), by=keeper)
    with pytest.raises(ValidationError, match="ja s'ha carregat"):
        imports.confirm(waiting, by=keeper)
    assert EquipmentItem.objects.count() == 1


def test_errors_must_be_excluded_on_purpose_and_a_load_needs_a_new_piece(keeper):
    waiting = token(keeper, "A-1;;M;;", "A-2;Jaquet;M;;")
    with pytest.raises(ValidationError, match="files amb error"):
        imports.confirm(waiting, by=keeper)
    with pytest.raises(ValidationError, match="cap peça nova"):
        load(keeper, "A-1;;M;;", exclude_errors=True)
    assert not EquipmentItem.objects.exists() and not ImportBatch.objects.exists()


def test_the_file_is_read_again_when_it_is_confirmed(keeper):
    """Entre la previsualització i la confirmació, algú dona d'alta la mateixa peça."""
    waiting = token(keeper, "A-1;Jaquet;M;;", "A-2;Jaquet;M;;")
    jacket = EquipmentType.objects.get(name="Jaquet")
    inventory.create_item(equipment_type=jacket, size="XL", code="A-1", by=keeper)
    assert imports.confirm(waiting, by=keeper) == 1
    assert EquipmentItem.objects.get(code="A-1").size == "XL"


@pytest.mark.parametrize(
    ("data", "text"),
    [
        (b"", "columnes"),
        (b"\x00\x01\x02", "no és un CSV"),
        (sheet("A-1;Jaquet", header="Codi;Tipus"), "columnes"),
        (sheet(), "cap peça"),
        (sheet('"A-1;Jaquet;M;;'), "no és un CSV"),
        (sheet(*[";Jaquet;M;;"] * (bank_statement.MAX_LINES + 1)), "més de 2000 files"),
    ],
    ids=["buit", "binari", "capçalera", "sense-files", "cometes", "massa-files"],
)
def test_a_file_that_is_not_the_template_is_refused(keeper, data, text):
    with pytest.raises(ValidationError, match=text):
        imports.preview(data, by=keeper)


def test_the_token_is_of_one_person_and_expires(keeper, make_admin, monkeypatch):  # noqa: F811
    waiting = token(keeper, "A-1;Jaquet;M;;")
    other = make_admin(R.ADMINISTRATOR)
    for bad, by in ((waiting, other), (waiting + "x", keeper), ("", keeper)):
        with pytest.raises(ValidationError, match="ha caducat"):
            imports.confirm(bad, by=by)
    now = signing.time.time()
    monkeypatch.setattr(signing.time, "time", lambda: now + imports.TOKEN_MAX_AGE + 1)
    with pytest.raises(ValidationError, match="ha caducat"):
        imports.confirm(waiting, by=keeper)
    assert not EquipmentItem.objects.exists()


def test_without_mt13_the_service_is_not_found(make_admin):  # noqa: F811
    treasurer = make_admin(R.TREASURER)
    with pytest.raises(Http404):
        imports.preview(sheet("A-1;Jaquet;M;;"), by=treasurer)
    with pytest.raises(Http404):
        imports.confirm("x", by=treasurer)


def test_a_code_that_looks_like_a_formula_leaves_the_reports_as_text(keeper):
    """Condició del PILOT: el codi es guarda tal com és i la utilitat dels informes, la mateixa de
    la plantilla, el neutralitza. Avui cap informe no treu codis de peça."""
    load(keeper, "=1+1;Jaquet;M;;", "@SUMA;Jaquet;M;;")
    codes = EquipmentItem.objects.order_by("pk").values_list("code")
    text = _csv("prova.csv", ["Codi"], codes).content.decode("utf-8-sig")
    assert text.split() == ["Codi", "'=1+1", "'@SUMA"]


class TestSimultaneous(CommittedDataTestCase):
    """Amb PostgreSQL real i un fil per connexió (vegeu `CommittedDataTestCase`)."""

    def by(self):
        person = Person.objects.create(first_name="Prova", origin="in_person")
        account = Account.objects.create_admin(person, "material.simultani")
        role = Role.objects.get(code=R.EQUIPMENT_MANAGER)
        AccountRole.objects.create(admin_account=account, role=role)
        return account

    def test_two_confirmations_at_once_make_one_load(self):
        by = self.by()
        waiting = token(by, ";Jaquet;M;;", ";Jaquet;L;;")

        def confirm():
            try:
                return imports.confirm(waiting, by=by)
            except ValidationError as error:
                return error.messages[0]

        results = run_together([confirm, confirm])
        assert sorted(map(str, results))[0] == "2" and "ja s'ha carregat" in str(results)
        assert EquipmentItem.objects.count() == 2 and ImportBatch.objects.count() == 1

    def test_a_load_and_a_new_piece_at_once_do_not_share_a_code(self):
        by = self.by()
        waiting = token(by, *[f";Jaquet;{size};;" for size in range(30)])
        jacket = EquipmentType.objects.get(name="Jaquet")

        def create():
            return inventory.create_item(equipment_type=jacket, size="M", by=by)

        run_together([lambda: imports.confirm(waiting, by=by), create])
        codes = set(EquipmentItem.objects.values_list("code", flat=True))
        assert codes == {f"MAT-{number:04d}" for number in range(1, 32)}
