from datetime import datetime
from database.connection import SessionLocal
from database.models import EstadiaModel, PagoModel
from database.repositories import (
    EstadiaRepository,
    PagoRepository,
    SuscripcionRepository,
    VehiculoRepository,
)
from domain.estadia import Estadia
from domain.modalidad_cobro import Mensual, ModalidadCobro
from domain.pago import Pago
from domain.vehiculo import normalizar_patente

def _formatear_duracion(delta) -> str:
    total_segundos = int(delta.total_seconds())
    dias, resto = divmod(total_segundos, 86400)
    horas, resto = divmod(resto, 3600)
    minutos, segundos = divmod(resto, 60)
    partes = []
    if dias > 0:
        partes.append(f"{dias}d")
    if horas > 0:
        partes.append(f"{horas}h")
    partes.append(f"{minutos}m")
    if dias == 0 and horas == 0 and segundos > 0:
        partes.append(f"{segundos}s")
    return " ".join(partes)

class EstacionamientoService:
    def registrar_ingreso(
            self,
            patente: str,
            modalidad: str = "minuto",
            fecha_ingreso: datetime | None = None,
    ) -> EstadiaModel:
        patente_norm = normalizar_patente(patente)
        momento_ingreso = fecha_ingreso or datetime.now()

        with SessionLocal() as session:
            vehiculo_repo = VehiculoRepository(session)
            estadia_repo = EstadiaRepository(session)
            suscripcion_repo = SuscripcionRepository(session)

            vehiculo = vehiculo_repo.obtener_por_patente(patente_norm)
            if vehiculo is None:
                raise ValueError(
                    f"El vehículo {patente_norm} no está registrado. Regístrelo en 'Vehículos y Suscripciones'."
                )

            if estadia_repo.obtener_activa_por_vehiculo(vehiculo.id) is not None:
                raise ValueError(
                    f"El vehículo {patente_norm} ya registra una estadía activa dentro del recinto."
                )

            # Si posee suscripción vigente al ingresar, se asigna Mensual automáticamente.
            suscripcion_vigente = suscripcion_repo.obtener_vigente(vehiculo.id, momento_ingreso)
            if suscripcion_vigente is not None:
                modalidad_obj = Mensual()
            else:
                modalidad_obj = ModalidadCobro.desde_nombre(modalidad)
                if isinstance(modalidad_obj, Mensual):
                    raise ValueError(
                        f"El vehículo {patente_norm} no tiene una suscripción vigente."
                    )

            # Validación mediante la entidad de dominio
            estadia_dominio = Estadia(
                patente=patente_norm,
                fecha_ingreso=momento_ingreso,
                modalidad=modalidad_obj,
            )

            try:
                nueva_estadia = EstadiaModel(
                    vehiculo_id=vehiculo.id,
                    fecha_ingreso=estadia_dominio.fecha_ingreso,
                    fecha_salida=None,
                    modalidad=estadia_dominio.modalidad,
                    monto_cobrado=None,
                )
                session.add(nueva_estadia)
                session.commit()
                session.refresh(nueva_estadia)
                return nueva_estadia
            except Exception:
                session.rollback()
                raise

    def registrar_salida(
            self,
            patente: str,
            fecha_salida: datetime | None = None,
    ) -> dict:
        patente_norm = normalizar_patente(patente)
        momento_salida = fecha_salida or datetime.now()

        with SessionLocal() as session:
            vehiculo_repo = VehiculoRepository(session)
            estadia_repo = EstadiaRepository(session)

            vehiculo = vehiculo_repo.obtener_por_patente(patente_norm)
            if vehiculo is None:
                raise ValueError(f"El vehículo {patente_norm} no está registrado.")

            estadia_orm = estadia_repo.obtener_activa_por_vehiculo(vehiculo.id)
            if estadia_orm is None:
                raise ValueError(
                    f"El vehículo {patente_norm} no tiene una estadía activa en el estacionamiento."
                )

            estadia_dominio = Estadia(
                patente=patente_norm,
                fecha_ingreso=estadia_orm.fecha_ingreso,
                modalidad=estadia_orm.modalidad,
                id=estadia_orm.id,
            )
            monto_cobrado = int(estadia_dominio.finalizar(momento_salida))

            pago_dominio = Pago(
                monto=monto_cobrado,
                fecha_pago=momento_salida,
                modalidad=estadia_dominio.modalidad,
                patente=patente_norm,
                estadia_id=estadia_orm.id,
            )

            try:
                estadia_orm.fecha_salida = estadia_dominio.fecha_salida
                estadia_orm.monto_cobrado = monto_cobrado

                if monto_cobrado > 0:
                    session.add(
                        PagoModel(
                            fecha_pago=pago_dominio.fecha_pago,
                            monto=pago_dominio.monto,
                            modalidad=pago_dominio.modalidad,
                            estadia_id=estadia_orm.id,
                        )
                    )
                # Confirmación atómica del cierre de estadía (y del pago, si hubo cobro)
                session.commit()

                return {
                    "monto": monto_cobrado,
                    "duracion": _formatear_duracion(estadia_dominio.duracion),
                    "modalidad": estadia_dominio.modalidad,
                }
            except Exception:
                session.rollback()
                raise

    def listar_vehiculos_dentro(self) -> list[EstadiaModel]:
        with SessionLocal() as session:
            repo = EstadiaRepository(session)
            return repo.listar_activas()

    def listar_historial_estadias(self) -> list[EstadiaModel]:
        with SessionLocal() as session:
            repo = EstadiaRepository(session)
            return repo.listar_historial()

    def listar_pagos(self) -> list[PagoModel]:
        with SessionLocal() as session:
            repo = PagoRepository(session)
            return repo.listar_todos()