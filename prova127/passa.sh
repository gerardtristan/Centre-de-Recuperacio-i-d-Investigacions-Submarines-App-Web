q() { echo "=== $1: $2"; }
q $1 "proves unitàries"
pytest -q --reuse-db apps/core/tests/test_pwa.py apps/core/tests/test_access.py apps/members/tests/test_policies_079.py apps/accounts/tests || true
q $1 "altres peticions"
pytest -q -s --reuse-db prova127/test_altres_peticions.py || true
q $1 "Chromium complet a la pàgina d'entrada"
: > /tmp/peticions.log
pytest -q -p retard_sw -m e2e --reuse-db --browser-channel chromium apps/core/tests/e2e/test_prova127_favicon.py || true
cat /tmp/peticions.log
for cua in 0.03 0.06 0.1; do
  q $1 "ordre forçat, entrada d'administració, cua $cua"
  : > /tmp/peticions.log
  RETARD_COLA=$cua RETARD_SW=3 pytest -q -p retard_sw -m e2e -n 4 --reuse-db $E2E || true
  grep -E "/entrar/|service-worker|/gestio/ " /tmp/peticions.log
done
q $1 "ordre forçat, clau d'accés"
: > /tmp/peticions.log
RETARD_SW=3 pytest -q -p retard_sw -m e2e --reuse-db apps/core/tests/e2e/test_clau_acces.py || true
grep -E "/entrar/|service-worker" /tmp/peticions.log
