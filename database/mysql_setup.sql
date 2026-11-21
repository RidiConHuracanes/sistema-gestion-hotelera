-- Crea la base de datos y el usuario de aplicación para el SGH (MySQL 8).
-- Ejecutar como root:  mysql -u root -p < database/mysql_setup.sql
-- Las tablas las crea Django con:  python manage.py migrate

CREATE DATABASE IF NOT EXISTS hotel_db
  CHARACTER SET utf8mb4
  COLLATE utf8mb4_unicode_ci;

CREATE USER IF NOT EXISTS 'hotel_user'@'%' IDENTIFIED BY 'cambie-esta-clave';

-- Principio de mínimo privilegio: solo el esquema del hotel.
GRANT SELECT, INSERT, UPDATE, DELETE, CREATE, ALTER, INDEX, REFERENCES, DROP
  ON hotel_db.* TO 'hotel_user'@'%';

-- Para ejecutar las pruebas automatizadas sobre MySQL, Django crea test_hotel_db:
GRANT ALL PRIVILEGES ON test_hotel_db.* TO 'hotel_user'@'%';

FLUSH PRIVILEGES;
