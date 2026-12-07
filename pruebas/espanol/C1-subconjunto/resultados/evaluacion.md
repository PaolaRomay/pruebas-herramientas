# C1u / C1e: integridad del subconjunto según de dónde salen las relaciones (generado por c1_espanol.py)

10 % de los pacientes; 10 relaciones evaluadas (4 declaradas, 6 no declaradas).

## clinica_uy

| Relaciones usadas | Pacientes | Filas | Relaciones rotas | Filas rotas | Filas de menos / de más que la referencia | Pacientes de control adentro | s |
|---|---|---|---|---|---|---|---|
| catalogo | 162 | 273 | 1 de 10 | 162 | 2894 / 0 | 0 | 0.82 |
| ampliado | 162 | 283 | 0 de 10 | 0 | 2884 / 0 | 0 | 0.49 |
| espanol | 162 | 3167 | 0 de 10 | 0 | 0 / 0 | 0 | 0.57 |
| padre_unico | 2000 | 37686 | 0 de 10 | 0 | 0 / 34519 | 410 | 2.04 |
| verdad | 162 | 3167 | 0 de 10 | 0 | 0 / 0 | 0 | 0.45 |

- **catalogo**, rotas: paciente.cod_prestador -> prestador.cod_prestador: 162
- **catalogo**, filas por tabla distintas de la referencia: {'public.centro': -27, 'public.cie10': -48, 'public.consulta': -686, 'public.diagnostico': -895, 'public.prestador': -10, 'public.profesional': -120, 'public.receta': -379, 'public.resultado_lab': -729}
- **ampliado**, filas por tabla distintas de la referencia: {'public.centro': -27, 'public.cie10': -48, 'public.consulta': -686, 'public.diagnostico': -895, 'public.profesional': -120, 'public.receta': -379, 'public.resultado_lab': -729}
- **padre_unico**, filas por tabla distintas de la referencia: {'public.centro': 3, 'public.consulta': 7795, 'public.contacto_emergencia': 1292, 'public.diagnostico': 10161, 'public.paciente': 1838, 'public.receta': 4614, 'public.resultado_lab': 8816}

## clinica_es

| Relaciones usadas | Pacientes | Filas | Relaciones rotas | Filas rotas | Filas de menos / de más que la referencia | Pacientes de control adentro | s |
|---|---|---|---|---|---|---|---|
| catalogo | 162 | 276 | 1 de 10 | 162 | 3223 / 0 | 0 | 0.49 |
| ampliado | 162 | 283 | 0 de 10 | 0 | 3216 / 0 | 0 | 0.4 |
| espanol | 162 | 3499 | 0 de 10 | 0 | 0 / 0 | 0 | 0.46 |
| padre_unico | 2000 | 37963 | 0 de 10 | 0 | 0 / 34464 | 410 | 2.01 |
| verdad | 162 | 3499 | 0 de 10 | 0 | 0 / 0 | 0 | 0.42 |

- **catalogo**, rotas: paciente.cod_prestador -> prestador.cod_prestador: 162
- **catalogo**, filas por tabla distintas de la referencia: {'public.centro': -30, 'public.cie10': -48, 'public.consulta': -750, 'public.diagnostico': -957, 'public.prestador': -7, 'public.profesional': -120, 'public.receta': -437, 'public.resultado_lab': -874}
- **ampliado**, filas por tabla distintas de la referencia: {'public.centro': -30, 'public.cie10': -48, 'public.consulta': -750, 'public.diagnostico': -957, 'public.profesional': -120, 'public.receta': -437, 'public.resultado_lab': -874}
- **padre_unico**, filas por tabla distintas de la referencia: {'public.consulta': 7795, 'public.contacto_emergencia': 1312, 'public.diagnostico': 10243, 'public.paciente': 1838, 'public.receta': 4403, 'public.resultado_lab': 8873}

