# AI Engineering Labs

A hands-on learning journey through the AI engineering stack — from raw embeddings to production multi-agent systems. Each module is a self-contained experiment built on a real restaurant ERP dataset.

## Projects

### [WhatsApp ERP Agent](./whatsapp-bot/) — Main Portfolio Project

Production AI agent for restaurant management via WhatsApp. Fine-tuned LLM + LangGraph + PostgreSQL tools + role-based access + Langfuse observability.

---

## Modules

### 1. Embeddings + Vector Search (`scripts/`, `scripts-python/`)
- Generating embeddings with `nomic-embed-text` via Ollama
- Storing and querying vectors in **pgvector** (PostgreSQL extension)
- Semantic search with cosine distance
- Chunking strategies for long documents

### 2. ReAct Agent from Scratch (`scripts/agente.js`)
- Manual implementation of the **Thought → Action → Observation → Answer** loop
- No frameworks — pure logic to understand how agents work internally
- Max iterations guard, tool registry

### 3. LangChain + Qdrant (`scripts/agente-qdrant.js`, `scripts-python/agente_qdrant.py`)
- `createToolCallingAgent` (more reliable than ReAct for small models)
- **Qdrant** vector database: stateless HTTP REST, collection management
- PostgreSQL `LISTEN/NOTIFY` for real-time re-indexing (`watcher.js`)

### 4. LangGraph (`scripts-python/grafo_tienda.py`, `chat_tienda.py`)
- `StateGraph` with typed state, nodes, and conditional routing
- `MemorySaver` + `thread_id` for persistent conversation history
- Few-shot prompting within the graph

### 5. Advanced RAG (`multi-agent/hybrid_search.py`, `reranking.py`, `multi_query.py`)
- **Re-ranking**: reorder retrieved chunks by relevance (LLM-as-reranker)
- **Hybrid Search**: combine semantic search + BM25 keyword search with RRF fusion
- **Multi-query**: generate query reformulations, search with each, merge unique results

### 6. Kafka / Event Streaming (`scripts/productor-kafka.js`, `consumidor-kafka.js`)
- Redpanda (Kafka-compatible) with 3-broker cluster via Docker Compose
- Topics, partitions, offsets, consumer groups
- KafkaJS producer/consumer with group rebalancing

### 7. Multi-Agent Supervisor (`multi-agent/`)
- **Supervisor Pattern**: orchestrator LLM routes queries to specialist agents
- Specialist agents: `AgenteFichajes` (attendance) and `AgenteVentas` (sales)
- Synthesis node for final response consolidation

### 8. Guardrails (`multi-agent/validaciones.py`)
- Custom `Validator` classes with `@register_validator`
- **Input guardrail**: LLM-as-judge to block off-topic queries and prompt injection
- **Output guardrail**: regex + LLM to detect sensitive data in responses
- Two-layer pattern: regex first (fast, free) → LLM (robust, costly)

### 9. Streaming (`streaming/`)
- Token streaming with `llm.stream()` vs blocking `llm.invoke()`
- LangGraph event streaming with `.astream_events()`: tool events + LLM tokens
- **FastAPI + SSE** (Server-Sent Events) endpoint with a minimal chat frontend

### 10. LLM Caching (`streaming/`)
- **Exact cache** with SQLite via LangChain's global cache (`langchain.llm_cache`)
- **Semantic cache** built from scratch: Ollama embeddings + cosine similarity + JSON store
- Two-layer production pattern: exact cache → semantic cache → LLM

### 11. Vision / Multimodal (`vision/`)
- Image description and question answering with `llama-4-scout` (Groq)
- Structured data extraction from receipt photos (JSON output)
- Base64 image encoding, MIME type handling

### 12. Context Management (`context-management/`)
- **Truncation**: drop oldest messages when limit is reached
- **Summarization**: LLM summarizes old messages before discarding them
- Token approximation, comparison of information retained by each strategy
- Drop-in replacement for Redis-backed conversation memory

### 13. Fine-tuning (`scripts-python/dataset_whatsapp_bot.jsonl`)
- Dataset design: 97 examples in JSONL chat format (employee + admin roles)
- LoRA fine-tuning with Unsloth on Kaggle (T4 GPU)
- GGUF export (Q4_K_M) → Ollama deployment
- Evaluation: comparing base model vs fine-tuned responses

### 14. Kubernetes (conceptual) (`k8s/`)
- Deployment, Service, Ingress, Secret, PersistentVolumeClaim
- HPA (Horizontal Pod Autoscaler) with CPU metrics
- Traefik as Ingress Controller, TLS with cert-manager
- k3s for VPS deployment

---

## Infrastructure

| Service | Where | Purpose |
|---------|-------|---------|
| Ollama | VPS Docker | Local LLM inference + embeddings |
| PostgreSQL + pgvector | VPS Docker | ERP data + vector search |
| Qdrant | VPS Docker | Vector database |
| Redis | VPS Docker | Conversation history |
| Redpanda | Local Docker | Kafka-compatible message broker |
| Langfuse | Cloud | LLM observability + evaluation |
| Groq | Cloud API | Fast inference (Llama 4, Whisper) |
| Twilio | Cloud API | WhatsApp messaging |

---

## Stack

**Languages:** Python, JavaScript (Node.js)
**Frameworks:** LangChain, LangGraph, FastAPI, LangChain.js
**Databases:** PostgreSQL (pgvector), Qdrant, Redis
**LLMs:** Llama 3.2 (fine-tuned), Llama 4 Scout, nomic-embed-text
**Infra:** Docker, nginx, VPS, Kaggle (GPU training)
