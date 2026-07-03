-- =============================================
-- DATOS DE PRUEBA — Restaurante El Patio
-- =============================================

BEGIN;

-- Moneda
INSERT INTO moneda (id, codigo, nombre, simbolo) VALUES (1, 'EUR', 'Euro', '€') ON CONFLICT (id) DO NOTHING;

-- Configuracion decimales
INSERT INTO configuracion_decimales (id, clave, valor) VALUES
  (1, 'precio', '2'),
  (2, 'cantidad', '3'),
  (3, 'total', '2')
ON CONFLICT (id) DO NOTHING;

-- Configuracion
INSERT INTO configuracion (id, id_moneda, id_configuracion_decimales) VALUES (1, 1, 1) ON CONFLICT (id) DO NOTHING;

-- Empresa
INSERT INTO empresa (id, nombre, razon_social, cif, direccion, codigo_postal, poblacion, provincia, pais, telefono, email, activo) VALUES
  (1, 'Restaurante El Patio', 'El Patio S.L.', 'B12345678', 'Calle Mayor 15', '28001', 'Madrid', 'Madrid', 'España', '911234567', 'info@elpatio.es', true)
ON CONFLICT (id) DO NOTHING;

-- Sucursal
INSERT INTO sucursal (id, id_empresa, id_configuracion, nombre) VALUES (1, 1, 1, 'El Patio - Local Principal') ON CONFLICT (id) DO NOTHING;

-- Impuestos
INSERT INTO impuesto (id, tipo, cantidad, activado) VALUES
  (1, 'IVA 10%', 10.00, true),
  (2, 'IVA 21%', 21.00, true),
  (3, 'IVA 0%',   0.00, true)
ON CONFLICT (id) DO NOTHING;

-- Unidades de medida
INSERT INTO unidad_medida (id, nombre, descripcion, simbolo) VALUES
  (1, 'Unidad',  'Unidad',  'ud'),
  (2, 'Ración',  'Ración',  'rac'),
  (3, 'Botella', 'Botella', 'bot'),
  (4, 'Copa',    'Copa',    'cop')
ON CONFLICT (id) DO NOTHING;

-- Tipo documento identidad
INSERT INTO tipo_documento_identidad (id, nombre, activo) VALUES
  (1, 'DNI',       true),
  (2, 'NIE',       true),
  (3, 'Pasaporte', true)
ON CONFLICT (id) DO NOTHING;

-- Permisos
INSERT INTO permiso (id, nombre,
  ccrearcliente, ceditarcliente, clistarcliente,
  ccrearproveedor, ceditarproveedor, clistarproveedor,
  ccrearempleado, ceditarempleado, clistarempleado, activo) VALUES
  (1, 'Administrador', true,  true,  true,  true,  true,  true,  true,  true,  true,  true),
  (2, 'Camarero',      false, false, true,  false, false, false, false, false, false, true),
  (3, 'Cocinero',      false, false, false, false, false, false, false, false, false, true)
ON CONFLICT (id) DO NOTHING;

-- Tarifas
INSERT INTO tarifa (id, nombre, descripcion, activa) VALUES
  (1, 'Tarifa General',  'Tarifa estándar del restaurante', true),
  (2, 'Tarifa Terraza',  'Tarifa para consumo en terraza',  true)
ON CONFLICT (id) DO NOTHING;

-- Entidades — Clientes (id_tipo_entidad=1)
INSERT INTO entidad (id, id_tipo_documento, id_tipo_entidad, numero_documento, nombre, apellidos, email, telefono1, id_tarifa, id_permiso, activo) VALUES
  (1, 1, 1, '12345678A', 'Carlos',  'García López',      'carlos.garcia@email.com',   '600111222', 1, null, true),
  (2, 1, 1, '23456789B', 'María',   'Martínez Ruiz',     'maria.martinez@email.com',  '600222333', 1, null, true),
  (3, 1, 1, '34567890C', 'Pedro',   'Sánchez Mora',      'pedro.sanchez@email.com',   '600333444', 1, null, true),
  (4, 1, 1, '45678901D', 'Ana',     'López Fernández',   'ana.lopez@email.com',       '600444555', 1, null, true),
  (5, 1, 1, '56789012E', 'Luis',    'González Pérez',    'luis.gonzalez@email.com',   '600555666', 1, null, true)
