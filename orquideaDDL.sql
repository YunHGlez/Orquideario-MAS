-- Esquema SQL de referencia.
-- Flask-Migrate/Alembic en backend/migrations es la fuente oficial.

CREATE DATABASE IF NOT EXISTS orquidearioMAS
    CHARACTER SET utf8mb4
    COLLATE utf8mb4_0900_ai_ci;
USE orquidearioMAS;

CREATE TABLE roles (
    id INT AUTO_INCREMENT PRIMARY KEY,
    nombre VARCHAR(30) NOT NULL UNIQUE
) ENGINE=InnoDB;

CREATE TABLE usuarios (
    id INT AUTO_INCREMENT PRIMARY KEY,
    nombre VARCHAR(100) NOT NULL,
    correo VARCHAR(254) NOT NULL UNIQUE,
    password_hash VARCHAR(255) NOT NULL,
    rol_id INT NOT NULL,
    activo BOOLEAN NOT NULL DEFAULT TRUE,
    fecha_creacion TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    fecha_modificacion TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
        ON UPDATE CURRENT_TIMESTAMP,
    FOREIGN KEY (rol_id) REFERENCES roles(id)
) ENGINE=InnoDB;

CREATE TABLE bitacora (
    id INT AUTO_INCREMENT PRIMARY KEY,
    entidad VARCHAR(50) NOT NULL,
    registro_id INT,
    registro VARCHAR(150),
    accion VARCHAR(20) NOT NULL,
    cambios TEXT NOT NULL,
    usuario_id INT,
    fecha TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (usuario_id) REFERENCES usuarios(id) ON DELETE SET NULL,
    INDEX ix_bitacora_entidad (entidad),
    INDEX ix_bitacora_registro_id (registro_id),
    INDEX ix_bitacora_accion (accion),
    INDEX ix_bitacora_usuario_id (usuario_id),
    INDEX ix_bitacora_fecha (fecha)
) ENGINE=InnoDB;

CREATE TABLE generos (
    id INT AUTO_INCREMENT PRIMARY KEY,
    nombre VARCHAR(100) NOT NULL UNIQUE,
    creado_por INT,
    modificado_por INT,
    fecha_creacion TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    fecha_modificacion TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
        ON UPDATE CURRENT_TIMESTAMP,
    FOREIGN KEY (creado_por) REFERENCES usuarios(id) ON DELETE SET NULL,
    FOREIGN KEY (modificado_por) REFERENCES usuarios(id) ON DELETE SET NULL
) ENGINE=InnoDB;

CREATE TABLE especies (
    id INT AUTO_INCREMENT PRIMARY KEY,
    genero_id INT NOT NULL,
    nombre VARCHAR(100) NOT NULL,
    creado_por INT,
    modificado_por INT,
    fecha_creacion TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    fecha_modificacion TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
        ON UPDATE CURRENT_TIMESTAMP,
    FOREIGN KEY (genero_id) REFERENCES generos(id),
    FOREIGN KEY (creado_por) REFERENCES usuarios(id) ON DELETE SET NULL,
    FOREIGN KEY (modificado_por) REFERENCES usuarios(id) ON DELETE SET NULL,
    UNIQUE (genero_id, nombre)
) ENGINE=InnoDB;

CREATE TABLE plantas (
    id INT AUTO_INCREMENT PRIMARY KEY,
    codigo VARCHAR(50) NOT NULL UNIQUE,
    genero_id INT NOT NULL,
    especie_id INT,
    hibrido VARCHAR(150),
    cultivar VARCHAR(150),
    subespecie VARCHAR(100),
    forma VARCHAR(100),
    mote VARCHAR(150),
    colector VARCHAR(150),
    numero_colecta VARCHAR(100),
    fecha_ingreso DATE,
    lote_origen_id INT,
    subcultivo_origen_id INT,
    estado VARCHAR(50) NOT NULL,
    ubicacion VARCHAR(150),
    observaciones TEXT,
    imagen VARCHAR(500),
    creado_por INT,
    modificado_por INT,
    fecha_creacion TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    fecha_modificacion TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
        ON UPDATE CURRENT_TIMESTAMP,
    FOREIGN KEY (genero_id) REFERENCES generos(id),
    FOREIGN KEY (especie_id) REFERENCES especies(id),
    FOREIGN KEY (creado_por) REFERENCES usuarios(id) ON DELETE SET NULL,
    FOREIGN KEY (modificado_por) REFERENCES usuarios(id) ON DELETE SET NULL
) ENGINE=InnoDB;

