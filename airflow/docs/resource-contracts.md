# Resource requests

Optional connections/, runtimes/, resources/ and access/ folders. All fields are required; non-applicable fields are null. Security exceptions are manager-only. PostgreSQL network access is included in the Connection requests, not duplicated here. Worker CPU/RAM limits apply to its execution group and are not per-project reservations when shared.

Entrega operacional e responsabilidades: [handoff ao manager](manager-resource-delivery.md).
O pedido OAuth foi revisto para a aplicação de leitura dedicada; consumir o
hash atual através da descoberta nativa, sem reutilizar a autorização antiga.