ON CONFLICT (id) DO NOTHING;

-- Entidades — Empleados (id_tipo_entidad=3)
INSERT INTO entidad (id, id_tipo_documento, id_tipo_entidad, numero_documento, nombre, apellidos, email, telefono1, id_tarifa, id_permiso, activo) VALUES
  (10, 1, 3, '11111111A', 'Roberto', 'Jiménez Castro', 'roberto@elpatio.es', '610100200', 1, 1, true),
  (11, 1, 3, '22222222B', 'Laura',   'Moreno Vega',    'laura@elpatio.es',   '610200300', 1, 2, true),
  (12, 1, 3, '33333333C', 'Miguel',  'Romero Gil',     'miguel@elpatio.es',  '610300400', 1, 2, true),
  (13, 1, 3, '44444444D', 'Elena',   'Torres Blanco',  'elena@elpatio.es',   '610400500', 1, 2, true),
  (14, 1, 3, '55555555E', 'Antonio', 'Díaz Rubio',     'antonio@elpatio.es', '610500600', 1, 3, true)
ON CONFLICT (id) DO NOTHING;

-- Zonas del restaurante
INSERT INTO zona (id, id_sucursal, nombre) VALUES
  (1, 1, 'Interior'),
  (2, 1, 'Terraza'),
  (3, 1, 'Barra')
ON CONFLICT (id) DO NOTHING;

-- Mesas
INSERT INTO mesa (id, id_zona, nombre, posicion_x, posicion_y, tam_alto, tam_ancho, max_comensales, orden) VALUES
  (1,  1, 'Mesa 1',    100, 100, 60, 80, 4, 1),
  (2,  1, 'Mesa 2',    200, 100, 60, 80, 4, 2),
  (3,  1, 'Mesa 3',    300, 100, 60, 80, 6, 3),
  (4,  1, 'Mesa 4',    100, 200, 60, 80, 4, 4),
  (5,  1, 'Mesa 5',    200, 200, 60, 80, 4, 5),
  (6,  1, 'Mesa 6',    300, 200, 60, 120, 8, 6),
  (7,  2, 'Terraza 1', 100, 100, 60, 80, 4, 7),
  (8,  2, 'Terraza 2', 200, 100, 60, 80, 4, 8),
  (9,  2, 'Terraza 3', 300, 100, 60, 80, 4, 9),
  (10, 2, 'Terraza 4', 400, 100, 60, 80, 6, 10),
  (11, 3, 'Barra',     100, 100, 40, 200, 6, 11)
ON CONFLICT (id) DO NOTHING;

-- Almacén y localización
INSERT INTO almacen    (id, id_sucursal, nombre)  VALUES (1, 1, 'Almacén Principal') ON CONFLICT (id) DO NOTHING;
INSERT INTO localizacion (id, nombre)             VALUES (1, 'Principal')            ON CONFLICT (id) DO NOTHING;

-- Categorías del menú
INSERT INTO categoria (id, nombre, id_padre) VALUES
  (1, 'Entrantes',         null),
  (2, 'Platos Principales', null),
  (3, 'Postres',            null),
  (4, 'Bebidas',            null),
  (5, 'Vinos y Cervezas',   null)
ON CONFLICT (id) DO NOTHING;

