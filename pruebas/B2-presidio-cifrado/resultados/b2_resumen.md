# B2: Presidio con cifrado reversible

Corrida: 2026-11-03 00:02

## Entorno

- Equipo: arm64, macOS 26.1, Python 3.11.17
- presidio-anonymizer 2.2.364, presidio-structured 0.0.8, pandas 3.0.6, cryptography 48.0.1
- Datos: copia de `e3_entrenamiento` (799 clientes, 912 direcciones) con todas las restricciones; columnas protegidas: customer.first_name, last_name, email; address.address, phone

## Tiempo, integridad y reversibilidad

| variante | valores | anonimizar_s | ms_por_valor | update_s | descifrar_s | reversibles_ok | filas_rechazadas_por_restricciones | direcciones_huerfanas |
|---|---|---|---|---|---|---|---|---|
| reemplazo | 4221 | 0.11 | 0.03 | 2.2 |  |  | 0 | 0 |
| hash_aleatoria | 4221 | 0.12 | 0.03 | 2.23 |  |  | 0 | 0 |
| hash_fija | 4221 | 0.15 | 0.04 | 2.09 |  |  | 0 | 0 |
| aes | 4221 | 0.21 | 0.05 | 2.0 | 0.08 | 4221/4221 | 0 | 0 |
| aes_det | 4221 | 0.17 | 0.04 | 2.03 | 0.08 | 4221/4221 | 0 | 0 |

## Misma salida para el mismo valor (por columna)

| variante | columna | distintos_antes | distintos_despues | grupos_con_repetidos | grupos_misma_salida | filas_igual_entre_corridas | largo_medio_antes | largo_medio_despues | largo_max_despues |
|---|---|---|---|---|---|---|---|---|---|
| reemplazo | first_name | 504 | 1 | 68 | 68/68 | 1.0 | 5.7 | 6.0 | 6 |
| reemplazo | last_name | 493 | 1 | 59 | 59/59 | 1.0 | 6.1 | 6.0 | 6 |
| reemplazo | email | 799 | 1 | 0 | 0/0 | 1.0 | 33.0 | 6.0 | 6 |
| reemplazo | address | 910 | 1 | 2 | 2/2 | 1.0 | 18.1 | 6.0 | 6 |
| reemplazo | phone | 911 | 1 | 1 | 1/1 | 1.0 | 10.8 | 6.0 | 6 |
| hash_aleatoria | first_name | 504 | 799 | 68 | 0/68 | 0.0 | 5.7 | 64.0 | 64 |
| hash_aleatoria | last_name | 493 | 799 | 59 | 0/59 | 0.0 | 6.1 | 64.0 | 64 |
| hash_aleatoria | email | 799 | 799 | 0 | 0/0 | 0.0 | 33.0 | 64.0 | 64 |
| hash_aleatoria | address | 910 | 912 | 2 | 0/2 | 0.0 | 18.1 | 64.0 | 64 |
| hash_aleatoria | phone | 911 | 912 | 1 | 0/1 | 0.0 | 10.8 | 64.0 | 64 |
| hash_fija | first_name | 504 | 504 | 68 | 68/68 | 1.0 | 5.7 | 64.0 | 64 |
| hash_fija | last_name | 493 | 493 | 59 | 59/59 | 1.0 | 6.1 | 64.0 | 64 |
| hash_fija | email | 799 | 799 | 0 | 0/0 | 1.0 | 33.0 | 64.0 | 64 |
| hash_fija | address | 910 | 910 | 2 | 2/2 | 1.0 | 18.1 | 64.0 | 64 |
| hash_fija | phone | 911 | 911 | 1 | 1/1 | 1.0 | 10.8 | 64.0 | 64 |
| aes | first_name | 504 | 799 | 68 | 0/68 | 0.0 | 5.7 | 44.0 | 44 |
| aes | last_name | 493 | 799 | 59 | 0/59 | 0.0 | 6.1 | 44.0 | 44 |
| aes | email | 799 | 799 | 0 | 0/0 | 0.0 | 33.0 | 81.5 | 88 |
| aes | address | 910 | 912 | 2 | 0/2 | 0.0 | 18.1 | 58.6 | 88 |
| aes | phone | 911 | 912 | 1 | 0/1 | 0.0 | 10.8 | 44.0 | 44 |
| aes_det | first_name | 504 | 504 | 68 | 68/68 | 1.0 | 5.7 | 44.0 | 44 |
| aes_det | last_name | 493 | 493 | 59 | 59/59 | 1.0 | 6.1 | 44.0 | 44 |
| aes_det | email | 799 | 799 | 0 | 0/0 | 1.0 | 33.0 | 81.5 | 88 |
| aes_det | address | 910 | 910 | 2 | 2/2 | 1.0 | 18.1 | 58.6 | 88 |
| aes_det | phone | 911 | 911 | 1 | 1/1 | 1.0 | 10.8 | 44.0 | 44 |

## JOIN por email entre dos corridas independientes (equivale a anonimizar la misma persona en dos tablas)

| variante | columna | emparejados_bien | filas_del_join | falsos_por_fila |
|---|---|---|---|---|
| reemplazo | customer.email | 799/799 | 638401 | 798.0 |
| hash_aleatoria | customer.email | 0/799 | 0 | 0.0 |
| hash_fija | customer.email | 799/799 | 799 | 0.0 |
| aes | customer.email | 0/799 | 0 | 0.0 |
| aes_det | customer.email | 799/799 | 799 | 0.0 |

## Relación nombre ↔ email (fracción de filas en que el email empieza con nombre.apellido)

| variante | antes | despues |
|---|---|---|
| reemplazo | 1.0 | 0.0 |
| hash_aleatoria | 1.0 | 0.0 |
| hash_fija | 1.0 | 0.0 |
| aes | 1.0 | 0.0 |
| aes_det | 1.0 | 0.0 |

## Restauración (descifrar todo y comparar la base con la original)

| variante | base_restaurada_identica_a_la_original |
|---|---|
| aes | True |
| aes_det | True |

## E3 (integridad y privacidad)

- reemplazo: ok (detalle en `e3_reemplazo/`)
- hash_aleatoria: ok (detalle en `e3_hash_aleatoria/`)
- hash_fija: ok (detalle en `e3_hash_fija/`)
- aes: ok (detalle en `e3_aes/`)
- aes_det: ok (detalle en `e3_aes_det/`)
