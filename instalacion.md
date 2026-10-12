# Guía de instalación y uso

## Estado actual

El repositorio contiene MySQL, una API REST Flask y una interfaz React en
español. Los tres servicios se ejecutan mediante Docker Compose.

## Requisitos

### Instalación recomendada

- Docker Engine o Docker Desktop.
- Docker Compose v2, disponible mediante `docker compose`.

### Instalación sin Docker

- MySQL 8.4 o una versión compatible de MySQL 8.
- El cliente de línea de comandos `mysql`.
- Python 3.9 o posterior.
- MySQL Workbench es opcional.

## Instalación con Docker

### 1. Configurar el entorno

Desde la raíz del repositorio:

```bash
cp .env.example .env
```

Abre `.env` y reemplaza las contraseñas de ejemplo:

```dotenv
MYSQL_ROOT_PASSWORD=una-clave-root-segura
MYSQL_USER=orquideario
MYSQL_PASSWORD=una-clave-de-aplicacion-segura
MYSQL_PORT=3306
FLASK_SECRET_KEY=una-clave-aleatoria-larga
JWT_SECRET_KEY=otra-clave-aleatoria-larga
COOKIE_SECURE=false
MAX_UPLOAD_MB=8
BACKEND_PORT=5000
FRONTEND_PORT=8080
DOMAIN=tu-dominio.com
```

`FLASK_SECRET_KEY` y `JWT_SECRET_KEY` deben ser claves aleatorias distintas; el
backend no inicia si conservan el valor por defecto. Para generarlas:

```bash
python3 -c "import secrets; print(secrets.token_urlsafe(48))"
```

`DOMAIN` solo se utiliza en el despliegue de producción.

El archivo `.env` no se guarda en Git. Estas credenciales deben utilizarse
únicamente para este proyecto.

Si MySQL local ya utiliza el puerto `3306`, cambia el puerto publicado:

```dotenv
MYSQL_PORT=3307
```

### 2. Construir e iniciar la base de datos

```bash
docker compose up --build -d
```

El primer inicio puede tardar mientras se descarga y configura MySQL. Consulta
el estado y los registros con:

```bash
docker compose ps
docker compose logs -f mysql
```

Cuando los tres servicios aparezcan como `healthy`, la aplicación estará lista.
El mismo comando actualiza una instalación existente y aplica automáticamente
las migraciones pendientes, incluida la captura de progenitores externos.

### 3. Verificar la API y el esquema

```bash
curl http://localhost:8080/api/health
```

La respuesta esperada es:

```json
{"estado":"ok"}
```

```bash
docker compose exec mysql \
  mysql -uorquideario -p orquidearioMAS \
  -e "SHOW TABLES;"
```

MySQL solicitará `MYSQL_PASSWORD`. Si cambiaste `MYSQL_USER`, utiliza ese nombre
en el comando.

### 4. Crear el primer administrador

```bash
docker compose exec backend flask --app wsgi:app create-admin
```

El comando solicita nombre, correo y una contraseña de al menos 10 caracteres.
No existe registro público de usuarios; posteriormente un administrador podrá
crearlos mediante la API.

### 5. Abrir la aplicación

Visita:

```text
http://localhost:8080
```

Inicia sesión con el administrador creado en el paso anterior.

El rol Administrador dispone de la sección **Bitácora**, donde puede consultar
altas, modificaciones y eliminaciones, filtrar por entidad o acción y revisar
los valores anteriores y nuevos de cada campo.

### 6. Abrir una consola SQL

```bash
docker compose exec mysql mysql -uorquideario -p orquidearioMAS
```

Para salir de la consola:

```sql
exit;
```

### Administración del contenedor

Detener los servicios sin borrar datos:

```bash
docker compose stop
```

Volver a iniciarlos:

```bash
docker compose start
```

Detener y retirar los contenedores sin borrar el volumen:

```bash
docker compose down
```

Para eliminar también todos los datos y reconstruir la base desde cero:

```bash
docker compose down -v
docker compose up --build -d
```

> **Advertencia:** `docker compose down -v` elimina permanentemente la base de
> datos almacenada en el volumen.

## Despliegue en producción (VPS con HTTPS)

`compose.prod.yaml` ejecuta los mismos servicios y agrega Caddy como proxy
inverso. Caddy obtiene y renueva automáticamente un certificado de Let's
Encrypt. Solo se publican los puertos 80 y 443; MySQL y Flask quedan
accesibles únicamente dentro de la red de Docker.

### 1. Preparar el servidor y el dominio

- Instala Docker Engine y Docker Compose v2 en el VPS.
- Crea un registro DNS `A` (y `AAAA` si usas IPv6) que apunte el dominio a la
  IP del servidor.
