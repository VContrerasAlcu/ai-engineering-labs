// Script de prueba: verifica que Ollama responde desde el VPS
const OLLAMA_URL = 'http://vcontreras.es:11434'

async function testConexion() {
  console.log('1. Probando conexión con Ollama...')

  // Listar modelos disponibles
  const res = await fetch(`${OLLAMA_URL}/api/tags`)
  if (!res.ok) throw new Error(`Error HTTP: ${res.status}`)

  const { models } = await res.json()
  console.log('   Modelos disponibles:')
  models.forEach(m => console.log(`   - ${m.name}`))

  // Generar un embedding de prueba
  console.log('\n2. Generando embedding de prueba...')
  const resEmb = await fetch(`${OLLAMA_URL}/api/embeddings`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      model: 'nomic-embed-text',
      prompt: 'tornillo M8 acero inoxidable'
    })
  })

  if (!resEmb.ok) throw new Error(`Error HTTP: ${resEmb.status}`)

  const { embedding } = await resEmb.json()
  console.log(`   Dimensiones del vector: ${embedding.length}`)
  console.log(`   Primeros 5 valores: [${embedding.slice(0, 5).map(n => n.toFixed(4)).join(', ')}]`)
  console.log('\n✓ Conexión con Ollama funcionando correctamente')
}

testConexion().catch(err => {
  console.error('✗ Error:', err.message)
  process.exit(1)
})
