import { Kafka } from 'kafkajs'

const kafka = new Kafka({
  clientId: 'gevensoft-test',
  brokers: ['localhost:9092']
})

const producer = kafka.producer()
const consumer = kafka.consumer({ groupId: 'test-group' })

async function main() {
  console.log('Conectando a Kafka...')
  await producer.connect()
  await consumer.connect()

  await consumer.subscribe({ topic: 'test', fromBeginning: true })

  // El consumidor escucha en segundo plano
  consumer.run({
    eachMessage: async ({ message }) => {
      console.log('Mensaje recibido:', message.value.toString())
      await consumer.disconnect()
      await producer.disconnect()
    }
  })

  // El productor envía un mensaje
  await producer.send({
    topic: 'test',
    messages: [{ value: 'Hola desde Kafka' }]
  })

  console.log('Mensaje enviado — esperando respuesta...')
}

main().catch(err => {
  console.error('Error:', err.message)
  process.exit(1)
})
