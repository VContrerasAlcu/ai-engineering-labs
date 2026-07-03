-- ─────────────────────────────────────────────────────────────────────────────
-- trigger-watcher.sql
--
-- Crea el trigger que avisa a watcher.js cuando un artículo cambia.
-- Aplicar UNA sola vez en la BD fuente (puerto 5435).
--
-- Uso desde psql:
--   \i trigger-watcher.sql
-- O desde línea de comandos:
--   psql -h localhost -p 5435 -U gevensoft -d gevensoft_gestion -f trigger-watcher.sql
-- ─────────────────────────────────────────────────────────────────────────────

-- Función que envía la notificación con el id del artículo modificado.
-- pg_notify(canal, mensaje) — el canal es el nombre que escucha watcher.js
CREATE OR REPLACE FUNCTION notificar_cambio_articulo()
RETURNS trigger AS $$
BEGIN
  PERFORM pg_notify('articulo_cambio', NEW.id::text);
  RETURN NEW;
END;
$$ LANGUAGE plpgsql;

-- Trigger que llama a la función anterior después de cada INSERT o UPDATE
DROP TRIGGER IF EXISTS trigger_articulo_cambio ON articulo;
CREATE TRIGGER trigger_articulo_cambio
AFTER INSERT OR UPDATE ON articulo
FOR EACH ROW EXECUTE FUNCTION notificar_cambio_articulo();
