# C1s-flujo: Synthea sin FK declaradas

Relaciones evaluadas: 41 (40 FK del cargador + placeofservice).

| Relaciones usadas | Pacientes | Filas del subconjunto | Relaciones rotas | Filas rotas |
|---|---|---|---|---|
| ninguna | 85 | 85 | 0 de 41 | 0 |
| nombre | 85 | 50058 | 4 de 41 | 45612 |
| ampliado | 85 | 102558 | 0 de 41 | 0 |
| referencia (FK declaradas) | 85 | 102558 | 0 de 41 | 0 |

- **ninguna:** ninguna
- **nombre:** synthea.encounters.organization -> synthea.organizations.id: 3214; synthea.encounters.payer -> synthea.payers.id: 296; synthea.providers.organization -> synthea.organizations.id: 211; synthea.claims_transactions.placeofservice -> synthea.organizations.id: 41891
- **ampliado:** ninguna
- **referencia (FK declaradas):** ninguna
