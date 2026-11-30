# Diseno POO del dominio

## Encapsulamiento
Todas las entidades (`Vehiculo`, `Estadia`, `Suscripcion`, `Pago`) guardan su estado en atributos privados con doble guion bajo (`__patente`, `__monto`, etc.) y los exponen mediante `@property`. Los setters validan: la patente se normaliza a mayusculas y debe cumplir el formato chileno ABCD12 o AB1234; responsable y contacto no pueden quedar vacios; los montos deben ser enteros mayores o iguales a 0; las fechas deben ser `datetime`. Los atributos que no deben cambiar tras crear el objeto (`id`, `fecha_termino`, `estadia_id`, `suscripcion_id`) solo tienen getter.

## Jerarquia de cobro y polimorfismo
`ModalidadCobro` es una clase abstracta (`abc.ABC`) con el metodo abstracto `calcular_monto(fecha_ingreso, fecha_salida)`. Las subclases `PorMinuto`, `Diaria` y `Mensual` lo implementan con su propia regla. `Estadia` guarda un objeto `ModalidadCobro` y delega en el: no contiene ningun `if` sobre el tipo de modalidad, por lo que agregar una modalidad nueva no obliga a modificar `Estadia`.

| Modalidad | Tarifa | Regla |
| --- | --- | --- |
| PorMinuto | $30 por minuto | Fraccion de minuto se redondea hacia arriba, minimo 1 minuto |
| Diaria | $12.000 por dia | Bloques de 24 horas desde el ingreso, fraccion cuenta como dia completo, minimo 1 dia |
| Mensual | $45.000 por 30 dias | Se paga al contratar; estadias iniciadas durante la vigencia cuestan $0 |

El redondeo hacia arriba usa `divmod` entre `timedelta`, es decir aritmetica exacta, sin `float` ni `math.ceil`.

## Reglas de suscripcion
Una suscripcion dura 30 dias desde `fecha_inicio` y esta vigente en el intervalo `[inicio, termino)`. Una estadia queda cubierta si su ingreso ocurre dentro de ese intervalo (`cubre_ingreso`). `se_superpone_con` permite a la capa de persistencia rechazar suscripciones superpuestas de una misma patente.

## Diagrama de clases UML
El diagrama del dominio está en `docs/uml_dominio.md` (Mermaid) y refleja la estructura implementada en `domain/`: la jerarquía `ModalidadCobro` → `PorMinuto` / `Diaria` / `Mensual`, las entidades `Vehiculo`, `Estadia`, `Suscripcion` y `Pago` con sus atributos privados y propiedades, y las relaciones entre ellas. El diagrama de la capa de persistencia y los servicios está en `docs/uml_persistencia_servicios.md`.

## Integracion con otros modulos
`Estadia.modalidad` y `Suscripcion.modalidad` devuelven el nombre en texto ("minuto", "diaria", "mensual"), que es lo que consumen `processing/` y la interfaz. `ModalidadCobro.desde_nombre()` convierte ese texto en el objeto correspondiente, util para Carlos al reconstruir entidades desde la base de datos.

## Casos de verificación 1 al 5

Pruebas automáticas: `tests/test_casos_1_5.py`. Cada caso reproduce un ejemplo de `seed.py` con fechas fijas, usando los servicios reales sobre una base SQLite temporal. Resultado: `python -m unittest discover -s tests -t .` → **67 pruebas, todas correctas** (12 corresponden a estos cinco casos).

| Caso | Escenario | Resultado esperado | Resultado obtenido | Prueba |
| --- | --- | --- | --- | --- |
| **1. Cobro por minuto** | Vehículo `ABCD14` permanece 1 min 10 s con modalidad por minuto. | La fracción se redondea hacia arriba: 2 minutos = $60. | $60, un pago registrado. | `TestCaso1PorMinuto` |
| **2. Cobro diario** | Vehículo `BGDA23` permanece 24 h exactas y, en otra estadía, 24 h 1 min. | 24 h = 1 día ($12.000); 24 h 1 min = 2 días ($24.000). | $12.000 y $24.000. | `TestCaso2Diaria` |
| **3. Suscripción vigente** | Vehículo `CDEF34` con suscripción vigente ingresa pidiendo "minuto". | Se asigna **Mensual** automáticamente; la salida cuesta $0 y los $45.000 se cuentan una sola vez, al contratar. | Modalidad `mensual`, salida $0, recaudación mensual $45.000 con 1 pago. | `TestCaso3SuscripcionVigente` |
| **4. Suscripción que vence con el vehículo dentro** | Vehículo `DWTR45` ingresa 1 h antes del término de su suscripción y sale 1 h después. | La estadía se inició en vigencia, por lo que cuesta $0. Un ingreso exactamente en el instante de término ya no está cubierto y vuelve a cobrar por la modalidad elegida. | Salida $0; ingreso en el término cobra por minuto ($300 por 10 min). | `TestCaso4SuscripcionVenceConVehiculoDentro` |
| **5. Estadía activa** | Vehículo `EF1635` ingresa por minuto y aún no sale. | Aparece dentro del recinto, sin monto ni pago; no admite un segundo ingreso; al salir se cobra la permanencia. | Sin monto ni pago mientras está activa; segundo ingreso rechazado con `ValueError`; salida a los 18 min cobra $540. | `TestCaso5EstadiaActiva` |

### Qué demuestran respecto del diseño POO

- **Polimorfismo (casos 1, 2 y 3):** `Estadia` no pregunta qué modalidad tiene; llama a `calcular_monto()` y cada subclase de `ModalidadCobro` aplica su regla.
- **Aritmética exacta (casos 1 y 2):** el redondeo hacia arriba usa `divmod` entre `timedelta`, por lo que 24 h exactas no generan un segundo día por errores de punto flotante.
- **Intervalo semiabierto `[inicio, término)` (caso 4):** la suscripción incluye su instante de inicio y excluye el de término, regla compartida por `Suscripcion.esta_vigente` y `processing.filtros`.
- **Encapsulamiento (caso 5):** una estadía activa solo expone `monto` y `fecha_salida` por lectura; únicamente `finalizar()` los establece, y consultar `calcular_monto()` no cierra la estadía.
