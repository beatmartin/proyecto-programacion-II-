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

## Integracion con otros modulos
`Estadia.modalidad` y `Suscripcion.modalidad` devuelven el nombre en texto ("minuto", "diaria", "mensual"), que es lo que consumen `processing/` y la interfaz. `ModalidadCobro.desde_nombre()` convierte ese texto en el objeto correspondiente, util para Carlos al reconstruir entidades desde la base de datos.
