q() { echo "=== $1: $2"; }
q $1 "proves unitàries"
pytest -q --reuse-db apps/core/tests/test_pwa.py apps/members/tests/test_policies_079.py apps/accounts/tests || true
q $1 "altres peticions"
pytest -q -s --reuse-db prova127/test_altres_peticions.py || true
q $1 "ordre forçat, entrada d'administració"
: > /tmp/peticions.log
RETARD_SW=3 pytest -q -p retard_sw -m e2e -n 4 --reuse-db $E2E || true
grep -c "ESBORRADA" /tmp/peticions.log; grep "service-worker" /tmp/peticions.log
grep -E "/entrar/" /tmp/peticions.log | head -40
q $1 "ordre forçat, clau d'accés"
: > /tmp/peticions.log
RETARD_SW=3 pytest -q -p retard_sw -m e2e --reuse-db apps/core/tests/e2e/test_clau_acces.py || true
grep -v static /tmp/peticions.log
q $1 "clau d'accés, el codi triga 1 segon"
: > /tmp/peticions.log
RETARD_CODI=1 pytest -q -p retard_sw -m e2e --reuse-db apps/core/tests/e2e/test_clau_acces.py || true
grep -v static /tmp/peticions.log