-- Artículos (platos y bebidas)
INSERT INTO articulo (id, id_unidad_medida, nombre, maneja_stock, descripcion_corta, descripcion_larga, id_impuesto, precio_base, coste_base, referencia) VALUES
  (1,  2, 'Jamón Ibérico',        false, 'Jamón ibérico de bellota cortado a mano',          'Exquisito jamón ibérico de bellota con curación mínima de 36 meses, cortado a mano. Acompañado de pan con tomate y aceite virgen extra.',                                                    1, 18.50, 8.00,  'ENT-001'),
  (2,  2, 'Croquetas Caseras',    true,  'Croquetas de jamón y bechamel caseras',             'Croquetas artesanales con jamón ibérico y bechamel cremosa. Crujientes por fuera y tiernas por dentro. Ración de 8 unidades.',                                                               1,  9.50, 3.00,  'ENT-002'),
  (3,  2, 'Ensalada Mixta',       true,  'Ensalada fresca con verduras de temporada',         'Ensalada con lechuga, tomate, cebolla, aceitunas, atún, huevo cocido y espárragos. Aliñada con aceite de oliva virgen extra y vinagre de Jerez.',                                            1,  7.50, 2.50,  'ENT-003'),
  (4,  2, 'Pan con Tomate',       true,  'Pan artesano con tomate natural y aceite',          'Pan de pueblo tostado con tomate natural rallado y aceite de oliva virgen extra.',                                                                                                            1,  4.50, 1.00,  'ENT-004'),
  (5,  2, 'Tabla de Quesos',      false, 'Selección de quesos nacionales e internacionales',  'Cinco variedades de quesos: manchego curado, brie, azul, cabra y gouda. Acompañados de mermelada de higos y nueces.',                                                                        1, 14.00, 5.50,  'ENT-005'),
  (6,  2, 'Paella Valenciana',    true,  'Paella tradicional valenciana para dos personas',   'Auténtica paella valenciana con pollo, conejo, judías verdes, garrofó y azafrán. Cocinada en paellera de hierro. Mínimo para dos personas.',                                                 1, 22.00, 8.00,  'PRI-001'),
  (7,  2, 'Secreto Ibérico',      true,  'Secreto ibérico a la plancha con guarnición',      'Secreto ibérico de cerdo de bellota a la plancha en su punto. Servido con patatas bravas y pimientos de Padrón. Aproximadamente 300g.',                                                      1, 19.50, 7.00,  'PRI-002'),
  (8,  2, 'Merluza a la Romana',  true,  'Merluza fresca rebozada con salsa verde',           'Filetes de merluza fresca del Cantábrico rebozados en tempura ligera. Acompañados de salsa verde casera y patatas panaderas.',                                                               1, 17.50, 6.50,  'PRI-003'),
  (9,  2, 'Pollo Asado',          true,  'Medio pollo asado al horno con hierbas',            'Medio pollo de corral asado lentamente con hierbas aromáticas, ajo y limón. Servido con patatas asadas y ensalada.',                                                                         1, 14.50, 5.00,  'PRI-004'),
  (10, 2, 'Cocido Madrileño',     false, 'Cocido tradicional madrileño tres vuelcos',         'Cocido madrileño tradicional en tres vuelcos: sopa de fideos, garbanzos con verduras, y carnes (morcillo, chorizo, morcilla y tocino). Solo disponible los jueves.',                        1, 16.50, 6.00,  'PRI-005'),
  (11, 1, 'Tarta de Queso',       true,  'Tarta de queso casera estilo La Viña',              'Tarta de queso cremosa con textura perfecta entre cremosa y cuajada. Servida con mermelada de frutos rojos.',                                                                                1,  6.50, 2.00,  'POS-001'),
  (12, 1, 'Flan Casero',          true,  'Flan de huevo casero con caramelo',                 'Flan de huevo elaborado con huevos frescos, leche entera y vainilla natural. Bañado en caramelo tostado y servido con nata montada.',                                                        1,  5.00, 1.50,  'POS-002'),
  (13, 1, 'Brownie con Helado',   true,  'Brownie de chocolate con helado de vainilla',       'Brownie de chocolate negro tibio con bola de helado artesanal de vainilla y sirope de chocolate caliente.',                                                                                  1,  7.00, 2.50,  'POS-003'),
  (14, 1, 'Agua Mineral',         true,  'Agua mineral natural o con gas 50cl',               'Agua mineral natural o con gas en botella de 50cl.',                                                                                                                                          1,  2.00, 0.50,  'BEB-001'),
  (15, 4, 'Refresco',             true,  'Refresco en lata',                                  'Refresco en lata: Coca-Cola, Fanta naranja, Fanta limón, Sprite o Schweppes.',                                                                                                              1,  3.00, 0.80,  'BEB-002'),
  (16, 4, 'Café Solo',            true,  'Café espresso',                                     'Café espresso de mezcla natural.',                                                                                                                                                             1,  1.50, 0.30,  'BEB-003'),
  (17, 4, 'Café con Leche',       true,  'Café con leche',                                    'Café con leche en vaso o taza.',                                                                                                                                                               1,  1.80, 0.40,  'BEB-004'),
  (18, 4, 'Cerveza',              true,  'Caña de cerveza rubia 25cl',                        'Caña de cerveza rubia de grifo bien fría, 25cl.',                                                                                                                                             1,  2.50, 0.60,  'BEB-005'),
  (19, 4, 'Vino Tinto Copa',      true,  'Copa de vino tinto Rioja Crianza',                  'Copa de vino tinto de la casa, Rioja Crianza.',                                                                                                                                               1,  3.50, 1.00,  'VIN-001'),
  (20, 4, 'Vino Blanco Copa',     true,  'Copa de vino blanco Albariño',                      'Copa de vino blanco de la casa, Albariño.',                                                                                                                                                   1,  3.50, 1.00,  'VIN-002'),
  (21, 3, 'Vino Tinto Botella',   true,  'Botella de vino tinto Rioja Crianza 75cl',          'Botella de vino tinto Rioja Crianza 75cl. Perfecto maridaje con carnes y platos principales.',                                                                                               2, 18.00, 7.00,  'VIN-003'),
  (22, 3, 'Vino Blanco Botella',  true,  'Botella de vino blanco Albariño 75cl',              'Botella de Albariño de las Rías Baixas 75cl. Ideal con pescados y mariscos.',                                                                                                                2, 20.00, 8.00,  'VIN-004')
