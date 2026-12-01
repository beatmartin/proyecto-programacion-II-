# Sistema de Gestión y Cobro de Estacionamiento

**Informe técnico · Proyecto integrador**

Programación 2 · Departamento de Ingeniería Informática · Universidad Católica de Temuco

30 de noviembre de 2026

| Integrante | Usuario GitHub | Responsabilidad principal |
| --- | --- | --- |
| Patricio Salazar | `@PatricioSalazar33` | Dominio POO y reglas de cobro (casos 1 a 5) |
| Carlos Meléndez | `@MruCt` | Persistencia ORM y servicios transaccionales (casos 6 y 7) |
| Beatriz Martin | `@beatmartin` | Programación funcional, interfaz Tkinter y manejo de errores (casos 8 y 9) |

Repositorio: <https://github.com/beatmartin/proyecto-programacion-II->

<div class="page-break"></div>

## Índice

1. Descripción general y arquitectura
2. Diseño orientado a objetos
3. Persistencia y transacciones
4. Programación funcional
5. Interfaz gráfica y manejo de errores
6. Diagramas de clases UML
7. Pruebas y casos de verificación
8. Limitaciones
9. Anexo: evidencias de la aplicación

## 1. Descripción general y arquitectura

La aplicación de escritorio registra el ingreso y la salida de vehículos, gestiona suscripciones mensuales, calcula cobros con tres modalidades (por minuto, diaria y mensual) y entrega reportes de recaudación. Está escrita en Python 3.10+ y usa Tkinter para la interfaz, y SQLAlchemy 2.0 con SQLite para la persistencia.

El código está dividido en capas con dependencias en un solo sentido:

| Capa | Paquete | Responsabilidad |
| --- | --- | --- |
| Interfaz | `ui/` | Formularios, tablas, filtros y mensajes. No contiene reglas de negocio. |
| Servicios | `services/` | Casos de uso y transacciones atómicas (`commit` / `rollback`). |
| Procesamiento | `processing/` | Funciones puras para filtrar, dar formato y calcular la recaudación. |
| Dominio | `domain/` | Entidades con encapsulamiento y jerarquía polimórfica de cobro. |
| Persistencia | `database/` | Conexión SQLite, modelos ORM y repositorios. |

Flujo de una operación: la pestaña lee el formulario y llama a un servicio; el servicio valida con las entidades de dominio, guarda mediante los repositorios y confirma la transacción; la pestaña recibe los registros y `processing/` los filtra y les da formato antes de mostrarlos.

| Modalidad | Tarifa | Regla de cálculo |
| --- | --- | --- |
| Por minuto | $30 / minuto | La fracción de minuto se redondea hacia arriba; mínimo 1 minuto. |
| Diaria | $12.000 / día | Bloques de 24 h desde el ingreso; la fracción cuenta como día completo; mínimo 1 día. |
| Mensual | $45.000 / 30 días | Pago único al contratar. Las estadías iniciadas durante la vigencia, `[inicio, término)`, cuestan $0, aunque la suscripción venza con el vehículo dentro. |

## 2. Diseño orientado a objetos

### 2.1 Encapsulamiento

Las entidades `Vehiculo`, `Estadia`, `Suscripcion` y `Pago` guardan su estado en atributos privados con doble guion bajo (`__patente`, `__monto`, etc.) y lo exponen con `@property`. Los setters validan:

- La patente se normaliza a mayúsculas y debe cumplir el formato `ABCD12` o `AB1234`.
- Responsable y contacto no pueden quedar vacíos.
- Los montos deben ser enteros: mayores o iguales a 0 en `Estadia` y `Pago`, y mayores a 0 en `Suscripcion`.
- Las fechas deben ser `datetime`, y la salida de una estadía no puede ser anterior a su ingreso.

Los atributos que no deben cambiar (`id`, `estadia_id`, `suscripcion_id`) solo tienen getter. `Estadia.fecha_salida` y `Estadia.monto` tampoco tienen setter: se fijan al cerrar la estadía con `finalizar()`.

La tarifa de cada modalidad es un atributo privado `__tarifa` de la clase base `ModalidadCobro`, validado por su setter (entero positivo; se rechazan cero, negativos, decimales, texto y booleanos). Las subclases solo fijan su valor por defecto en el constructor.

### 2.2 Herencia y polimorfismo

`ModalidadCobro` es una clase abstracta (`abc.ABC`) con el método abstracto `calcular_monto(fecha_ingreso, fecha_salida)`. `PorMinuto`, `Diaria` y `Mensual` lo implementan con su propia regla. `Estadia` guarda un objeto `ModalidadCobro` y delega en él, sin ningún `if` sobre el tipo de modalidad: agregar una modalidad nueva no obliga a modificar `Estadia`.

