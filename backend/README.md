# Backend Flask

API REST del Orquideario-MAS construida con Flask, SQLAlchemy,
Flask-Migrate/Alembic y Flask-JWT-Extended.

## Desarrollo local

Desde la raíz del repositorio:

```bash
python3 -m venv .venv
.venv/bin/pip install -r backend/requirements-dev.txt
```

Configura la conexión y ejecuta las migraciones:

```bash
cd backend
export MYSQL_HOST=127.0.0.1
export MYSQL_USER=orquideario
export MYSQL_PASSWORD='tu-clave'
export FLASK_SECRET_KEY='una-clave-aleatoria-larga'
export JWT_SECRET_KEY='otra-clave-aleatoria-larga'

../.venv/bin/flask --app wsgi:app db upgrade
../.venv/bin/flask --app wsgi:app seed
../.venv/bin/flask --app wsgi:app create-admin
../.venv/bin/flask --app wsgi:app run --debug
```

La API estará disponible en `http://127.0.0.1:5000/api`.

`FLASK_SECRET_KEY` y `JWT_SECRET_KEY` son obligatorias: la aplicación se niega a
iniciar si conservan el valor por defecto `cambiar-en-produccion` (excepto en
las pruebas).

### Variables de entorno

| Variable | Predeterminado | Uso |
|---|---|---|
| `FLASK_SECRET_KEY` | — | Clave de Flask; obligatoria |
| `JWT_SECRET_KEY` | `FLASK_SECRET_KEY` | Firma de los tokens JWT; obligatoria |
| `MYSQL_HOST` | — | Si no se define, se usa SQLite `orquideario-dev.db` |
| `MYSQL_USER`, `MYSQL_PASSWORD`, `MYSQL_DATABASE` | `orquideario`, vacío, `orquidearioMAS` | Conexión a MySQL |
| `DATABASE_URL` | — | URL completa de SQLAlchemy; tiene prioridad sobre `MYSQL_*` |
| `COOKIE_SECURE` | `false` | Envía las cookies solo por HTTPS; `true` en producción |
| `COOKIE_SAMESITE` | `Lax` | Política SameSite de las cookies |
| `JWT_ACCESS_MINUTES` | `30` | Vigencia del token de acceso |
| `JWT_REFRESH_DAYS` | `7` | Vigencia del token de renovación |
| `UPLOAD_FOLDER` | `/app/uploads` | Carpeta de fotografías |
| `MAX_UPLOAD_MB` | `8` | Tamaño máximo de las peticiones |
| `TRUSTED_PROXIES` | `0` | Número de proxies inversos delante de Flask |
| `GUNICORN_WORKERS` | `2` | Procesos de gunicorn en el contenedor |

## Pruebas

Las pruebas usan SQLite en memoria y no modifican MySQL:

```bash
.venv/bin/python -m pytest backend
```

Para comprobar que los modelos no tienen cambios pendientes de migración:

```bash
cd backend
../.venv/bin/flask --app wsgi:app db check
```

## Autenticación

El inicio de sesión establece cookies JWT. La cookie de acceso es HTTP-only.
Para peticiones `POST`, `PATCH`, `PUT` o `DELETE`, el frontend deberá leer la
cookie `csrf_access_token` y enviarla en el encabezado `X-CSRF-TOKEN`.

Ejemplo de inicio de sesión:

```http
POST /api/auth/login
Content-Type: application/json

{
  "correo": "admin@orquideario.local",
  "password": "contraseña"
}
```

La autenticación ofrece:

| Método | Ruta | Uso |
|---|---|---|
| `POST` | `/api/auth/login` | Iniciar sesión |
| `POST` | `/api/auth/refresh` | Renovar el acceso |
| `POST` | `/api/auth/logout` | Cerrar sesión |
| `GET` | `/api/auth/me` | Consultar el usuario actual |
| `GET` | `/api/auth/usuarios` | Listar usuarios; administrador |
| `POST` | `/api/auth/usuarios` | Crear usuario; administrador |
| `PATCH` | `/api/auth/usuarios/:id` | Modificar usuario; administrador |

### Límite de intentos y proxies

`POST /api/auth/login` admite 5 intentos por minuto y 20 por hora por dirección
IP mediante Flask-Limiter. Al superarlos responde `429 Too Many Requests`. El
límite se desactiva en `TestingConfig` (`RATELIMIT_ENABLED = False`).

Para identificar la IP real del cliente, la aplicación usa `ProxyFix` de
Werkzeug y confía en tantos saltos de `X-Forwarded-For` y `X-Forwarded-Proto`
como indique `TRUSTED_PROXIES`:

