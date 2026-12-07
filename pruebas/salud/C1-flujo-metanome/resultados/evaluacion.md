# C1m-flujo: integridad del subconjunto según de dónde salen las relaciones

Relaciones evaluadas: 27 (25 no declaradas mapeadas + 2 reales que encontró Metanome).

| % semilla | Relaciones usadas | Pacientes | Filas | FK recreadas | Relaciones rotas | Filas rotas | Huérfanas que ya estaban |
|---|---|---|---|---|---|---|---|
| 10 | catalogo | 9 | 372077 | 51 | 11 de 27 | 63245 | 180 |
| 10 | metanome | 9 | 374349 | 51 | 0 de 27 | 0 | 180 |
| 10 | manual | 9 | 374349 | 51 | 0 de 27 | 0 | 180 |
| 50 | catalogo | 47 | 719036 | 51 | 11 de 27 | 334132 | 231 |
| 50 | metanome | 47 | 732996 | 51 | 0 de 27 | 0 | 231 |
| 50 | manual | 47 | 732996 | 51 | 0 de 27 | 0 | 231 |

## Relaciones rotas (filas), por subconjunto

- **10 % catalogo:** mimiciv_hosp.admissions.admit_provider_id -> mimiciv_hosp.provider.provider_id: 29; mimiciv_hosp.emar.enter_provider_id -> mimiciv_hosp.provider.provider_id: 156; mimiciv_hosp.labevents.order_provider_id -> mimiciv_hosp.provider.provider_id: 483; mimiciv_hosp.microbiologyevents.order_provider_id -> mimiciv_hosp.provider.provider_id: 27; mimiciv_hosp.poe.order_provider_id -> mimiciv_hosp.provider.provider_id: 4038; mimiciv_hosp.prescriptions.order_provider_id -> mimiciv_hosp.provider.provider_id: 1744; mimiciv_icu.chartevents.caregiver_id -> mimiciv_icu.caregiver.caregiver_id: 53035; mimiciv_icu.datetimeevents.caregiver_id -> mimiciv_icu.caregiver.caregiver_id: 1260; mimiciv_icu.inputevents.caregiver_id -> mimiciv_icu.caregiver.caregiver_id: 1350; mimiciv_icu.outputevents.caregiver_id -> mimiciv_icu.caregiver.caregiver_id: 1020; mimiciv_icu.procedureevents.caregiver_id -> mimiciv_icu.caregiver.caregiver_id: 103
- **10 % metanome:** ninguna
- **10 % manual:** ninguna
- **50 % catalogo:** mimiciv_hosp.admissions.admit_provider_id -> mimiciv_hosp.provider.provider_id: 115; mimiciv_hosp.emar.enter_provider_id -> mimiciv_hosp.provider.provider_id: 931; mimiciv_hosp.labevents.order_provider_id -> mimiciv_hosp.provider.provider_id: 9671; mimiciv_hosp.microbiologyevents.order_provider_id -> mimiciv_hosp.provider.provider_id: 128; mimiciv_hosp.poe.order_provider_id -> mimiciv_hosp.provider.provider_id: 18814; mimiciv_hosp.prescriptions.order_provider_id -> mimiciv_hosp.provider.provider_id: 7994; mimiciv_icu.chartevents.caregiver_id -> mimiciv_icu.caregiver.caregiver_id: 276559; mimiciv_icu.datetimeevents.caregiver_id -> mimiciv_icu.caregiver.caregiver_id: 6065; mimiciv_icu.inputevents.caregiver_id -> mimiciv_icu.caregiver.caregiver_id: 8902; mimiciv_icu.outputevents.caregiver_id -> mimiciv_icu.caregiver.caregiver_id: 4376; mimiciv_icu.procedureevents.caregiver_id -> mimiciv_icu.caregiver.caregiver_id: 577
- **50 % metanome:** ninguna
- **50 % manual:** ninguna
