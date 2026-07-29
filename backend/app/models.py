from __future__ import annotations

from datetime import date, datetime

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Date,
    DateTime,
    ForeignKey,
    String,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .extensions import db


class TimestampMixin:
    fecha_creacion: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, server_default=func.now()
    )
    fecha_modificacion: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, server_default=func.now(), onupdate=func.now()
    )


class AuditMixin(TimestampMixin):
    creado_por: Mapped[int | None] = mapped_column(
        ForeignKey("usuarios.id", ondelete="SET NULL"), nullable=True
    )
    modificado_por: Mapped[int | None] = mapped_column(
        ForeignKey("usuarios.id", ondelete="SET NULL"), nullable=True
    )


class Rol(db.Model):
    __tablename__ = "roles"

    id: Mapped[int] = mapped_column(primary_key=True)
    nombre: Mapped[str] = mapped_column(String(30), unique=True, nullable=False)


class Usuario(TimestampMixin, db.Model):
    __tablename__ = "usuarios"

    id: Mapped[int] = mapped_column(primary_key=True)
    nombre: Mapped[str] = mapped_column(String(100), nullable=False)
    correo: Mapped[str] = mapped_column(String(254), unique=True, nullable=False)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    rol_id: Mapped[int] = mapped_column(ForeignKey("roles.id"), nullable=False)
    activo: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)

    rol: Mapped[Rol] = relationship()

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "nombre": self.nombre,
            "correo": self.correo,
            "rol": self.rol.nombre,
            "activo": self.activo,
        }


class Genero(AuditMixin, db.Model):
    __tablename__ = "generos"

    id: Mapped[int] = mapped_column(primary_key=True)
    nombre: Mapped[str] = mapped_column(String(100), unique=True, nullable=False)
    especies: Mapped[list[Especie]] = relationship(back_populates="genero")
    plantas: Mapped[list[Planta]] = relationship(back_populates="genero")

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "nombre": self.nombre,
            "cantidad_especies": len(self.especies),
            "cantidad_plantas": len(self.plantas),
            "creado_por": self.creado_por,
            "modificado_por": self.modificado_por,
            "fecha_creacion": self.fecha_creacion.isoformat(),
            "fecha_modificacion": self.fecha_modificacion.isoformat(),
        }


