# Diagrama de clases UML - Dominio

Refleja la estructura implementada en `domain/`. Los atributos con `-` son privados (doble guion bajo en el código) y se exponen mediante `@property`; los que no tienen setter son de solo lectura.

```mermaid
classDiagram
    class ModalidadCobro {
        <<abstract>>
        +NOMBRE
        +TARIFA
        +nombre str
        +tarifa int
        +calcular_monto(fecha_ingreso, fecha_salida)* int
        +desde_nombre(nombre)$ ModalidadCobro
        -_validar_rango(fecha_ingreso, fecha_salida)$ void
        -_bloques_hacia_arriba(duracion, unidad)$ int
    }
    class PorMinuto {
        +NOMBRE = minuto
        +TARIFA = 30
        +calcular_monto(fecha_ingreso, fecha_salida) int
    }
    class Diaria {
        +NOMBRE = diaria
        +TARIFA = 12000
        +calcular_monto(fecha_ingreso, fecha_salida) int
    }
    class Mensual {
        +NOMBRE = mensual
        +TARIFA = 45000
        +DURACION_DIAS = 30
        +calcular_monto(fecha_ingreso, fecha_salida) int
        +monto_suscripcion() int
    }
    class Vehiculo {
        -id
        -patente
        -responsable
        -contacto
    }
    class Suscripcion {
        -id
        -patente
        -fecha_inicio
        -fecha_termino
        -monto
        +modalidad str
        +esta_vigente(fecha) bool
        +cubre_ingreso(fecha) bool
        +se_superpone_con(otra) bool
    }
    class Estadia {
        -id
        -patente
        -fecha_ingreso
        -fecha_salida
        -modalidad_cobro
        -monto
        +modalidad str
        +activa bool
        +duracion timedelta
        +calcular_monto(fecha_salida) int
        +finalizar(fecha_salida) int
    }
    class Pago {
        -id
        -monto
        -fecha_pago
        -modalidad
        -patente
        -estadia_id
        -suscripcion_id
        +tipo str
    }

    ModalidadCobro <|-- PorMinuto
    ModalidadCobro <|-- Diaria
    ModalidadCobro <|-- Mensual
    Estadia --> ModalidadCobro : usa (polimorfismo)
    Suscripcion ..> Mensual : tarifa y duracion
    Pago ..> ModalidadCobro : desde_nombre()
    Vehiculo "1" --> "0..*" Estadia : patente
    Vehiculo "1" --> "0..*" Suscripcion : patente
    Estadia "1" --> "0..1" Pago
    Suscripcion "1" --> "1" Pago

    note for Vehiculo "normalizar_patente() es una funcion del modulo vehiculo.py. Valida el formato ABCD12 o AB1234 y la usan Vehiculo, Estadia, Suscripcion y Pago."
    note for Pago "Se asocia a una estadia o a una suscripcion, nunca a ambas ni a ninguna. tipo devuelve estadia o suscripcion."
    note for Estadia "Solo finalizar() puede fijar fecha_salida y monto. calcular_monto() consulta el cobro sin cerrar la estadia."
```

## Lectura del diagrama

- **Herencia y polimorfismo:** `PorMinuto`, `Diaria` y `Mensual` heredan de la clase abstracta `ModalidadCobro` y sobrescriben `calcular_monto()`. `Estadia` solo conoce la clase base.
- **Encapsulamiento:** todo el estado es privado; los setters validan (patente, textos no vacíos, montos enteros no negativos, fechas `datetime`).
- **Relaciones de uso (línea punteada):** `Suscripcion` toma la tarifa y los 30 días de `Mensual`; `Pago` convierte el nombre de la modalidad con `ModalidadCobro.desde_nombre()`.
- **Persistencia y servicios:** ver `docs/uml_persistencia_servicios.md`.
