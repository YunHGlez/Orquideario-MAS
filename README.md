# Orquideario-MAS

Base de datos e interfaz gráfica para administrar los cultivos de un
orquideario.

El sistema incluye MySQL, una API Flask y un frontend React en español.
La interfaz utiliza la identidad gráfica del Orquideario Miguel Ángel Soto
(FC UNAM) y una fotografía de Barkeria en la pantalla de acceso.

## Base de datos

El esquema MySQL registra:

- Identificación botánica por género obligatorio, especie, subespecie, forma,
  híbrido, cultivar y mote.
- Alta de géneros y especies directamente desde el formulario de plantas.
- Administración segura y auditada de géneros y especies dentro de Plantas.
- Códigos secuenciales sugeridos con prefijos `PL`, `CR`, `LT` y `S`.
- Fotografías de plantas almacenadas en un volumen persistente.
- Plantas individuales que pueden actuar como madre o padre.
- Cruces dirigidos con plantas existentes o progenitores externos documentados.
- Autopolinizaciones registradas como cruces de tipo `self`.
- Varios lotes por cruce y varias plantas originadas por lote.
- Historial cronológico de subcultivos por lote y origen exacto de cada planta.
- Progenitores de origen visibles directamente en el listado de plantas.
- Bitácora administrativa de altas, modificaciones y eliminaciones.
- Usuarios con roles y datos de auditoría.

### Inicio rápido con Docker

1. Crea el archivo local de configuración:

   ```bash
   cp .env.example .env
   ```

2. Cambia las contraseñas de `.env`.

3. Construye las imágenes e inicia MySQL, Flask y React:

   ```bash
   docker compose up --build -d
   ```

4. Comprueba la instalación:

   ```bash
   curl http://localhost:8080/api/health
   ```

5. Crea el primer administrador:

   ```bash
   docker compose exec backend flask --app wsgi:app create-admin
   ```

Abre `http://localhost:8080` para utilizar la aplicación. MySQL queda disponible
en `localhost:3306` y Flask también puede consultarse directamente en
`localhost:5000`. El contenedor del backend aplica automáticamente las
migraciones y crea los roles iniciales.

Para actualizar una instalación existente use nuevamente
`docker compose up --build -d`. La migración conserva los cruces actuales y
permite capturar cada madre o padre como planta registrada o como referencia
botánica externa.

El esquema SQL es una referencia legible del dominio. Flask-Migrate/Alembic es
la fuente oficial para crear y actualizar la base de datos.

Consulta la [guía de instalación y uso](instalacion.md) para configurar el
puerto, utilizar MySQL local o Workbench, administrar los contenedores, entender
el flujo de los datos y crear copias de seguridad.

La documentación técnica de autenticación, rutas y desarrollo se encuentra en
[backend/README.md](backend/README.md). Consulta [frontend/README.md](frontend/README.md)
para el desarrollo y compilación de la interfaz.