El redondeo hacia arriba usa `divmod` entre `timedelta` (aritmética exacta, sin `float`), por lo que 24 h exactas nunca generan un segundo día por errores de redondeo.

### 2.3 Importe de contratación y cobro de una estadía cubierta

La pauta pide representar que, en la modalidad mensual, son conceptos distintos el importe de contratación y el cobro de una estadía cubierta. En el diseño:

- **Importe de contratación:** `Mensual.monto_suscripcion()` devuelve la tarifa de $45.000. Contratar la suscripción crea un `Pago` asociado a la `Suscripcion`.
- **Cobro de la estadía cubierta:** `Mensual.calcular_monto()` devuelve $0. Al finalizar la estadía, ese cobro adicional de $0 queda registrado en la propia estadía (`monto_cobrado`) y aparece en el historial como *Cobro Estadía $0* (Figura 3). No se crea un segundo `Pago`, porque las estadías cubiertas no generan un nuevo ingreso monetario.

Así, cada concepto vive en un lugar distinto (un pago para la contratación y un cobro de estadía para cada uso), y la recaudación mensual cuenta el pago una sola vez.

`ModalidadCobro.desde_nombre()` convierte el texto guardado en la base de datos (`"minuto"`, `"diaria"`, `"mensual"`) en el objeto correspondiente. Es una fábrica que solo elige la clase: el cálculo del importe siempre lo resuelve cada subclase.

### 2.4 Reglas de suscripción

Una suscripción dura 30 días desde `fecha_inicio` y está vigente en el intervalo semiabierto `[inicio, término)`. Una estadía queda cubierta si su ingreso ocurre dentro de ese intervalo (`cubre_ingreso`), y `se_superpone_con` permite rechazar suscripciones superpuestas de una misma patente.

## 3. Persistencia y transacciones

### 3.1 Modelo de datos

`database/models.py` define cuatro tablas relacionadas mediante claves foráneas: `vehiculos`, `estadias`, `suscripciones` y `pagos`. La conexión activa `PRAGMA foreign_keys=ON` en cada sesión, y al iniciar la aplicación `inicializar_bd()` crea las tablas que no existan. Las reglas de integridad también se aplican en el propio motor de base de datos:

- `vehiculos.patente` es única.
- Índice único parcial `uq_estadia_activa` sobre `estadias.vehiculo_id` cuando `fecha_salida IS NULL`: un vehículo no puede tener dos estadías abiertas.
- Restricción `CHECK` `ck_pago_origen`: cada pago pertenece a una estadía o a una suscripción, nunca a ambas ni a ninguna.

Los repositorios (`database/repositories.py`) encapsulan las consultas con `select()` y carga anticipada (`joinedload`), para que los objetos se puedan usar en la interfaz después de cerrar la sesión.

### 3.2 Transacciones atómicas

Cada servicio abre una sesión, ejecuta la operación completa y la confirma con un único `session.commit()`. Si algo falla, `session.rollback()` deja la base de datos como estaba.

- **Contratar suscripción:** inserta la suscripción, usa `session.flush()` para obtener su `id` y crea el pago asociado con la fecha de registro (`datetime.now()`). Suscripción y pago se confirman juntos.
- **Registrar salida:** calcula el monto con la entidad de dominio, cierra la estadía y, si el monto es mayor a $0, crea el pago, todo en la misma transacción. Una estadía cubierta por suscripción se cierra con $0 sin crear un segundo pago.
- **Registrar ingreso:** rechaza vehículos no registrados o con una estadía activa. Si hay suscripción vigente asigna la modalidad mensual automáticamente; si no la hay, no permite elegir mensual.

Antes de escribir, los servicios rechazan patentes duplicadas, estadías simultáneas y suscripciones superpuestas con mensajes claros. Las restricciones de la base de datos son una segunda barrera.

## 4. Programación funcional

Las consultas y los reportes se resuelven en `processing/`, separado de la interfaz y de la base de datos. Los servicios entregan los registros ya cargados, `processing/` los filtra, transforma y acumula, y la interfaz solo muestra el resultado.

| Recurso | Dónde se usa | Para qué |
| --- | --- | --- |
| `filter` | `filtrar_suscripciones_vigentes`, `filtrar_historial_estadias`, `filtrar_pagos_por_periodo`, `calcular_resumen_recaudacion` | Suscripciones vigentes hoy, búsqueda por patente, modalidad y fechas, y separación de pagos por modalidad. |
| `map` | `formatear_filas_*`, `generar_filas_desglose_recaudacion` | Convertir cada registro en la fila que muestra cada tabla. |
| `reduce` | `sumar_montos` | Acumular los montos para obtener el total de cada modalidad. |
| `lambda` | En todas las anteriores | Condiciones de filtrado, transformación de filas, criterio de orden y acumulador de `reduce`. |