- Abre los puertos 80 y 443 en el firewall.

### 2. Configurar `.env`

```dotenv
DOMAIN=orquideario.ejemplo.mx
COOKIE_SECURE=true
FLASK_SECRET_KEY=clave-aleatoria-generada
JWT_SECRET_KEY=otra-clave-aleatoria-generada
MYSQL_ROOT_PASSWORD=una-clave-root-segura
MYSQL_PASSWORD=una-clave-de-aplicacion-segura
```

Con `COOKIE_SECURE=true` las cookies de sesión solo viajan por HTTPS.

### 3. Iniciar los servicios

```bash
docker compose -f compose.prod.yaml up --build -d
docker compose -f compose.prod.yaml ps
docker compose -f compose.prod.yaml logs -f caddy
```

En los registros de Caddy debe aparecer la obtención del certificado. Después
crea el primer administrador:

```bash
docker compose -f compose.prod.yaml exec backend flask --app wsgi:app create-admin
```

La aplicación quedará disponible en `https://tu-dominio`. Todos los comandos de
administración, respaldo y restauración de esta guía funcionan igual
agregando `-f compose.prod.yaml` después de `docker compose`.

## Backend y MySQL local

Inicia MySQL y crea el entorno Python desde la raíz del repositorio:

```bash
python3 -m venv .venv
.venv/bin/pip install -r backend/requirements-dev.txt
```

Configura el backend y aplica la migración:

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

Flask estará disponible en `http://127.0.0.1:5000`. Las migraciones de
Alembic/Flask-Migrate son la fuente oficial del esquema; `orquideaDDL.sql` queda
como referencia legible.

En otra terminal, inicia React:

```bash
cd frontend
npm install
npm run dev
```

La interfaz de desarrollo estará en `http://localhost:5173`. Vite reenvía
`/api` hacia Flask.

## Conexión mediante MySQL Workbench

Crea una conexión con estos valores:

- Host: `127.0.0.1`
- Puerto: el valor de `MYSQL_PORT`
- Usuario: el valor de `MYSQL_USER`
- Contraseña: el valor de `MYSQL_PASSWORD`
- Esquema predeterminado: `orquidearioMAS`

No es necesario instalar Workbench para ejecutar el proyecto; solamente es una
interfaz opcional para consultar y administrar MySQL.

## Uso del modelo de datos

La información puede registrarse en este orden:

1. Planta individual; su género obligatorio y especie pueden seleccionarse o
   crearse en el mismo formulario.
2. Cruce normal entre una planta madre y una planta padre, o autopolinización
   de tipo `self`.
3. Uno o varios lotes generados por el cruce.
4. Historial de subcultivos de cada lote.
5. Plantas individualizadas que apuntan opcionalmente al lote y al subcultivo
   exacto del que proceden.

No existe una sección separada de Catálogo. Los géneros y especies se crean
desde **Plantas → Nueva planta** y quedan disponibles para registros
posteriores. Los híbridos, cultivares, subespecies, formas, motes, colectores,
números de colecta, ubicaciones, medios de cultivo y responsables existentes se
ofrecen automáticamente como sugerencias.

Desde **Plantas → Administrar taxonomía** se pueden buscar, crear y renombrar
géneros y especies. También se pueden mover especies sin plantas a otro género.
La eliminación se bloquea cuando el registro está en uso. El administrador
muestra el número de relaciones afectadas y conserva el usuario y la fecha de
cada modificación.

Al crear plantas, cruces y lotes, la interfaz propone el número siguiente. Solo
se captura la parte numérica y el sistema agrega `PL-`, `CR-` o `LT-`. Los
subcultivos muestran `S-` y se numeran dentro de su lote. La sugerencia puede
reemplazarse por otro número disponible.

El género de una planta es obligatorio. El nombre híbrido permanece como dato
adicional de identificación; para híbridos sin género determinado puede usarse
un género operativo del catálogo, como el género híbrido aceptado o `Sin
identificar`. El número de colecta se guarda como texto y puede capturarse como
`s/n`.

Si se selecciona un subcultivo de origen, el sistema asigna automáticamente su
lote. No permite combinar un subcultivo con un lote distinto.

Las etapas específicas de subcultivo son `Siembra`, `Protocormo`,
`Graminiforme`, `Brote` y `Órganos`. El medio de cultivo es un campo abierto.

### Consultar el origen y la genealogía de las plantas

La siguiente consulta muestra cada planta, su posible lote de origen y las
plantas que originaron el cruce:

