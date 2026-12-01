# Programación funcional, interfaz gráfica y manejo de errores

Responsable: Beatriz Martin (`@beatmartin`).

## 1. Programación funcional (`processing/`)

Las consultas y los reportes se resuelven en el paquete `processing/`, separado de la interfaz y de la base de datos. Los servicios entregan los registros ya cargados, `processing/` los filtra, transforma y acumula, y la interfaz solo muestra el resultado.

### Dónde se aplica cada recurso

| Recurso | Función | Uso en la aplicación |
| --- | --- | --- |
| `filter` | `filtrar_suscripciones_vigentes` (`filtros.py`) | Tabla *Suscripciones Vigentes (Hoy)* en la pestaña de vehículos. |
| `filter` | `filtrar_historial_estadias`, `filtrar_pagos_por_periodo` (`filtros.py`) | Búsqueda por patente, modalidad y rango de fechas en *Historial y Consultas*; selección de pagos por período en *Reportes*. |
| `filter` | `calcular_resumen_recaudacion` (`reportes.py`) | Separa los pagos de suscripción, por minuto y diarios. |
| `map` | `formatear_filas_*` y `generar_filas_desglose_recaudacion` (`reportes.py`) | Convierte cada registro en la tupla que muestra cada tabla (vehículos, suscripciones, vehículos dentro, estadías, pagos y desglose de recaudación). |
| `reduce` | `sumar_montos` (`reportes.py`) | Acumula los montos de una colección de pagos para obtener el total de cada modalidad. |
| `lambda` | En todos los anteriores | Condiciones de filtrado, transformación de filas, criterio de ordenamiento (`sorted(..., key=lambda ...)`) y acumulador de `reduce`. |

### Funciones puras

Todas las funciones públicas de `processing/` son puras: su resultado depende solo de sus argumentos, no modifican los registros recibidos, no consultan la base de datos y no tocan la interfaz. Las más importantes son:

- `calcular_resumen_recaudacion(pagos, fecha_inicio, fecha_fin)`: total recaudado y distribución por modalidad en el período indicado.
- `filtrar_suscripciones_vigentes(suscripciones, fecha_referencia)`: recibe la fecha de referencia de forma explícita en vez de usar `datetime.now()` por dentro. Es la interfaz la que decide qué fecha usar.
- `filtrar_historial_estadias(...)` y `filtrar_pagos_por_periodo(...)`: devuelven listas nuevas con los registros que cumplen los criterios.
- `sumar_montos(pagos)` y las funciones `formatear_filas_*`.

`tests/test_processing.py` comprueba esta propiedad: llama a las funciones dos veces con los mismos argumentos y obtiene el mismo resultado, y verifica que la lista de pagos queda idéntica después de usarla.

Las funciones trabajan con modelos ORM, entidades de dominio o diccionarios por igual (`obtener_valor` lee el dato sin importar la forma). Por eso se pueden probar con datos simulados, sin base de datos.

### Decisión de diseño: el pago mensual se cuenta una sola vez

Al cerrar una estadía cubierta por una suscripción, `Mensual.calcular_monto()` devuelve $0: ese es el cobro adicional de la estadía, que queda guardado en la propia estadía (`monto_cobrado`) y se ve en el historial como *Cobro Estadía $0*. Es un concepto distinto del pago de contratación (`Mensual.monto_suscripcion()`, $45.000), que es el único que genera un registro en `pagos`, porque la pauta indica que las estadías cubiertas no generan un nuevo ingreso monetario ni un segundo pago. Además, `calcular_resumen_recaudacion` considera como recaudación mensual **solo los pagos asociados a una suscripción** (`es_pago_de_suscripcion`), y no cualquier pago con modalidad mensual, así que el pago de contratación se cuenta una sola vez.

## 2. Interfaz gráfica (`ui/`)

La ventana principal (`ui/app.py`) organiza la aplicación en cuatro pestañas:

| Pestaña | Funcionalidades mínimas que cubre |
| --- | --- |
| Operaciones (Ingreso / Salida) | 2. Registrar ingresos · 3. Registrar salidas · 5. Vehículos dentro del estacionamiento |
| Vehículos y Suscripciones | 1. Registrar y consultar vehículos · 4. Contratar suscripciones mensuales |
| Historial y Consultas | 6. Historial de estadías y pagos con búsqueda por patente y filtros de fecha y modalidad |
| Reportes de Recaudación | 7. Total recaudado y distribución por modalidad, por período |

Después de cada operación exitosa, la aplicación recarga todas las tablas (`refrescar_vistas`) y la barra inferior muestra la hora de la última actualización. Al seleccionar un vehículo en una tabla se completa su patente en el formulario correspondiente.