**Funciones puras.** Todas las funciones públicas de `processing/` dependen solo de sus argumentos, no modifican los registros recibidos y no acceden a la base de datos ni a la interfaz. Por ejemplo, `filtrar_suscripciones_vigentes(suscripciones, fecha_referencia)` recibe la fecha de referencia de forma explícita en vez de usar `datetime.now()` por dentro, y `calcular_resumen_recaudacion(pagos, fecha_inicio, fecha_fin)` calcula el total y su distribución por modalidad. `tests/test_processing.py` comprueba que devuelven el mismo resultado con los mismos argumentos y que no alteran la lista recibida.

**El pago mensual se cuenta una sola vez.** `calcular_resumen_recaudacion` considera como recaudación mensual solo los pagos asociados a una suscripción (`es_pago_de_suscripcion`), no cualquier pago con modalidad mensual. Los reportes por período usan la fecha de registro de cada pago.

## 5. Interfaz gráfica y manejo de errores

La ventana principal organiza las siete funcionalidades mínimas en cuatro pestañas:

| Pestaña | Funcionalidades |
| --- | --- |
| Operaciones (Ingreso / Salida) | Registrar ingresos y salidas; vehículos dentro del estacionamiento |
| Vehículos y Suscripciones | Registrar y consultar vehículos; contratar suscripciones mensuales |
| Historial y Consultas | Historial de estadías y pagos, con búsqueda por patente y filtros por fecha y modalidad |
| Reportes de Recaudación | Total recaudado y distribución por modalidad, por período |

Después de cada operación se recargan todas las tablas y la barra inferior muestra la hora de la última actualización. La ventana se adapta a su tamaño (`ui/responsivo.py`): los formularios se reacomodan en menos columnas cuando falta ancho y cada pestaña tiene desplazamiento propio.

Los botones no contienen reglas de negocio: leen el formulario, llaman al servicio y muestran el resultado. `ui/entradas.py` valida los campos obligatorios y las fechas sin depender de Tkinter, lo que permite probarlo automáticamente. Todas las validaciones del sistema lanzan `ValueError` con un mensaje en español, y `ui/mensajes.py` lo muestra tal cual. Cualquier otro error se informa como inesperado, aclarando que la operación no se guardó. Cada acción está protegida con `try/except`, así que ningún dato incorrecto cierra la aplicación.

<div class="page-break"></div>

## 6. Diagramas de clases UML

### 6.1 Dominio

Herencia de `ModalidadCobro` (clase abstracta) en `PorMinuto`, `Diaria` y `Mensual`; entidades con atributos privados (`-`) y propiedades públicas (`+`). `Estadia` solo conoce la clase base, y las líneas punteadas indican dependencias de uso.

![Diagrama de clases del dominio](uml/uml_1_dominio.png)

### 6.2 Persistencia y servicios

Modelos ORM con sus claves primarias y foráneas, las restricciones de integridad y los servicios que los persisten.

![Diagrama de persistencia y servicios](uml/uml_2_persistencia_servicios.png)

<div class="page-break"></div>

### 6.3 Repositorios

Cada servicio usa los repositorios que necesita, y cada repositorio consulta un modelo ORM.

![Diagrama de repositorios](uml/uml_3_repositorios.png)

### 6.4 Interfaz

`EstacionamientoApp` hereda de `tk.Tk` y se compone de las cuatro pestañas, que heredan de `PaginaDesplazable`. La interfaz depende de los servicios y de `processing/`, nunca de los repositorios ni de la base de datos.

![Diagrama de la interfaz](uml/uml_4_interfaz.png)

## 7. Pruebas y casos de verificación

Las pruebas automáticas (`python -m unittest discover -s tests -t .`) suman **77 pruebas, todas correctas**. Los casos de verificación usan fechas fijas y los servicios reales sobre una base SQLite temporal, así que no modifican `estacionamiento.db`. Para revisar la aplicación con datos de ejemplo, `python seed.py` carga vehículos, suscripciones vigentes y vencidas, y estadías activas y finalizadas.

