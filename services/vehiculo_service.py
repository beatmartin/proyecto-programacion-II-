from sqlalchemy.exc import IntegrityError
from database.connection import SessionLocal
from database.models import VehiculoModel
from database.repositories import VehiculoRepository
from domain.vehiculo import Vehiculo, normalizar_patente

class VehiculoService:
    def registrar_vehiculo(
        self, patente: str, responsable: str, contacto: str
    ) -> VehiculoModel:
        entidad = Vehiculo(patente=patente, responsable=responsable, contacto=contacto)

        with SessionLocal() as session:
            repo = VehiculoRepository(session)
            if repo.obtener_por_patente(entidad.patente) is not None:
                raise ValueError(f"Ya existe un vehículo registrado con la patente {entidad.patente}.")

            nuevo_vehiculo = VehiculoModel(
                patente=entidad.patente,
                responsable=entidad.responsable,
                contacto=entidad.contacto,
            )
            try:
                session.add(nuevo_vehiculo)
                session.commit()
                session.refresh(nuevo_vehiculo)
                return nuevo_vehiculo
            except IntegrityError as exc:
                session.rollback()
                raise ValueError(f"No se pudo registrar: patente {entidad.patente} duplicada.") from exc
            except Exception:
                session.rollback()
                raise

    def buscar_por_patente(self, patente: str) -> VehiculoModel | None:
        patente_norm = normalizar_patente(patente)
        with SessionLocal() as session:
            repo = VehiculoRepository(session)
            return repo.obtener_por_patente(patente_norm)

    def listar_vehiculos(self) -> list[VehiculoModel]:
        with SessionLocal() as session:
            repo = VehiculoRepository(session)
            return repo.listar_todos()