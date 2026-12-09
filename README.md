# Sistema de Gobernanza y Auditoría de SLA

Este sistema permite la gestión de Acuerdos de Nivel de Servicio (SLA), Sistemas IT, el registro de incidentes de caída y el cálculo automático de auditorías mensuales con penalizaciones.

## Requisitos
- Python 3.12+
- Dependencias instaladas en `.\.venv\` (py4web, pydal, pytest)

## Instrucciones de Ejecución

1. **Inicializar datos de prueba (Seed):**
   ```powershell
   .\.venv\Scripts\python.exe -m apps.sla_auditoria.seed_data
   ```

2. **Ejecutar la aplicación:**
   ```powershell
   .\.venv\Scripts\python.exe -m py4web run apps
   ```
   - Acceder en: `http://127.0.0.1:8000/sla_auditoria`

3. **Ejecutar pruebas:**
   ```powershell
   .\.venv\Scripts\python.exe -m pytest
   ```

## Credenciales para la Defensa

| Rol | Email | Password |
| :--- | :--- | :--- |
| Admin TI | `admin@sla.local` | `Admin123!` |
| Auditor | `auditor@sla.local` | `Auditor123!` |
| Gerente | `gerente@sla.local` | `Gerente123!` |

## Estructura del Proyecto
- `apps/sla_auditoria/`: Aplicación principal (MVC)
  - `controllers.py`: Rutas y lógica de negocio.
  - `models.py`: Esquema de Base de Datos.
  - `sla_engine.py`: Motor de cálculo matemático puro (TDD).
  - `templates/`: Vistas HTML (YATL).
  - `static/css/styles.css`: Estilos BEM.
- `tests/`: Suite de pruebas unitarias y de integración.