ON CONFLICT (id) DO NOTHING;

-- Variantes (una por artículo)
INSERT INTO variante (id, id_articulo, nombre, precio, coste) VALUES
  (1,  1,  'Jamón Ibérico',       18.50, 8.00),
  (2,  2,  'Croquetas Caseras',    9.50, 3.00),
  (3,  3,  'Ensalada Mixta',       7.50, 2.50),
  (4,  4,  'Pan con Tomate',       4.50, 1.00),
  (5,  5,  'Tabla de Quesos',     14.00, 5.50),
  (6,  6,  'Paella Valenciana',   22.00, 8.00),
  (7,  7,  'Secreto Ibérico',     19.50, 7.00),
  (8,  8,  'Merluza a la Romana', 17.50, 6.50),
  (9,  9,  'Pollo Asado',         14.50, 5.00),
  (10, 10, 'Cocido Madrileño',    16.50, 6.00),
  (11, 11, 'Tarta de Queso',       6.50, 2.00),
  (12, 12, 'Flan Casero',          5.00, 1.50),
  (13, 13, 'Brownie con Helado',   7.00, 2.50),
  (14, 14, 'Agua Mineral',         2.00, 0.50),
  (15, 15, 'Refresco',             3.00, 0.80),
  (16, 16, 'Café Solo',            1.50, 0.30),
  (17, 17, 'Café con Leche',       1.80, 0.40),
  (18, 18, 'Cerveza',              2.50, 0.60),
  (19, 19, 'Vino Tinto Copa',      3.50, 1.00),
  (20, 20, 'Vino Blanco Copa',     3.50, 1.00),
  (21, 21, 'Vino Tinto Botella',  18.00, 7.00),
  (22, 22, 'Vino Blanco Botella', 20.00, 8.00)
ON CONFLICT (id) DO NOTHING;