| Caso | Escenario | Resultado obtenido | Evidencia |
| --- | --- | --- | --- |
| 1. Ingreso y salida | `EF1635` ingresa por minuto y sale 18 min después. | Mientras está dentro figura en el recinto sin monto; al salir cobra $540 y registra un pago. | `TestCaso1IngresarYSalirCorrectamente`; Figura 5 |
| 2. Fracción de minuto | `ABCD14` permanece 1 min 10 s. | Se cobran 2 minutos: $60. | `TestCaso2PorMinuto` |
| 3. Cobro diario | `BGDA23` permanece 24 h y, en otra estadía, 24 h 1 min. | $12.000 (1 día) y $24.000 (2 días). | `TestCaso3Diaria`; Figura 3 |
| 4. Suscripción vigente | `CDEF34`, con suscripción, ingresa pidiendo "minuto". | Se asigna Mensual; la salida cuesta $0 y los $45.000 se cuentan una vez. | `TestCaso4SuscripcionCubreSinSegundoCobro` |
| 5. Suscripción vencida | `DWTR45` ingresa justo al término de su suscripción. | No queda cubierto: modalidad minuto, 10 min cuestan $300. | `TestCaso5SuscripcionVencidaNoDaCobertura` |
| 6. Ingreso simultáneo | Registrar un segundo ingreso de un vehículo que ya está dentro. | Se rechaza con un mensaje claro y no se crea una segunda estadía. | `test_doble_ingreso_se_rechaza`; Figura 4 |
| 7. Persistencia | Registrar datos, cerrar `main.py` y volver a abrirlo. | Vehículos, estadías, pagos y totales se conservan en SQLite. | Figura 9 |
| 8. Recaudación | Suscripción de $45.000 y tres estadías cubiertas; luego un pago de cada modalidad. | Mensual = $45.000 con 1 pago; total = $57.060 con 3 pagos. Con los datos de ejemplo: mensual 2 pagos, $90.000. | `TestCaso8RecaudacionMensualUnaVez`; Figura 8 |
| 9. Datos incorrectos | Patente vacía o inválida, ingreso duplicado, fecha mal escrita, rango invertido, salida anterior al ingreso, suscripción superpuesta. | Cada caso muestra un mensaje comprensible y la aplicación sigue abierta. | `TestCaso9DatosIncorrectos`; Figuras 2 a 4 |

### Mensajes del caso 9 tal como los ve el usuario

| Dato incorrecto | Mensaje |
| --- | --- |
| Patente vacía | "El campo 'Patente' es obligatorio." |
| Patente con formato inválido | "Patente invalida. Use formato ABCD12 o AB1234." |
| Vehículo que ya está dentro | "El vehículo EF1635 ya registra una estadía activa dentro del recinto." |
| Fecha mal escrita | "Fecha/Hora Salida: 'AYER a las 4' no es válida. Use YYYY-MM-DD HH:MM o YYYY-MM-DD HH:MM:SS." |
| Rango de fechas invertido | "La fecha 'Desde' no puede ser posterior a la fecha 'Hasta'." |
| Salida anterior al ingreso | "La fecha de salida no puede ser anterior a la de ingreso." |

## 8. Limitaciones

- Las fechas son `datetime` sin zona horaria (hora local del equipo) y se escriben a mano en formato `YYYY-MM-DD HH:MM`; el botón *Ahora* completa la fecha actual.
- Las tarifas no se leen de un archivo ni de la base de datos: cada modalidad usa sus valores por defecto.
- Los montos se guardan como `Float` en la base de datos, mientras el dominio los valida como enteros en pesos. Para los montos actuales no hay pérdida.
- Una suscripción no se renueva ni se cancela: al vencer, el vehículo vuelve a pagar por la modalidad que elija.
- SQLite está pensado para un solo equipo: no hay escritura concurrente desde varias cajas.
- `create_all()` no modifica tablas existentes: después de cambios en el esquema hay que borrar `estacionamiento.db` y volver a ejecutar `seed.py`.
- Las tablas se recargan completas después de cada operación, lo que no escalaría a miles de registros sin paginación.

<div class="page-break"></div>

## 9. Anexo: evidencias de la aplicación

Capturas tomadas con los datos de `seed.py`.

**Figura 1.** Operaciones: formularios de ingreso y salida, y vehículos dentro del recinto.

![Operaciones](evidencias/01_operaciones.png)

**Figura 2.** Caso 9: patente vacía.

![Patente vacía](evidencias/05_error_patente_vacia.png)

**Figura 3.** Historial de estadías, con cobros por minuto, diarios y mensuales.

![Historial](evidencias/03_historial.png)

**Figura 4.** Casos 6 y 9: ingreso de un vehículo que ya está dentro.

![Ingreso duplicado](evidencias/06_error_ingreso_duplicado.png)

**Figura 5.** Caso 1: salida registrada con su cobro.

![Salida registrada](evidencias/08_salida_ok.png)

**Figura 6.** Caso 9: fecha escrita en un formato inválido.

![Fecha inválida](evidencias/07_error_fecha_invalida.png)

**Figura 7.** Vehículos registrados y suscripciones vigentes.

![Vehículos y suscripciones](evidencias/02_vehiculos_suscripciones.png)

**Figura 8.** Caso 8: recaudación total y por modalidad; el pago mensual se cuenta una vez por suscripción.

![Reportes](evidencias/10_reportes_final.png)

**Figura 9.** Caso 7: historial cargado desde SQLite después de cerrar y volver a abrir la aplicación.

![Persistencia tras reinicio](evidencias/11_persistencia_reinicio.png)
