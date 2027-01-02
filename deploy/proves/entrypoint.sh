#!/bin/sh
# Arrencada dels contenidors del servidor de proves (decisions 090 i 099;
# docs/guies/servidor-de-proves-al-portatil.md).
#   carrega  migra i carrega les dades inventades si la base és buida; quan acaba, arrenca la resta.
#   web      serveix amb gunicorn.
#   worker   la cua de tasques (correus i tasques periòdiques).
set -eu

case "${1:-web}" in
  carrega)
    python manage.py migrate --noinput
    codi=0
    python manage.py seed_demo_data --conjunt any || codi=$?
    case "$codi" in
      0)
        python manage.py shell -c "import deploy.proves.credencials as c; c.envia()" \
          || echo "AVÍS: no s'ha pogut enviar a la bústia el correu amb els accessos (arrenca.cmd també els mostra)."
        ;;
      3)  # HAS_DATA, a seed_demo_data.py
        echo "La base ja té dades: no es carreguen dades inventades."
        # La contrasenya curta (local/demo.env) també val per als comptes inventats d'abans.
        python manage.py posa_contrasenya_demo
        ;;
      *)
        # La càrrega va en una sola transacció: si falla, la base queda buida, mai a mitges.
        echo "LA CÀRREGA DE LES DADES INVENTADES HA FALLAT (codi $codi). No han quedat dades a mitges."
        if [ "$codi" -eq 137 ]; then echo "El codi 137 vol dir que s'ha acabat la memòria."; fi
        exit "$codi"
        ;;
    esac
    ;;
  web)
    exec gunicorn config.wsgi:application --bind 0.0.0.0:8000 --workers "${GUNICORN_WORKERS:-2}" \
      --threads "${GUNICORN_THREADS:-1}" \
      --access-logfile - --forwarded-allow-ips '*'
    ;;
  worker)
    exec python manage.py procrastinate worker
    ;;
  *)
    exec "$@"
    ;;
esac