CREATE TABLE cruces (
    id INT AUTO_INCREMENT PRIMARY KEY,
    codigo VARCHAR(50) NOT NULL UNIQUE,
    tipo_cruce VARCHAR(20) NOT NULL DEFAULT 'normal',
    planta_madre_id INT NULL,
    planta_padre_id INT NULL,
    madre_externa_genero VARCHAR(100),
    madre_externa_especie VARCHAR(100),
    madre_externa_hibrido VARCHAR(180),
    madre_externa_cultivar VARCHAR(150),
    madre_externa_codigo VARCHAR(100),
    madre_externa_procedencia VARCHAR(200),
    madre_externa_descripcion TEXT,
    padre_externo_genero VARCHAR(100),
    padre_externo_especie VARCHAR(100),
    padre_externo_hibrido VARCHAR(180),
    padre_externo_cultivar VARCHAR(150),
    padre_externo_codigo VARCHAR(100),
    padre_externo_procedencia VARCHAR(200),
    padre_externo_descripcion TEXT,
    fecha_polinizacion DATE,
    fecha_cosecha_capsula DATE,
    estado VARCHAR(50) NOT NULL,
    observaciones TEXT,
    creado_por INT,
    modificado_por INT,
    fecha_creacion TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    fecha_modificacion TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
        ON UPDATE CURRENT_TIMESTAMP,
    CHECK (tipo_cruce = 'self' OR planta_madre_id <> planta_padre_id),
    FOREIGN KEY (planta_madre_id) REFERENCES plantas(id) ON DELETE RESTRICT,
    FOREIGN KEY (planta_padre_id) REFERENCES plantas(id) ON DELETE RESTRICT,
    FOREIGN KEY (creado_por) REFERENCES usuarios(id) ON DELETE SET NULL,
    FOREIGN KEY (modificado_por) REFERENCES usuarios(id) ON DELETE SET NULL
) ENGINE=InnoDB;

CREATE TABLE lotes (
    id INT AUTO_INCREMENT PRIMARY KEY,
    codigo VARCHAR(70) NOT NULL UNIQUE,
    cruce_id INT NOT NULL,
    fecha_siembra DATE,
    cantidad_inicial INT,
    cantidad_actual INT,
    etapa_actual VARCHAR(100),
    estado VARCHAR(50) NOT NULL,
    ubicacion VARCHAR(150),
    observaciones TEXT,
    creado_por INT,
    modificado_por INT,
    fecha_creacion TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    fecha_modificacion TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
        ON UPDATE CURRENT_TIMESTAMP,
    FOREIGN KEY (cruce_id) REFERENCES cruces(id) ON DELETE RESTRICT,
    FOREIGN KEY (creado_por) REFERENCES usuarios(id) ON DELETE SET NULL,
    FOREIGN KEY (modificado_por) REFERENCES usuarios(id) ON DELETE SET NULL
) ENGINE=InnoDB;

ALTER TABLE plantas
    ADD CONSTRAINT fk_plantas_lote_origen
    FOREIGN KEY (lote_origen_id) REFERENCES lotes(id) ON DELETE RESTRICT;

CREATE TABLE subcultivos (
    id INT AUTO_INCREMENT PRIMARY KEY,
    lote_id INT NOT NULL,
    numero_subcultivo INT NOT NULL,
    fecha DATE NOT NULL,
    medio_cultivo VARCHAR(150),
    etapa VARCHAR(100),
    cantidad_transferida INT,
    cantidad_descartada INT,
    numero_frascos INT,
    responsable VARCHAR(150),
    estado VARCHAR(50) NOT NULL,
    observaciones TEXT,
    creado_por INT,
    modificado_por INT,
    fecha_creacion TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    fecha_modificacion TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
        ON UPDATE CURRENT_TIMESTAMP,
    FOREIGN KEY (lote_id) REFERENCES lotes(id) ON DELETE RESTRICT,
    FOREIGN KEY (creado_por) REFERENCES usuarios(id) ON DELETE SET NULL,
    FOREIGN KEY (modificado_por) REFERENCES usuarios(id) ON DELETE SET NULL,
    UNIQUE (lote_id, numero_subcultivo)
) ENGINE=InnoDB;

ALTER TABLE plantas
    ADD CONSTRAINT fk_plantas_subcultivo_origen
    FOREIGN KEY (subcultivo_origen_id)
    REFERENCES subcultivos(id) ON DELETE RESTRICT;
