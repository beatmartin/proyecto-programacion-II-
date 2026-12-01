# Persistencia SQLite, SQLAlchemy ORM y Servicios Transaccionales

## Arquitectura de persistencia e integridad referencial
La capa de persistencia (`database/`) está desacoplada de las reglas de negocio (`domain/`) y administra el almacenamiento en SQLite (`estacionamiento.db`) mediante SQLAlchemy 2.0:
- **Motor y sesiones (`connection.py`):** Configura el *engine* SQLite y activa la validación estricta de claves foráneas en cada conexión mediante el evento `PRAGMA foreign_keys=ON`. Provee `SessionLocal` y la función `inicializar_bd()` para crear el esquema automáticamente.
- **Modelos ORM (`models.py`):** Define cuatro tablas relacionales: `vehiculos` (`VehiculoModel`), `estadias` (`EstadiaModel`), `suscripciones` (`SuscripcionModel`) y `pagos` (`PagoModel`). Se aplican las siguientes restricciones a nivel de motor de base de datos:
  - Unicidad en `vehiculos.patente` (`unique=True`).
  - Índice único parcial en `estadias` (`uq_estadia_activa` sobre `vehiculo_id` donde `fecha_salida IS NULL`), impidiendo a nivel de SQLite que un mismo vehículo tenga dos estadías abiertas simultáneamente.
  - Restricción de verificación en `pagos` (`ck_pago_origen`: `(estadia_id IS NULL) != (suscripcion_id IS NULL)`), garantizando que cada pago pertenezca exclusivamente a una estadía o a una suscripción, nunca a ambas ni a ninguna.
- **Repositorios (`repositories.py`):** Encapsula las consultas CRUD utilizando `select()` y carga ansiosa (`joinedload`) para evitar errores de sesión cerrada (`DetachedInstanceError`) al pasar objetos ORM hacia la capa de presentación.

## Manejo de transacciones atómicas (`services/`)
La capa de servicios (`VehiculoService`, `SuscripcionService` y `EstacionamientoService`) orquesta el dominio y los repositorios asegurando atomicidad mediante bloques `try / except` con `session.commit()` y `session.rollback()`:
- **Ingreso y validación de suscripción (`EstacionamientoService.registrar_ingreso`):** Verifica que el vehículo exista y no tenga una estadía activa. Si cuenta con una suscripción vigente al momento del ingreso, asigna automáticamente la modalidad `Mensual`; en caso contrario, si se intenta seleccionar `"mensual"`, lanza un `ValueError`.
- **Contratación de suscripción (`SuscripcionService.contratar_suscripcion`):** Inserta la suscripción, ejecuta `session.flush()` para obtener su `id` sin cerrar la transacción, crea el `PagoModel` asociado con la fecha actual de registro (`datetime.now()`) y confirma ambas operaciones con un único `session.commit()`. Ante cualquier error, `session.rollback()` revierte toda la transacción.
- **Cierre de estadía y cobro (`EstacionamientoService.registrar_salida`):** Reconstruye la entidad `Estadia` para calcular el monto de forma polimórfica (`estadia_dominio.finalizar()`). Si el monto cobrado es mayor a `$0`, inserta el registro en `pagos` y confirma junto con el cierre de la estadía en un solo `session.commit()`. Si la estadía está cubierta por una suscripción vigente (`monto_cobrado == 0`), cierra la estadía sin generar un segundo pago.

## Evidencia de casos de prueba (Casos 6 y 7)

| Caso | Escenario probado | Resultado esperado | Resultado obtenido | Evidencia |
| --- | --- | --- | --- | --- |
| **Caso 6: Rechazo de doble ingreso simultáneo** | Intentar registrar el ingreso de un vehículo que ya posee una estadía activa (`fecha_salida IS NULL`), además de validar reglas adicionales como patente duplicada o suscripción superpuesta. | El sistema rechaza la operación con `ValueError` (respaldado por `EstadiaRepository.obtener_activa_por_vehiculo()` y el índice `uq_estadia_activa`), sin duplicar registros. | Se muestra alerta descriptiva en la UI y no se inserta una segunda estadía abierta en `estadias`. Validado también por `test_doble_ingreso_se_rechaza`. | `docs/evidencia_caso6_doble_ingreso.png` *(pendiente de captura UI)* |
| **Caso 7: Persistencia entre reinicios y atomicidad de cobro** | Registrar vehículos, suscripciones y estadías con cobro, cerrar completamente `main.py` y volver a ejecutar la aplicación. | Todos los registros de vehículos, estadías activas/finalizadas, pagos y reportes deben conservarse íntegros en `estacionamiento.db`. | Al reiniciar el sistema, los datos y totales recaudados se cargan intactos desde SQLite sin pérdida ni inconsistencias. | `docs/evidencia_caso7_persistencia_reinicio.png` *(pendiente de captura UI)* |

## Limitaciones
- **Concurrencia de escritura:** Al utilizar SQLite como archivo local (`estacionamiento.db`), el sistema está diseñado para una única instancia de escritorio y no soporta múltiples cajas escribiendo concurrentemente en red.
- **Migraciones de esquema:** `Base.metadata.create_all()` crea tablas nuevas si no existen, pero no aplica alteraciones automáticas (`ALTER TABLE`) sobre una base de datos previa; ante cambios en restricciones o columnas se requiere regenerar `estacionamiento.db`.