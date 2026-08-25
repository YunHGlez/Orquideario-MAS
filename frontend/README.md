# Frontend React

Interfaz en español del Orquideario-MAS, construida con React, Vite y React
Router.

## Funciones

- Inicio de sesión con cookies seguras y CSRF.
- Resumen del inventario.
- Captura de géneros y especies desde el mismo formulario de plantas.
- Identificación por género obligatorio, especie, subespecie, forma, híbrido,
  cultivar, mote, colector y número de colecta.
- Selección opcional del lote y subcultivo de origen de cada planta.
- Sugerencia del siguiente código; el formulario solo solicita su parte numérica.
- Carga de fotografías con miniatura en el listado y vista ampliada en el detalle.
- Progenitores de origen visibles en el listado de plantas.
- Registro de plantas, cruces, lotes y subcultivos.
- Selección independiente de progenitor registrado o externo para cada cruce.
- Registro de autopolinizaciones mediante cruces de tipo `self`.
- Descripción botánica detallada de progenitores que no están en la colección.
- Detalles relacionados de origen y participación genealógica.
- Modificación y eliminación segura de registros.
- Búsqueda y paginación.
- Administración de usuarios según el rol.
- Consulta administrativa de la bitácora de cambios.
- Diseño adaptable para escritorio, tableta y teléfono.
- Identidad gráfica del Orquideario Miguel Ángel Soto y portada Barkeria.

## Desarrollo local

Primero ejecuta Flask en `http://127.0.0.1:5000`. Después:

```bash
cd frontend
npm install
npm run dev
```

Abre `http://localhost:5173`. Vite reenvía automáticamente las solicitudes
`/api` hacia Flask, por lo que no se requiere CORS durante el desarrollo.

## Validación

```bash
npm test
npm run build
```

La compilación queda en `frontend/dist`.

## Docker

El contenedor realiza una compilación de producción con Node y sirve los
archivos mediante Nginx. Nginx reenvía `/api` al servicio `backend`, manteniendo
frontend y cookies bajo el mismo origen.