class Especie(AuditMixin, db.Model):
    __tablename__ = "especies"
    __table_args__ = (UniqueConstraint("genero_id", "nombre"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    genero_id: Mapped[int] = mapped_column(ForeignKey("generos.id"), nullable=False)
    nombre: Mapped[str] = mapped_column(String(100), nullable=False)

    genero: Mapped[Genero] = relationship(back_populates="especies")
    plantas: Mapped[list[Planta]] = relationship(back_populates="especie")

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "genero_id": self.genero_id,
            "nombre": self.nombre,
            "cantidad_plantas": len(self.plantas),
            "creado_por": self.creado_por,
            "modificado_por": self.modificado_por,
            "fecha_creacion": self.fecha_creacion.isoformat(),
            "fecha_modificacion": self.fecha_modificacion.isoformat(),
        }


class Planta(AuditMixin, db.Model):
    __tablename__ = "plantas"

    id: Mapped[int] = mapped_column(primary_key=True)
    codigo: Mapped[str] = mapped_column(String(50), unique=True, nullable=False)
    genero_id: Mapped[int | None] = mapped_column(ForeignKey("generos.id"))
    especie_id: Mapped[int | None] = mapped_column(ForeignKey("especies.id"))
    hibrido: Mapped[str | None] = mapped_column(String(150))
    cultivar: Mapped[str | None] = mapped_column(String(150))
    fecha_ingreso: Mapped[date | None] = mapped_column(Date)
    tipo_origen: Mapped[str] = mapped_column(String(50), nullable=False)
    lote_origen_id: Mapped[int | None] = mapped_column(
        ForeignKey("lotes.id", ondelete="RESTRICT", use_alter=True)
    )
    subcultivo_origen_id: Mapped[int | None] = mapped_column(
        ForeignKey("subcultivos.id", ondelete="RESTRICT", use_alter=True)
    )
    estado: Mapped[str] = mapped_column(String(50), nullable=False)
    ubicacion: Mapped[str | None] = mapped_column(String(150))
    observaciones: Mapped[str | None] = mapped_column(Text)
    imagen: Mapped[str | None] = mapped_column(String(500))

    genero: Mapped[Genero | None] = relationship(back_populates="plantas")
    especie: Mapped[Especie | None] = relationship(back_populates="plantas")
    lote_origen: Mapped[Lote | None] = relationship(
        back_populates="plantas_originadas",
        foreign_keys=[lote_origen_id],
    )
    subcultivo_origen: Mapped[Subcultivo | None] = relationship(
        back_populates="plantas_originadas",
        foreign_keys=[subcultivo_origen_id],
    )
    cruces_como_madre: Mapped[list[Cruce]] = relationship(
        back_populates="planta_madre",
        foreign_keys="Cruce.planta_madre_id",
    )
    cruces_como_padre: Mapped[list[Cruce]] = relationship(
        back_populates="planta_padre",
        foreign_keys="Cruce.planta_padre_id",
    )

    def to_dict(self, detail: bool = False) -> dict:
        data = {
            "id": self.id,
            "codigo": self.codigo,
            "genero": self.genero.to_dict() if self.genero else None,
            "especie": self.especie.to_dict() if self.especie else None,
            "hibrido": self.hibrido,
            "cultivar": self.cultivar,
            "fecha_ingreso": self.fecha_ingreso.isoformat()
            if self.fecha_ingreso
            else None,
            "tipo_origen": self.tipo_origen,
            "lote_origen_id": self.lote_origen_id,
            "subcultivo_origen_id": self.subcultivo_origen_id,
            "estado": self.estado,
            "ubicacion": self.ubicacion,
            "observaciones": self.observaciones,
            "imagen": self.imagen,
        }
        cruce_origen = self.lote_origen.cruce if self.lote_origen else None
        data["progenitores_origen"] = (
            {
                "madre": {
                    "id": cruce_origen.planta_madre.id,
                    "codigo": cruce_origen.planta_madre.codigo,
                },
                "padre": {
                    "id": cruce_origen.planta_padre.id,
                    "codigo": cruce_origen.planta_padre.codigo,
                },
            }
            if cruce_origen
            else None
        )
        if detail:
            data["lote_origen"] = (
                self.lote_origen.to_dict() if self.lote_origen else None
            )
            data["subcultivo_origen"] = (
                self.subcultivo_origen.to_dict()
                if self.subcultivo_origen
                else None
            )
            data["cruces_como_madre"] = [
                cruce.to_dict() for cruce in self.cruces_como_madre
            ]
            data["cruces_como_padre"] = [
                cruce.to_dict() for cruce in self.cruces_como_padre
            ]
        return data


class Cruce(AuditMixin, db.Model):
    __tablename__ = "cruces"
    __table_args__ = (
        CheckConstraint(
            "planta_madre_id <> planta_padre_id",
            name="plantas_distintas",
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    codigo: Mapped[str] = mapped_column(String(50), unique=True, nullable=False)
    planta_madre_id: Mapped[int] = mapped_column(
        ForeignKey("plantas.id", ondelete="RESTRICT"), nullable=False
    )
    planta_padre_id: Mapped[int] = mapped_column(
        ForeignKey("plantas.id", ondelete="RESTRICT"), nullable=False
    )
    fecha_polinizacion: Mapped[date | None] = mapped_column(Date)
    fecha_cosecha_capsula: Mapped[date | None] = mapped_column(Date)
    estado: Mapped[str] = mapped_column(String(50), nullable=False)
    observaciones: Mapped[str | None] = mapped_column(Text)

    planta_madre: Mapped[Planta] = relationship(
        back_populates="cruces_como_madre", foreign_keys=[planta_madre_id]
    )
    planta_padre: Mapped[Planta] = relationship(
        back_populates="cruces_como_padre", foreign_keys=[planta_padre_id]
    )
    lotes: Mapped[list[Lote]] = relationship(back_populates="cruce")

    def to_dict(self, detail: bool = False) -> dict:
        data = {
            "id": self.id,
            "codigo": self.codigo,
            "planta_madre": self.planta_madre.to_dict(),
            "planta_padre": self.planta_padre.to_dict(),
            "fecha_polinizacion": self.fecha_polinizacion.isoformat()
            if self.fecha_polinizacion
            else None,
            "fecha_cosecha_capsula": self.fecha_cosecha_capsula.isoformat()
            if self.fecha_cosecha_capsula
            else None,
            "estado": self.estado,
            "observaciones": self.observaciones,
        }
        if detail:
            data["lotes"] = [lote.to_dict() for lote in self.lotes]
        return data


class Lote(AuditMixin, db.Model):
    __tablename__ = "lotes"

    id: Mapped[int] = mapped_column(primary_key=True)
    codigo: Mapped[str] = mapped_column(String(70), unique=True, nullable=False)
    cruce_id: Mapped[int] = mapped_column(
        ForeignKey("cruces.id", ondelete="RESTRICT"), nullable=False
    )
    fecha_siembra: Mapped[date | None] = mapped_column(Date)
    cantidad_inicial: Mapped[int | None]
    cantidad_actual: Mapped[int | None]
    etapa_actual: Mapped[str | None] = mapped_column(String(100))
    estado: Mapped[str] = mapped_column(String(50), nullable=False)
    ubicacion: Mapped[str | None] = mapped_column(String(150))
    observaciones: Mapped[str | None] = mapped_column(Text)

    cruce: Mapped[Cruce] = relationship(back_populates="lotes")
    subcultivos: Mapped[list[Subcultivo]] = relationship(
        back_populates="lote", order_by="Subcultivo.numero_subcultivo"
    )
    plantas_originadas: Mapped[list[Planta]] = relationship(
        back_populates="lote_origen",
        foreign_keys="Planta.lote_origen_id",
    )

    def to_dict(self, detail: bool = False) -> dict:
        data = {
            "id": self.id,
            "codigo": self.codigo,
            "cruce_id": self.cruce_id,
            "fecha_siembra": self.fecha_siembra.isoformat()
            if self.fecha_siembra
            else None,
            "cantidad_inicial": self.cantidad_inicial,
            "cantidad_actual": self.cantidad_actual,
            "etapa_actual": self.etapa_actual,
            "estado": self.estado,
            "ubicacion": self.ubicacion,
            "observaciones": self.observaciones,
        }
        if detail:
            data["cruce"] = self.cruce.to_dict()
            data["plantas"] = [
                planta.to_dict() for planta in self.plantas_originadas
            ]
            data["subcultivos"] = [
                subcultivo.to_dict() for subcultivo in self.subcultivos
            ]
        return data


class Subcultivo(AuditMixin, db.Model):
    __tablename__ = "subcultivos"
    __table_args__ = (UniqueConstraint("lote_id", "numero_subcultivo"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    lote_id: Mapped[int] = mapped_column(
        ForeignKey("lotes.id", ondelete="RESTRICT"), nullable=False
    )
    numero_subcultivo: Mapped[int] = mapped_column(nullable=False)
    fecha: Mapped[date] = mapped_column(Date, nullable=False)
    medio_cultivo: Mapped[str | None] = mapped_column(String(150))
    etapa: Mapped[str | None] = mapped_column(String(100))
    cantidad_transferida: Mapped[int | None]
    cantidad_descartada: Mapped[int | None]
    numero_frascos: Mapped[int | None]
    responsable: Mapped[str | None] = mapped_column(String(150))
    estado: Mapped[str] = mapped_column(String(50), nullable=False)
    observaciones: Mapped[str | None] = mapped_column(Text)

    lote: Mapped[Lote] = relationship(back_populates="subcultivos")
    plantas_originadas: Mapped[list[Planta]] = relationship(
        back_populates="subcultivo_origen",
        foreign_keys="Planta.subcultivo_origen_id",
    )

    def to_dict(self, detail: bool = False) -> dict:
        data = {
            "id": self.id,
            "lote_id": self.lote_id,
            "numero_subcultivo": self.numero_subcultivo,
            "fecha": self.fecha.isoformat(),
            "medio_cultivo": self.medio_cultivo,
            "etapa": self.etapa,
            "cantidad_transferida": self.cantidad_transferida,
            "cantidad_descartada": self.cantidad_descartada,
            "numero_frascos": self.numero_frascos,
            "responsable": self.responsable,
            "estado": self.estado,
            "observaciones": self.observaciones,
        }
        if detail:
            data["lote"] = self.lote.to_dict()
        return data
