import { Kafka } from 'kafkajs'

// Tres brokers en el array — si uno cae, kafkajs usa los otros para obtener metadata
const kafka = new Kafka({
  clientId: 'gevensoft-cluster-test',
  brokers: ['localhost:9092', 'localhost:9093', 'localhost:9094']
})

const producer = kafka.producer()
const consumer = kafka.consumer({ groupId: 'cluster-test-group' })

async function main() {
  await producer.connect()
  await consumer.connect()
  await consumer.subscribe({ topic: 'articulos-cluster', fromBeginning: false })

  let recibidos = 0

  consumer.run({
    eachMessage: async ({ partition, message }) => {
      recibidos++
      console.log(`[partición ${partition}] mensaje ${recibidos}: "${message.value.toString()}"`)
    }
  })

  // Enviamos 9 mensajes — con 3 particiones, deberían repartirse ~3 por partición
  console.log('Enviando 9 mensajes al clúster...\n')
  for (let i = 1; i <= 9; i++) {
    await producer.send({
      topic: 'articulos-cluster',
      messages: [{ value: `mensaje-${i}` }]
    })
  }

  console.log('\nMensajes enviados. Ahora puedes probar la resiliencia:')
  console.log('  docker stop gevensoft-kafka-2')
  console.log('Y luego envía más mensajes con:')
  console.log('  node enviar-mensaje.js\n')

  // El consumidor sigue activo — Ctrl+C para salir
}

main().catch(err => {
  console.error('Error:', err.message)
  process.exit(1)
})