```sql
SELECT
    p.codigo AS planta,
    g.nombre AS genero,
    e.nombre AS especie,
    p.subespecie,
    p.forma,
    p.mote,
    p.colector,
    p.numero_colecta,
    l.codigo AS lote,
    s.numero_subcultivo AS subcultivo,
    c.codigo AS cruce,
    madre.codigo AS planta_madre,
    padre.codigo AS planta_padre
FROM plantas AS p
JOIN generos AS g ON g.id = p.genero_id
LEFT JOIN especies AS e ON e.id = p.especie_id
LEFT JOIN lotes AS l ON l.id = p.lote_origen_id
LEFT JOIN subcultivos AS s ON s.id = p.subcultivo_origen_id
LEFT JOIN cruces AS c ON c.id = l.cruce_id
LEFT JOIN plantas AS madre ON madre.id = c.planta_madre_id
LEFT JOIN plantas AS padre ON padre.id = c.planta_padre_id
ORDER BY p.codigo;
```

### Datos iniciales

El esquema crea los roles `Administrador`, `Editor` y `Consulta`. Los estados
y etapas se presentan como opciones de la aplicación y se guardan directamente
en cada registro.

El primer usuario administrador se crea con el comando `create-admin`. Las
contraseñas se transforman con el generador seguro de Werkzeug y nunca se
guardan como texto.

## Imágenes

En el formulario de planta se puede seleccionar una fotografía JPG, PNG o WebP.
El límite predeterminado es 8 MB y puede cambiarse con `MAX_UPLOAD_MB`. Las
imágenes se conservan en el volumen Docker `plant_images`, se muestran como
miniaturas en Plantas y a mayor tamaño dentro del detalle.

`docker compose down` conserva las fotografías. El comando
`docker compose down -v` elimina tanto la base de datos como el volumen de
imágenes.

## Copias de seguridad con Docker

Crear un respaldo:

```bash
docker compose exec -T mysql sh -c \
  'mysqldump -uroot -p"$MYSQL_ROOT_PASSWORD" orquidearioMAS' \
  > respaldo_orquideario.sql
```

Restaurar un respaldo:

```bash
docker compose exec -T mysql sh -c \
  'mysql -uroot -p"$MYSQL_ROOT_PASSWORD" orquidearioMAS' \
  < respaldo_orquideario.sql
```

Antes de restaurar, conserva una copia del estado actual.

## Solución de problemas

### El puerto ya está ocupado

Cambia `MYSQL_PORT` en `.env`, por ejemplo a `3307`, y vuelve a crear el
contenedor:

```bash
docker compose down
docker compose up -d
```

### El esquema no cambia después de editar el SQL

El backend ejecuta `flask db upgrade` al iniciar. Revisa el estado de las
migraciones con:

```bash
docker compose exec backend flask --app wsgi:app db current
docker compose exec backend flask --app wsgi:app db check
```

La migración que introduce `Planta`, `Cruce`, `Lote` y `Subcultivo` convierte
automáticamente los progenitores, cruces, lotes y ejemplares del modelo
experimental anterior. Conserva sus códigos, relaciones, notas, estados y
datos de auditoría siempre que tengan una correspondencia en el modelo nuevo.

### El contenedor no inicia

Revisa que `.env` exista, que las contraseñas no estén vacías y que
`FLASK_SECRET_KEY` y `JWT_SECRET_KEY` no conserven el valor por defecto. Consulta:

```bash
docker compose config
docker compose logs mysql
```

El backend espera automáticamente a que MySQL acepte conexiones TCP antes de
aplicar migraciones. Si una ejecución anterior se interrumpió durante el primer
inicio, normalmente basta con reconstruir y volver a iniciar los servicios sin
borrar el volumen:

```bash
docker compose up --build -d
docker compose ps
```

### El backend muestra «FLASK_SECRET_KEY/JWT_SECRET_KEY no están configuradas»

Define ambas claves en `.env` con valores aleatorios y vuelve a crear el
contenedor con `docker compose up -d`.

### El inicio de sesión muestra «Demasiados intentos» (`429`)

Se superó el límite de 5 intentos por minuto o 20 por hora desde la misma IP.
Espera unos minutos o reinicia el backend, que borra los contadores:

```bash
docker compose restart backend
```

Si el bloqueo afecta a todos los usuarios a la vez, revisa que `TRUSTED_PROXIES`
coincida con el número de proxies: `1` con `compose.yaml` y `2` con
`compose.prod.yaml`.

### Caddy no obtiene el certificado

Comprueba que el dominio resuelva a la IP del servidor, que los puertos 80 y
443 estén abiertos y que ningún otro servicio los ocupe. Consulta los
registros con `docker compose -f compose.prod.yaml logs caddy`.
