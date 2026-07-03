import pg from 'pg'
import fs from 'fs'

const { Pool } = pg

const DB = new Pool({
  host: 'localhost',
  port: 5437,
  database: 'gevensoft_gestion',
  user: 'gevensoft',
  password: process.env.DB_PASSWORD
})

const ARCHIVO = './embeddings-articulos.json'

async function main() {
  const embeddings = JSON.parse(fs.readFileSync(ARCHIVO, 'utf-8'))
  console.log(`Procesando ${embeddings.length} embeddings...`)

  let insertados = 0
  let actualizados = 0

  for (const e of embeddings) {
    // ON CONFLICT: si (id_articulo, tipo) ya existe, actualiza texto y vector
    // Así el script es seguro de ejecutar varias veces sin perder datos
    const res = await DB.query(
      `INSERT INTO articulos_embeddings (id_articulo, tipo, texto, vector)
       VALUES ($1, $2, $3, $4::vector)
       ON CONFLICT (id_articulo, tipo) DO UPDATE
         SET texto  = EXCLUDED.texto,
             vector = EXCLUDED.vector
       RETURNING (xmax = 0) AS es_nuevo`,
      [e.id_articulo, e.tipo, e.texto, JSON.stringify(e.vector)]
    )

    const esNuevo = res.rows[0].es_nuevo
    if (esNuevo) {
      insertados++
      console.log(`  + [${e.id_articulo}] ${e.tipo}`)
    } else {
      actualizados++
      console.log(`  ~ [${e.id_articulo}] ${e.tipo} (actualizado)`)
    }
  }

  console.log(`\n✓ ${insertados} insertados, ${actualizados} actualizados`)
  await DB.end()
}

main().catch(err => {
  console.error('Error:', err.message)
  process.exit(1)
})
