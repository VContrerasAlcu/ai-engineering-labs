import pg from 'pg'
import { Kafka } from 'kafkajs'

const { Client } = pg

const DB_CONFIG = {
  host: 'localhost',
  port: 5435,
  database: 'gevensoft_gestion',
  user: 'gevensoft',
  password: process.env.DB_PASSWORD
}

const kafka = new Kafka({ clientId: 'gevensoft-productor', brokers: ['localhost:9092', 'localhost:9093', 'localhost:9094'] })
const producer = kafka.producer()

async function main() {
  await producer.connect()
  console.log('Productor Kafka conectado\n')

  const listener = new Client(DB_CONFIG)
  await listener.connect()
  await listener.query('LISTEN articulo_cambio')
  console.log('Escuchando cambios en Postgres (Ctrl+C para detener)\n')

  listener.on('notification', async (msg) => {
    const id = msg.payload
    console.log(`[${new Date().toLocaleTimeString()}] Cambio detectado → artículo id=${id}`)

    await producer.send({
      topic: 'articulos-cambios',
      messages: [{ key: id, value: id }]
    })

    console.log(`  → Publicado en Kafka`)
  })

  listener.on('error', (err) => {
    console.error('Error Postgres:', err.message)
    process.exit(1)
  })
}

main().catch(err => {
  console.error('Error:', err.message)
  process.exit(1)
})