-- Stock
INSERT INTO stock (id, id_almacen, id_variante, cantidad, id_localizacion) VALUES
  (1,  1, 2,  50, 1),
  (2,  1, 3,  20, 1),
  (3,  1, 4,  30, 1),
  (4,  1, 6,  10, 1),
  (5,  1, 7,  15, 1),
  (6,  1, 8,  12, 1),
  (7,  1, 9,  20, 1),
  (8,  1, 11,  8, 1),
  (9,  1, 12, 10, 1),
  (10, 1, 13,  8, 1),
  (11, 1, 14, 48, 1),
  (12, 1, 15, 60, 1),
  (13, 1, 16, 100, 1),
  (14, 1, 17, 100, 1),
  (15, 1, 18, 80, 1),
  (16, 1, 19, 40, 1),
  (17, 1, 20, 30, 1),
  (18, 1, 21, 12, 1),
  (19, 1, 22,  8, 1)
ON CONFLICT (id) DO NOTHING;

-- Categorías asociadas
INSERT INTO categoria_asociada (id_categoria, id_articulo, orden) VALUES
  (1,  1, 1), (1,  2, 2), (1,  3, 3), (1,  4, 4), (1,  5, 5),
  (2,  6, 1), (2,  7, 2), (2,  8, 3), (2,  9, 4), (2, 10, 5),
  (3, 11, 1), (3, 12, 2), (3, 13, 3),
  (4, 14, 1), (4, 15, 2), (4, 16, 3), (4, 17, 4), (4, 18, 5),
  (5, 19, 1), (5, 20, 2), (5, 21, 3), (5, 22, 4)
ON CONFLICT (id_categoria, id_articulo) DO NOTHING;

-- Tipos de documento
INSERT INTO tipo_documento_gestion (id, nombre, descripcion, codigo, activo) VALUES
  (1, 'Ticket',              'Ticket de venta',        'TK',  true),
  (2, 'Factura',             'Factura de venta',       'FAC', true),
  (3, 'Factura Rectificativa','Factura rectificativa', 'FR',  true)
ON CONFLICT (id) DO NOTHING;

-- Estados de documento
INSERT INTO estado_documento (id, nombre, descripcion) VALUES
  (1, 'Abierto',  'Documento abierto pendiente de cobro'),
  (2, 'Cerrado',  'Documento cerrado y cobrado'),
  (3, 'Anulado',  'Documento anulado')
ON CONFLICT (id) DO NOTHING;

-- Series de documento
INSERT INTO serie_documento (id, serie, id_tipo_documento) VALUES
  (1, 'TK2025',  1),
  (2, 'FAC2025', 2)
ON CONFLICT (id) DO NOTHING;

-- Formas de pago
INSERT INTO forma_pago (id, nombre, afecta_caja, requiere_tpv, requiere_ccc) VALUES
  (1, 'Efectivo', true,  false, false),
  (2, 'Tarjeta',  true,  true,  false),
  (3, 'Bizum',    false, false, false)
ON CONFLICT (id) DO NOTHING;

-- Documentos (tickets de los últimos 30 días)
INSERT INTO cab_documento (id_documento, id_sucursal, id_serie, id_tipo_documento, numero, anio, id_entidad, fecha, id_empleado, id_estado_documento) VALUES
  (1,  1, 1, 1, 'TK2025-0001', 2025, 1, CURRENT_DATE - 29, 11, 2),
  (2,  1, 1, 1, 'TK2025-0002', 2025, 2, CURRENT_DATE - 28, 12, 2),
  (3,  1, 1, 1, 'TK2025-0003', 2025, 3, CURRENT_DATE - 27, 13, 2),
  (4,  1, 1, 1, 'TK2025-0004', 2025, 1, CURRENT_DATE - 25, 11, 2),
  (5,  1, 1, 1, 'TK2025-0005', 2025, 4, CURRENT_DATE - 22, 12, 2),
  (6,  1, 1, 1, 'TK2025-0006', 2025, 2, CURRENT_DATE - 20, 13, 2),
  (7,  1, 1, 1, 'TK2025-0007', 2025, 5, CURRENT_DATE - 18, 11, 2),
  (8,  1, 1, 1, 'TK2025-0008', 2025, 3, CURRENT_DATE - 15, 12, 2),
  (9,  1, 1, 1, 'TK2025-0009', 2025, 1, CURRENT_DATE - 12, 13, 2),
  (10, 1, 1, 1, 'TK2025-0010', 2025, 4, CURRENT_DATE - 10, 11, 2),
  (11, 1, 1, 1, 'TK2025-0011', 2025, 2, CURRENT_DATE - 8,  12, 2),
  (12, 1, 1, 1, 'TK2025-0012', 2025, 5, CURRENT_DATE - 6,  13, 2),
  (13, 1, 1, 1, 'TK2025-0013', 2025, 3, CURRENT_DATE - 4,  11, 2),
  (14, 1, 1, 1, 'TK2025-0014', 2025, 1, CURRENT_DATE - 2,  12, 2),
  (15, 1, 1, 1, 'TK2025-0015', 2025, 2, CURRENT_DATE - 1,  13, 1)
