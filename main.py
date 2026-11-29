from database.connection import inicializar_bd
from services.estacionamiento_service import EstacionamientoService
from services.suscripcion_service import SuscripcionService
from services.vehiculo_service import VehiculoService
from ui.app import EstacionamientoApp

def main() -> None:
    inicializar_bd()

    vehiculo_service = VehiculoService()
    suscripcion_service = SuscripcionService()
    estacionamiento_service = EstacionamientoService()

    app = EstacionamientoApp(
        vehiculo_service=vehiculo_service,
        estacionamiento_service=estacionamiento_service,
        suscripcion_service=suscripcion_service,
    )
    app.mainloop()

if __name__ == "__main__":
    main()