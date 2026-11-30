# Diseño POO del dominio

Responsable: Patricio Salazar (`@PatricioSalazar33`).

## 1. Encapsulamiento

Todas las entidades (`Vehiculo`, `Estadia`, `Suscripcion`, `Pago`) guardan su estado en atributos privados con doble guion bajo (`__patente`, `__monto`, etc.) y los exponen mediante `@property`. Los setters validan:

- La patente se normaliza a mayúsculas y debe cumplir el formato chileno `ABCD12` o `AB1234`.
- Responsable y contacto no pueden quedar vacíos.
- Los montos deben ser enteros: mayores o iguales a 0 en `Estadia` y `Pago`, y mayores a 0 en `Suscripcion`.
- Las fechas deben ser `datetime`. La fecha de ingreso de una estadía cerrada no puede ser posterior a su salida.

Los atributos que no deben cambiar tras crear el objeto (`id`, `estadia_id`, `suscripcion_id`) solo tienen getter. `Estadia.fecha_salida` y `Estadia.monto` tampoco tienen setter: se fijan al cerrar la estadía con `finalizar()` o, al reconstruir una estadía ya cerrada, desde el constructor (que también valida el monto recibido).

### Tarifas privadas

Cada modalidad guarda su tarifa en un atributo privado `__tarifa`, definido en la clase base `ModalidadCobro` y validado por el setter de la propiedad `tarifa`: debe ser un entero positivo (se rechazan cero, negativos, decimales, texto y booleanos). Las subclases solo fijan el valor por defecto en su constructor (`PorMinuto(tarifa=30)`, `Diaria(tarifa=12000)`, `Mensual(tarifa=45000)`) y lo delegan en `super().__init__`.

Antes la tarifa era una constante pública de clase (`TARIFA`), que cualquier módulo podía leer o reemplazar con un valor inválido. Con el atributo privado, el único camino para cambiarla es el setter, que valida, y un valor rechazado no altera el que ya estaba guardado.

La fecha de término de una `Suscripcion` se deriva de su inicio (30 días): al cambiar `fecha_inicio`, el término se recalcula.

## 2. Jerarquía de cobro y polimorfismo

`ModalidadCobro` es una clase abstracta (`abc.ABC`) con el método abstracto `calcular_monto(fecha_ingreso, fecha_salida)`. Las subclases `PorMinuto`, `Diaria` y `Mensual` lo implementan con su propia regla. `Estadia` guarda un objeto `ModalidadCobro` y delega en él: no contiene ningún `if` sobre el tipo de modalidad, por lo que agregar una modalidad nueva no obliga a modificar `Estadia`.

| Modalidad | Tarifa por defecto | Regla |
| --- | --- | --- |
| `PorMinuto` | $30 por minuto | La fracción de minuto se redondea hacia arriba; mínimo 1 minuto. |
| `Diaria` | $12.000 por día | Bloques de 24 horas desde el ingreso; la fracción cuenta como día completo; mínimo 1 día. |
| `Mensual` | $45.000 por 30 días | Se paga al contratar; las estadías iniciadas durante la vigencia cuestan $0. |

El redondeo hacia arriba usa `divmod` entre `timedelta`, es decir, aritmética exacta, sin `float` ni `math.ceil`.

## 3. Reglas de suscripción

Una suscripción dura 30 días desde `fecha_inicio` y está vigente en el intervalo `[inicio, término)`. Una estadía queda cubierta si su ingreso ocurre dentro de ese intervalo (`cubre_ingreso`). `se_superpone_con` permite a la capa de persistencia rechazar suscripciones superpuestas de una misma patente.

## 4. Diagramas de clases UML

- `docs/uml_dominio.md`: jerarquía `ModalidadCobro` → `PorMinuto` / `Diaria` / `Mensual` y las entidades `Vehiculo`, `Estadia`, `Suscripcion` y `Pago`, con tipos, atributos privados, propiedades y relaciones.
- `docs/uml_repositorios_interfaz.md`: los cuatro repositorios de `database/repositories.py` y la jerarquía de la interfaz (`EstacionamientoApp`, `PaginaDesplazable` y las cuatro pestañas).
- `docs/uml_persistencia_servicios.md`: modelos ORM y servicios transaccionales.

## 5. Integración con otros módulos

`Estadia.modalidad` y `Suscripcion.modalidad` devuelven el nombre en texto (`"minuto"`, `"diaria"`, `"mensual"`), que es lo que consumen `processing/` y la interfaz. `ModalidadCobro.desde_nombre()` convierte ese texto en el objeto correspondiente, útil para reconstruir entidades desde la base de datos.