ON CONFLICT (id_documento) DO NOTHING;

-- Líneas de documentos (id_impuesto: 1=IVA10%, 2=IVA21% para botellas de vino)
INSERT INTO body_documento (id, id_documento, id_variante, concepto, precio, cantidad, iva, total_linea, orden, id_impuesto) VALUES
  (1,  1,  2,  'Croquetas Caseras',    9.50, 2, 10.00, 19.00, 1, 1),
  (2,  1,  7,  'Secreto Ibérico',     19.50, 1, 10.00, 19.50, 2, 1),
  (3,  1,  19, 'Vino Tinto Copa',      3.50, 2, 10.00,  7.00, 3, 1),
  (4,  2,  3,  'Ensalada Mixta',       7.50, 1, 10.00,  7.50, 1, 1),
  (5,  2,  8,  'Merluza a la Romana', 17.50, 1, 10.00, 17.50, 2, 1),
  (6,  2,  11, 'Tarta de Queso',       6.50, 1, 10.00,  6.50, 3, 1),
  (7,  2,  16, 'Café Solo',            1.50, 2, 10.00,  3.00, 4, 1),
  (8,  3,  6,  'Paella Valenciana',   22.00, 2, 10.00, 44.00, 1, 1),
  (9,  3,  21, 'Vino Tinto Botella',  18.00, 1, 21.00, 18.00, 2, 2),
  (10, 3,  14, 'Agua Mineral',         2.00, 2, 10.00,  4.00, 3, 1),
  (11, 4,  1,  'Jamón Ibérico',       18.50, 1, 10.00, 18.50, 1, 1),
  (12, 4,  9,  'Pollo Asado',         14.50, 1, 10.00, 14.50, 2, 1),
  (13, 4,  18, 'Cerveza',              2.50, 3, 10.00,  7.50, 3, 1),
  (14, 5,  5,  'Tabla de Quesos',     14.00, 1, 10.00, 14.00, 1, 1),
  (15, 5,  22, 'Vino Blanco Botella', 20.00, 1, 21.00, 20.00, 2, 2),
  (16, 6,  4,  'Pan con Tomate',       4.50, 2, 10.00,  9.00, 1, 1),
  (17, 6,  7,  'Secreto Ibérico',     19.50, 2, 10.00, 39.00, 2, 1),
  (18, 6,  13, 'Brownie con Helado',   7.00, 2, 10.00, 14.00, 3, 1),
  (19, 6,  17, 'Café con Leche',       1.80, 2, 10.00,  3.60, 4, 1),
  (20, 7,  10, 'Cocido Madrileño',    16.50, 3, 10.00, 49.50, 1, 1),
  (21, 7,  14, 'Agua Mineral',         2.00, 3, 10.00,  6.00, 2, 1),
  (22, 7,  12, 'Flan Casero',          5.00, 3, 10.00, 15.00, 3, 1),
  (23, 8,  2,  'Croquetas Caseras',    9.50, 1, 10.00,  9.50, 1, 1),
  (24, 8,  3,  'Ensalada Mixta',       7.50, 1, 10.00,  7.50, 2, 1),
  (25, 8,  8,  'Merluza a la Romana', 17.50, 2, 10.00, 35.00, 3, 1),
  (26, 8,  20, 'Vino Blanco Copa',     3.50, 2, 10.00,  7.00, 4, 1),
  (27, 9,  6,  'Paella Valenciana',   22.00, 2, 10.00, 44.00, 1, 1),
  (28, 9,  5,  'Tabla de Quesos',     14.00, 1, 10.00, 14.00, 2, 1),
  (29, 9,  21, 'Vino Tinto Botella',  18.00, 1, 21.00, 18.00, 3, 2),
  (30, 10, 9,  'Pollo Asado',         14.50, 2, 10.00, 29.00, 1, 1),
  (31, 10, 4,  'Pan con Tomate',       4.50, 2, 10.00,  9.00, 2, 1),
  (32, 10, 19, 'Vino Tinto Copa',      3.50, 4, 10.00, 14.00, 3, 1),
  (33, 10, 11, 'Tarta de Queso',       6.50, 2, 10.00, 13.00, 4, 1),
  (34, 11, 1,  'Jamón Ibérico',       18.50, 1, 10.00, 18.50, 1, 1),
  (35, 11, 7,  'Secreto Ibérico',     19.50, 1, 10.00, 19.50, 2, 1),
  (36, 11, 18, 'Cerveza',              2.50, 2, 10.00,  5.00, 3, 1),
  (37, 12, 2,  'Croquetas Caseras',    9.50, 2, 10.00, 19.00, 1, 1),
  (38, 12, 6,  'Paella Valenciana',   22.00, 2, 10.00, 44.00, 2, 1),
  (39, 12, 21, 'Vino Tinto Botella',  18.00, 1, 21.00, 18.00, 3, 2),
  (40, 12, 13, 'Brownie con Helado',   7.00, 2, 10.00, 14.00, 4, 1),
  (41, 13, 5,  'Tabla de Quesos',     14.00, 1, 10.00, 14.00, 1, 1),
  (42, 13, 10, 'Cocido Madrileño',    16.50, 2, 10.00, 33.00, 2, 1),
  (43, 13, 22, 'Vino Blanco Botella', 20.00, 1, 21.00, 20.00, 3, 2),
  (44, 14, 3,  'Ensalada Mixta',       7.50, 2, 10.00, 15.00, 1, 1),
  (45, 14, 8,  'Merluza a la Romana', 17.50, 2, 10.00, 35.00, 2, 1),
  (46, 14, 12, 'Flan Casero',          5.00, 2, 10.00, 10.00, 3, 1),
  (47, 14, 16, 'Café Solo',            1.50, 2, 10.00,  3.00, 4, 1),
  (48, 15, 4,  'Pan con Tomate',       4.50, 1, 10.00,  4.50, 1, 1),
  (49, 15, 9,  'Pollo Asado',         14.50, 1, 10.00, 14.50, 2, 1)
