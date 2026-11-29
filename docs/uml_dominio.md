# Diagrama de clases UML - Dominio

```mermaid
classDiagram
    class ModalidadCobro {
        <<abstract>>
        +NOMBRE
        +TARIFA
        +nombre
        +tarifa
        +calcular_monto(fecha_ingreso, fecha_salida)* int
        +desde_nombre(nombre)$ ModalidadCobro
    }
    class PorMinuto {
        +TARIFA = 30
        +calcular_monto(fecha_ingreso, fecha_salida) int
    }
    class Diaria {
        +TARIFA = 12000
        +calcular_monto(fecha_ingreso, fecha_salida) int
    }
    class Mensual {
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
    }

    ModalidadCobro <|-- PorMinuto
    ModalidadCobro <|-- Diaria
    ModalidadCobro <|-- Mensual
    Estadia --> ModalidadCobro : usa
    Vehiculo "1" --> "0..*" Estadia : patente
    Vehiculo "1" --> "0..*" Suscripcion : patente
    Estadia "1" --> "0..1" Pago
    Suscripcion "1" --> "1" Pago
```
