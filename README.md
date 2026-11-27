# FinTrack

Gestor financiero personal con React + TypeScript, FastAPI y SQLAlchemy. Interfaz en español, montos en CLP y diseño adaptable a móviles.

## Inicio rápido en Windows / PowerShell

Necesitas Node.js 22+ y Python 3.11+.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r backend/requirements.txt
npm.cmd install
```

En una terminal, inicia la API:

```powershell
.\.venv\Scripts\python.exe -m uvicorn backend.app:app --reload --host 127.0.0.1 --port 8000
```

En otra terminal, inicia la interfaz:

```powershell
npm.cmd run dev
```

Abre http://127.0.0.1:5173. Documentación interactiva de la API: http://127.0.0.1:8000/docs.

Sin configuración adicional usa SQLite en `fintrack.db`. El botón **Cargar ejemplo** agrega seis meses de movimientos, presupuestos y una deuda; solo está disponible cuando no hay movimientos. Los registros de ejemplo son datos persistentes, no una vista temporal.

## Usar PostgreSQL

Docker Compose inicia PostgreSQL con almacenamiento persistente. Copia `.env.example` a `.env`, cambia la contraseña en ambos valores y luego ejecuta:

```powershell
docker compose up -d
$env:DATABASE_URL = 'postgresql+psycopg://fintrack:TU_CLAVE@localhost:5432/fintrack'
.\.venv\Scripts\python.exe -m uvicorn backend.app:app --reload --host 127.0.0.1 --port 8000
```

Compose lee `.env`; FastAPI lee la variable de entorno `DATABASE_URL` de la terminal. Las tablas se crean al iniciar. Los datos de SQLite no se migran automáticamente.

## Funcionalidades

- Resumen mensual, flujo de seis meses y distribución por categoría.
- Registro y eliminación de ingresos/gastos, búsqueda y filtros.
- Presupuestos recurrentes mensuales; guardar la misma categoría actualiza su límite.
- Registro de saldo de deudas y cuotas, plazo estimado sin intereses.
- Proyección lineal del balance mensual; no incorpora inflación ni intereses.
- Importación CSV atómica con validación de todas las filas y exportación de movimientos filtrados.

El formato CSV requerido está en `examples/movimientos.csv`: `description,amount,kind,category,date`. Usa monto positivo con punto decimal, `income` o `expense`, fecha `AAAA-MM-DD`, separador coma y codificación UTF-8. No se detectan duplicados ni formatos particulares de cada banco. El archivo completo se rechaza si alguna fila es inválida.

## Verificación

```powershell
npm.cmd run build
.\.venv\Scripts\python.exe -m pip install httpx
.\.venv\Scripts\python.exe -m unittest backend.test_app -v
```

## Alcance actual

Primera versión local y de un solo usuario. No tiene autenticación, sincronización bancaria, edición de movimientos, pagos automáticos ni edición/eliminación de deudas. La proyección contempla las cuotas solo si se registran como gastos. No exponer la API a Internet sin agregar autenticación. PostgreSQL está preparado en Compose; las pruebas automatizadas usan SQLite aislado.