ON CONFLICT (id) DO NOTHING;

-- Cobros (tickets 1-14 cerrados)
INSERT INTO cobro (id, id_documento, id_empleado, id_forma_pago, fecha, importe) VALUES
  (1,  1,  11, 2, CURRENT_DATE - 29, 45.50),
  (2,  2,  12, 1, CURRENT_DATE - 28, 34.50),
  (3,  3,  13, 2, CURRENT_DATE - 27, 66.00),
  (4,  4,  11, 1, CURRENT_DATE - 25, 40.50),
  (5,  5,  12, 2, CURRENT_DATE - 22, 34.00),
  (6,  6,  13, 3, CURRENT_DATE - 20, 65.60),
  (7,  7,  11, 1, CURRENT_DATE - 18, 70.50),
  (8,  8,  12, 2, CURRENT_DATE - 15, 59.00),
  (9,  9,  13, 2, CURRENT_DATE - 12, 76.00),
  (10, 10, 11, 1, CURRENT_DATE - 10, 65.00),
  (11, 11, 12, 2, CURRENT_DATE - 8,  43.00),
  (12, 12, 13, 1, CURRENT_DATE - 6,  95.00),
  (13, 13, 11, 2, CURRENT_DATE - 4,  67.00),
  (14, 14, 12, 3, CURRENT_DATE - 2,  63.00)