| Entorno | Valor | Cadena de proxies |
|---|---|---|
| `flask run` directo | `0` | Ninguno |
| `compose.yaml` | `1` | nginx del frontend |
| `compose.prod.yaml` | `2` | Caddy → nginx del frontend |

Un valor mayor al número real de proxies permite que un cliente falsifique su
IP con el encabezado `X-Forwarded-For` y evada el límite. Con `0` detrás de un
proxy, todos los usuarios compartirían el mismo contador.

Los contadores se guardan en memoria de cada proceso de gunicorn: se reinician
al reiniciar el backend y cada proceso cuenta por separado.

## API inicial

Todas las rutas siguientes, excepto `/api/health`, requieren autenticación.
Los roles `Administrador` y `Editor` pueden escribir; `Consulta` solo puede
leer.

| Recurso | Rutas disponibles |
|---|---|
| Salud | `GET /api/health` |
| Bitácora | `GET /api/bitacora`; solo administrador |
| Géneros para formularios | `GET, POST /api/catalogo/generos`; `PATCH, DELETE /api/catalogo/generos/:id` |
| Especies para formularios | `GET, POST /api/catalogo/especies`; `PATCH, DELETE /api/catalogo/especies/:id` |
| Opciones y sugerencias internas | `GET /api/catalogo/opciones` |
| Plantas | `GET, POST /api/plantas`; `GET, PATCH, DELETE /api/plantas/:id` |
| Fotografías | `POST /api/plantas/imagenes`; `GET /api/archivos/plantas/:archivo` |
| Siguiente código | `GET /api/codigos/siguiente/:recurso` |
| Cruces | `GET, POST /api/cruces`; `GET, PATCH, DELETE /api/cruces/:id` |
| Lotes | `GET, POST /api/lotes`; `GET, PATCH, DELETE /api/lotes/:id` |
| Subcultivos | `GET, POST /api/subcultivos`; `GET, PATCH, DELETE /api/subcultivos/:id` |

Los listados principales aceptan `page`, `per_page` y `q`. Las especies pueden
filtrarse con `genero_id`, los lotes con `cruce_id`, las plantas con
`lote_origen_id` y los subcultivos con `lote_id`. Aunque estas rutas conservan
`catalogo` en su URL por compatibilidad, ya no existe una sección Catálogo en
la interfaz: género y especie se crean desde el formulario de Planta.

La bitácora se alimenta automáticamente desde los eventos de la sesión
SQLAlchemy. Conserva entidad, registro, acción, valores anteriores/nuevos,
usuario y fecha. Nunca almacena `password_hash`. Sus filtros aceptan `q`,
`entidad`, `accion`, `usuario_id`, `page` y `per_page`.

Los códigos de plantas, cruces y lotes se normalizan respectivamente como
`PL-001`, `CR-001` y `LT-001`. La parte numérica puede elegirse manualmente; el
endpoint de siguiente código ofrece una sugerencia. Una planta debe tener género
obligatorio y puede completar especie, subespecie, forma, híbrido, cultivar,
mote, colector y número de colecta. El número de colecta se guarda como texto
para admitir valores como `s/n`.

En los cruces, `tipo_cruce` puede ser `normal` o `self`. En un cruce normal,
cada progenitor puede ser una planta registrada o una referencia externa. La
API recibe `madre_tipo` y `padre_tipo` con valor `planta` o `externo`. Para el
segundo caso recibe `madre_externa` o `padre_externo` con género, especie,
híbrido, cultivar, código, procedencia y descripción. La descripción admite
texto botánico extenso; al menos género, especie, híbrido o descripción debe
estar presente. En una autopolinización `self`, la API recibe una planta
registrada en `planta_madre_id` o `planta_padre_id` y la registra como ambos
progenitores.

Los cambios taxonómicos registran usuario y fechas de creación/modificación.
No se elimina un taxón utilizado. Una especie sin plantas puede moverse a otro
género; si tiene plantas, el movimiento se bloquea para evitar combinaciones
incoherentes. Renombrar conserva las relaciones existentes.

La API permite eliminar registros sin relaciones dependientes. Para proteger
la genealogía, no permite eliminar una planta usada en cruces, un cruce con
lotes, un lote que ya tenga plantas o subcultivos, ni un subcultivo utilizado
como origen de una planta.

## Migraciones

Después de modificar modelos:

```bash
cd backend
../.venv/bin/flask --app wsgi:app db migrate -m "Descripción del cambio"
../.venv/bin/flask --app wsgi:app db upgrade
../.venv/bin/flask --app wsgi:app db check
```

La migración generada debe revisarse antes de incorporarla al repositorio.
