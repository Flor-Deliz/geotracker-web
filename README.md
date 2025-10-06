Aplicación web para registrar y visualizar la geoposición de celulares en tiempo real.
## Estructura
- `app.py`               Backend Flask (API + estáticos)
- `static/`              Frontend (index.html, track.html, etc.)
- `deploy/`              Archivos de despliegue (systemd + Nginx)
- `devices/`             Datos locales (NO se versionan)

## Despliegue rápido
- Python 3.10+, Flask, Gunicorn, Nginx
- Ver `deploy/` para los archivos de servicio y site
