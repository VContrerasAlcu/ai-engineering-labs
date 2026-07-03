import { Kafka } from 'kafkajs'

const kafka = new Kafka({
  clientId: 'gevensoft-sender',
  brokers: ['localhost:9092', 'localhost:9093', 'localhost:9094']
})

const producer = kafka.producer()

const texto = process.argv[2] || 'mensaje de prueba'

await producer.connect()
await producer.send({
  topic: 'articulos-cluster',
  messages: [{ value: texto }]
})
console.log(`Enviado: "${texto}"`)
await producer.disconnect()