ON CONFLICT (id) DO NOTHING;

-- Fichajes empleados (últimos 5 días)
-- Miguel no fichó salida ayer — anomalía detectable por el agente
INSERT INTO fichaje_empleado (id, id_entidad_empleado, id_sucursal, id_tipo_movimiento, fecha_hora) VALUES
  (1,  11, 1, 1, CURRENT_TIMESTAMP - interval '5 days' + interval '9 hours'),
  (2,  11, 1, 2, CURRENT_TIMESTAMP - interval '5 days' + interval '17 hours'),
  (3,  11, 1, 1, CURRENT_TIMESTAMP - interval '4 days' + interval '9 hours'),
  (4,  11, 1, 2, CURRENT_TIMESTAMP - interval '4 days' + interval '17 hours 30 minutes'),
  (5,  11, 1, 1, CURRENT_TIMESTAMP - interval '3 days' + interval '9 hours'),
  (6,  11, 1, 2, CURRENT_TIMESTAMP - interval '3 days' + interval '17 hours'),
  (7,  11, 1, 1, CURRENT_TIMESTAMP - interval '2 days' + interval '9 hours'),
  (8,  11, 1, 2, CURRENT_TIMESTAMP - interval '2 days' + interval '17 hours'),
  (9,  11, 1, 1, CURRENT_TIMESTAMP - interval '1 day'  + interval '9 hours'),
  (10, 11, 1, 2, CURRENT_TIMESTAMP - interval '1 day'  + interval '17 hours'),
  (11, 12, 1, 1, CURRENT_TIMESTAMP - interval '5 days' + interval '10 hours'),
  (12, 12, 1, 2, CURRENT_TIMESTAMP - interval '5 days' + interval '18 hours'),
  (13, 12, 1, 1, CURRENT_TIMESTAMP - interval '4 days' + interval '10 hours'),
  (14, 12, 1, 2, CURRENT_TIMESTAMP - interval '4 days' + interval '18 hours'),
  (15, 12, 1, 1, CURRENT_TIMESTAMP - interval '3 days' + interval '10 hours'),
  (16, 12, 1, 2, CURRENT_TIMESTAMP - interval '3 days' + interval '18 hours'),
  (17, 12, 1, 1, CURRENT_TIMESTAMP - interval '2 days' + interval '10 hours'),
  (18, 12, 1, 2, CURRENT_TIMESTAMP - interval '2 days' + interval '18 hours'),
  (19, 12, 1, 1, CURRENT_TIMESTAMP - interval '1 day'  + interval '10 hours'),
  (20, 13, 1, 1, CURRENT_TIMESTAMP - interval '5 days' + interval '13 hours'),
  (21, 13, 1, 2, CURRENT_TIMESTAMP - interval '5 days' + interval '21 hours'),
  (22, 13, 1, 1, CURRENT_TIMESTAMP - interval '4 days' + interval '13 hours'),
  (23, 13, 1, 2, CURRENT_TIMESTAMP - interval '4 days' + interval '21 hours'),
  (24, 13, 1, 1, CURRENT_TIMESTAMP - interval '3 days' + interval '13 hours'),
  (25, 13, 1, 2, CURRENT_TIMESTAMP - interval '3 days' + interval '21 hours'),
  (26, 13, 1, 1, CURRENT_TIMESTAMP - interval '2 days' + interval '13 hours'),
  (27, 13, 1, 2, CURRENT_TIMESTAMP - interval '2 days' + interval '21 hours'),
  (28, 13, 1, 1, CURRENT_TIMESTAMP - interval '1 day'  + interval '13 hours'),
  (29, 13, 1, 2, CURRENT_TIMESTAMP - interval '1 day'  + interval '21 hours')
ON CONFLICT (id) DO NOTHING;

COMMIT;

SELECT 'Datos de prueba del Restaurante El Patio insertados correctamente' AS resultado;