## 6. Casos de verificación 1 al 5

Pruebas automáticas: `tests/test_casos_1_5.py` (12 pruebas) y `tests/test_dominio.py`. Cada caso usa fechas fijas y los servicios reales sobre una base SQLite temporal. Resultado: `python -m unittest discover -s tests -t .` → **77 pruebas, todas correctas**.

| Caso | Escenario | Resultado esperado | Resultado obtenido | Prueba |
| --- | --- | --- | --- | --- |
| **1. Ingresar y salir correctamente** | Vehículo `EF1635` ingresa por minuto y sale 18 minutos después. | Mientras está dentro figura en el recinto, sin monto ni pago. Al salir se cobra la permanencia y deja de figurar dentro. | Sin monto ni pago mientras está activo; la salida cobra $540 y registra un pago. | `TestCaso1IngresarYSalirCorrectamente` |
| **2. Fracción de minuto** | Vehículo `ABCD14` permanece 1 min 10 s con modalidad por minuto. | La fracción se redondea hacia arriba: 2 minutos = $60. | $60, un pago registrado. | `TestCaso2PorMinuto` |
| **3. Cobro diario** | Vehículo `BGDA23` permanece 24 h exactas y, en otra estadía, 24 h 1 min. | 24 h = 1 día ($12.000); 24 h 1 min = 2 días ($24.000). | $12.000 y $24.000. | `TestCaso3Diaria` |
| **4. Suscripción vigente cubre la estadía** | Vehículo `CDEF34` con suscripción vigente ingresa pidiendo "minuto". | Se asigna **Mensual** automáticamente; la salida no cobra nada adicional ($0) y los $45.000 se cuentan una sola vez, al contratar. | Modalidad `mensual`, salida $0, recaudación mensual de $45.000 con 1 pago. | `TestCaso4SuscripcionCubreSinSegundoCobro` |
| **5. Suscripción vencida no da cobertura** | Vehículo `DWTR45` ingresa exactamente en el instante de término de su suscripción. | La suscripción vence en `[inicio, término)`, así que ese ingreso ya no está cubierto y se cobra por la modalidad elegida. | Modalidad `minuto`; 10 minutos cobran $300. | `TestCaso5SuscripcionVencidaNoDaCobertura` |

Regla adicional, que no es un caso numerado: si la estadía empezó con la suscripción vigente y esta vence con el vehículo dentro, la salida sigue costando $0 (`TestReglasAdicionales`).

### Qué demuestran respecto del diseño POO

- **Polimorfismo (casos 2, 3 y 4):** `Estadia` no pregunta qué modalidad tiene; llama a `calcular_monto()` y cada subclase de `ModalidadCobro` aplica su regla.
- **Aritmética exacta (casos 2 y 3):** el redondeo hacia arriba usa `divmod` entre `timedelta`, por lo que 24 h exactas no generan un segundo día por errores de punto flotante.
- **Intervalo semiabierto `[inicio, término)` (caso 5):** la suscripción incluye su instante de inicio y excluye el de término, regla compartida por `Suscripcion.esta_vigente` y `processing.filtros`.
- **Encapsulamiento (caso 1):** una estadía activa no tiene monto, y consultar `calcular_monto()` no la cierra; solo `finalizar()` fija la salida y el monto.
- **Tarifas privadas:** `TestTarifasEncapsuladas` comprueba que `TARIFA` ya no existe como atributo público, que las tarifas inválidas se rechazan y que un valor rechazado no cambia el guardado.

## 7. Limitaciones

- Las fechas son `datetime` sin zona horaria: se asume la hora local del equipo.
- Las tarifas no se leen de un archivo ni de la base de datos: cada modalidad usa sus valores por defecto. El setter permite cambiarlas, pero solo en memoria y para esa instancia.
- La capa ORM almacena los montos como `Float`, mientras el dominio los valida como enteros en pesos chilenos. Para los montos actuales no hay pérdida, pero no es la misma representación.
- Cada salida cubierta por una suscripción registra un cobro de $0 asociado a la estadía. No es un segundo cobro monetario y la recaudación no lo cuenta, pero sí aparece en el historial de pagos.
- Una suscripción no se renueva ni se cancela: al vencer, el vehículo vuelve a pagar por la modalidad que elija.
- Cambiar la fecha de ingreso de una estadía ya cerrada no recalcula su monto.