La interfaz se adapta al tamaño de la ventana (`ui/responsivo.py`): cuando falta ancho, los formularios, filtros y tarjetas se reacomodan en menos columnas y las pestañas usan nombres cortos. Cada pestaña permite desplazarse en vertical (y en horizontal si la ventana es muy angosta), y todas las tablas tienen barras de desplazamiento propias.

Los eventos de los botones no contienen reglas de negocio: leen el formulario, llaman al servicio correspondiente y muestran el resultado. Las reglas de cobro viven en `domain/`, las transacciones en `services/` y los cálculos de reportes en `processing/`.

## 3. Manejo de errores

- `ui/entradas.py` lee y valida el texto de los formularios (campos obligatorios, fecha y hora, rango de fechas). No depende de Tkinter, así que se puede probar automáticamente.
- Todas las validaciones del sistema (dominio, servicios y formularios) lanzan `ValueError` con un mensaje en español pensado para el usuario.
- `ui/mensajes.py` centraliza cómo se muestran los errores: un `ValueError` se muestra tal cual, y cualquier otro error se informa como inesperado, aclarando que la operación no se guardó. Cada acción de la interfaz está protegida con `try/except`, así que ningún dato incorrecto cierra la aplicación.

## 4. Casos de verificación 8 y 9

Pruebas automáticas: `tests/test_casos_8_9.py`, que usa servicios reales sobre una base SQLite temporal, y `tests/test_processing.py`. Resultado: `python -m unittest discover -s tests -t .` → **77 pruebas, todas correctas**.

### Caso 8: la recaudación considera los pagos mensuales una sola vez

| Prueba | Resultado esperado | Resultado obtenido | Evidencia |
| --- | --- | --- | --- |
| Suscripción de $45.000 y tres estadías cubiertas (cada salida cobra $0) | Mensual = $45.000 con 1 pago; total = $45.000 | Mensual = $45.000, 1 pago; total = $45.000 | `test_estadias_cubiertas_no_suman_ni_cuentan` |
| Un pago de cada modalidad (minuto $60, diaria $12.000, mensual $45.000) más una estadía cubierta | Total = $57.060 con 3 pagos | Total = $57.060, 3 pagos | `test_total_es_la_suma_de_las_tres_modalidades` |
| Datos del `seed.py` (2 suscripciones y 2 estadías cubiertas) en la interfaz | Mensual = 2 pagos, $90.000 | Mensual = 2 pagos, $90.000 (71,0%) | `evidencias/10_reportes_final.png` |

### Caso 9: los datos incorrectos producen mensajes comprensibles y no interrumpen la aplicación

| Dato incorrecto | Mensaje obtenido | Evidencia |
| --- | --- | --- |
| Patente vacía | "El campo 'Patente' es obligatorio." | `evidencias/05_error_patente_vacia.png` |
| Patente con formato inválido (`XX`) | "Patente invalida. Use formato ABCD12 o AB1234." | `test_patente_vacia_o_invalida` |
| Ingreso de un vehículo que ya está dentro | "El vehículo EF1635 ya registra una estadía activa dentro del recinto." | `evidencias/06_error_ingreso_duplicado.png` |
| Fecha escrita en otro formato (`AYER a las 4`) | "Fecha/Hora Salida: 'AYER a las 4' no es válida. Use YYYY-MM-DD HH:MM o YYYY-MM-DD HH:MM:SS." | `evidencias/07_error_fecha_invalida.png` |
| Rango de fechas invertido en el historial | "La fecha 'Desde' no puede ser posterior a la fecha 'Hasta'." | `test_rango_invertido` |
| Patente ya registrada | "Ya existe un vehículo registrado con la patente ABCD14." | `test_patente_duplicada` |
| Salida anterior al ingreso | "La fecha de salida no puede ser anterior a la de ingreso." (la estadía sigue activa y no se crea pago) | `test_salida_anterior_al_ingreso` |
| Suscripción superpuesta | "...ya tiene una suscripción que se superpone con ese período." (no se crea un segundo pago) | `test_suscripcion_superpuesta` |

En todos los casos la aplicación siguió abierta y permitió continuar. Después de los errores se registró una salida válida (`evidencias/08_salida_ok.png`) y se consultó el historial filtrado (`evidencias/09_historial_filtrado.png`).

## 5. Limitaciones

- Las fechas se escriben a mano en formato `YYYY-MM-DD HH:MM`, sin selector de calendario (el botón *Ahora* completa la fecha actual).
- Las tablas se recargan completas después de cada operación. Para el volumen de un único estacionamiento esto no afecta el rendimiento, pero no escalaría a miles de registros sin paginación.
- Si un filtro de fecha del historial o de reportes queda mal escrito, el aviso vuelve a aparecer después de cada operación, hasta que se corrige o se limpia el filtro.
