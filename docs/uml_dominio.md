# Diagrama de clases UML - Dominio

Refleja la estructura implementada en `domain/`. Convenciones: `-` atributo privado (doble guion bajo en el código), `+` propiedad o método público, `#` método auxiliar de uso interno (en Python se marca con un guion bajo inicial), `*` método abstracto y `$` método estático. Las propiedades sin setter son de solo lectura.

```mermaid
classDiagram
    class ModalidadCobro {
        <<abstract>>
        +NOMBRE str
        -tarifa int
        +nombre str
        +tarifa int
        +calcular_monto(fecha_ingreso, fecha_salida)* int
        +desde_nombre(nombre)$ ModalidadCobro
        #_validar_rango(fecha_ingreso, fecha_salida)$ void
        #_bloques_hacia_arriba(duracion, unidad)$ int
    }
    class PorMinuto {
        +NOMBRE = minuto
        +PorMinuto(tarifa = 30)
        +calcular_monto(fecha_ingreso, fecha_salida) int
    }
    class Diaria {
        +NOMBRE = diaria
        +Diaria(tarifa = 12000)
        +calcular_monto(fecha_ingreso, fecha_salida) int
    }
    class Mensual {
        +NOMBRE = mensual
        +DURACION_DIAS = 30
        +Mensual(tarifa = 45000)
        +calcular_monto(fecha_ingreso, fecha_salida) int
        +monto_suscripcion() int
    }
    class Vehiculo {
        -id int
        -patente str
        -responsable str
        -contacto str
        +id int
        +patente str
        +responsable str
        +contacto str
    }
    class Suscripcion {
        -id int
        -patente str
        -fecha_inicio datetime
        -fecha_termino datetime
        -monto int
        +id int
        +patente str
        +fecha_inicio datetime
        +fecha_termino datetime
        +monto int
        +modalidad str
        +esta_vigente(fecha) bool
        +cubre_ingreso(fecha) bool
        +se_superpone_con(otra) bool
    }
    class Estadia {
        -id int
        -patente str
        -fecha_ingreso datetime
        -fecha_salida datetime
        -modalidad_cobro ModalidadCobro
        -monto int
        +id int
        +patente str
        +fecha_ingreso datetime
        +modalidad_cobro ModalidadCobro
        +fecha_salida datetime
        +monto int
        +modalidad str
        +activa bool
        +duracion timedelta
        +calcular_monto(fecha_salida) int
        +finalizar(fecha_salida) int
    }
    class Pago {
        -id int
        -monto int
        -fecha_pago datetime
        -modalidad str
        -patente str
        -estadia_id int
        -suscripcion_id int
        +id int
        +monto int
        +fecha_pago datetime
        +modalidad str
        +patente str
        +estadia_id int
        +suscripcion_id int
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

    note for ModalidadCobro "La tarifa es privada. Su setter exige un entero positivo y rechaza cero, negativos, decimales, texto y booleanos."
    note for Vehiculo "normalizar_patente() es una funcion del modulo vehiculo.py. Valida el formato ABCD12 o AB1234 y la usan Vehiculo, Estadia, Suscripcion y Pago."
    note for Pago "Se asocia a una estadia o a una suscripcion, nunca a ambas ni a ninguna. tipo devuelve estadia o suscripcion."
    note for Estadia "fecha_salida y monto no tienen setter. Los fija finalizar(), o el constructor al reconstruir una estadia ya cerrada (valida el monto). calcular_monto() consulta el cobro sin cerrar la estadia."
    note for Suscripcion "monto debe ser un entero mayor a 0. Al cambiar fecha_inicio, fecha_termino se recalcula a 30 dias."
```

## Lectura del diagrama

- **Herencia y polimorfismo:** `PorMinuto`, `Diaria` y `Mensual` heredan de la clase abstracta `ModalidadCobro` y sobrescriben `calcular_monto()`. `Estadia` solo conoce la clase base.
- **Encapsulamiento:** todo el estado es privado y los setters validan (patente, textos no vacíos, montos enteros, fechas `datetime`, tarifa positiva). La tarifa ya no es una constante pública: vive en `ModalidadCobro` como atributo privado y cada subclase solo fija su valor por defecto.
- **Relaciones de uso (línea punteada):** `Suscripcion` toma la tarifa y los 30 días de `Mensual`; `Pago` convierte el nombre de la modalidad con `ModalidadCobro.desde_nombre()`.
- **Repositorios e interfaz:** ver `docs/uml_repositorios_interfaz.md`.
- **Persistencia y servicios:** ver `docs/uml_persistencia_servicios.md`.
