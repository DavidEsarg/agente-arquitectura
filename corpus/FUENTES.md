# Fuentes del corpus del agente de Arquitectura de Software

Este documento es la lista de fuentes con su referencia completa. La configuración que usa el código está en `corpus/corpus_config.json`, que es la fuente de verdad: si algo difiere, manda ese archivo.

## Formato de cita del agente

`[ID, p. N]`, por ejemplo `[F03, p. 98]`. **N es la página impresa en el libro o documento**, no la del visor de PDF. Se calcula como `pagina_impresa = pagina_pdf - offset_impreso`, con el desfase declarado para cada fuente.

## Resumen

El índice actual tiene **1.143 fragmentos** de 5 fuentes.

| ID | Fuente | Idioma | Licencia | Fragmentos | Alcance indexado (páginas impresas) |
|---|---|---|---|---|---|
| F01 | Pilar de fiabilidad, AWS Well-Architected Framework | es | verificar | 156 | Introducción, definiciones y disponibilidad (1–16); interacciones en sistemas distribuidos (75–116); diseño para objetivos de disponibilidad y SLA (228–230) |
| F02 | Site Reliability Engineering (Beyer et al.) | en | solo referencia | 63 | Cap. 3 *Embracing Risk* y cap. 4 *Service Level Objectives* (25–48) |
| F03 | Release It!, 2.ª ed. (Nygard) | en | solo referencia | 259 | Cap. 4 *Stability Antipatterns* y cap. 5 *Stability Patterns* (31–125) |
| F04 | Fundamentals of Software Architecture (Richards y Ford) | en | solo referencia | 607 | Caps. 1 a 19 (1–296) |
| F07 | Software Architecture: The Hard Parts, vista previa | en | solo referencia | 58 | Cap. 1 (1–24) |

## Referencias completas

**F01.** Amazon Web Services. (2026). *Pilar de fiabilidad: AWS Well-Architected Framework* (versión en español). Documentación oficial.
- Archivo local: `corpus/solo_local/aws_wa_pilar_fiabilidad_es.pdf`.
- Licencia: por verificar en la ficha oficial. Mientras tanto no se publica el PDF.
- Acceso: (https://docs.aws.amazon.com/es_es/wellarchitected/latest/reliability-pillar/wellarchitected-reliability-pillar.pdf#welcome) Miercoles 25 de noviembre, 2026.

**F02.** Beyer, B., Jones, C., Petoff, J. y Murphy, N. R. (eds.). (2016). *Site Reliability Engineering: How Google Runs Production Systems*. O'Reilly Media.
- Archivo local: `corpus/solo_local/beyer_sre_2016.pdf`.
- Licencia: solo referencia; no se publica el PDF.
- Acceso: Se obtuvo por medio de la biblioteca compartida en el One Drive

**F03.** Nygard, M. T. (2018). *Release It! Design and Deploy Production-Ready Software* (2.ª ed.). The Pragmatic Bookshelf.
- Archivo local: `corpus/solo_local/nygard_release_it_2018.pdf`.
- Licencia: solo referencia; no se publica el PDF.
- Acceso: Se obtuvo por medio de la biblioteca compartida en el One Drive

**F04.** Richards, M. y Ford, N. (2020). *Fundamentals of Software Architecture: An Engineering Approach*. O'Reilly Media.
- Archivo local: `corpus/solo_local/richards_ford_fundamentals_sa.pdf`.
- Licencia: solo referencia; no se publica el PDF.
- Acceso: Se obtuvo por medio de la biblioteca compartida en el One Drive

**F07.** Ford, N., Richards, M., Sadalage, P. y Dehghani, Z. (2021). *Software Architecture: The Hard Parts: Modern Trade-Off Analyses for Distributed Architectures* (vista previa del capítulo 1). O'Reilly Media.
- Archivo local: `corpus/solo_local/ford_hard_parts_preview.pdf`.
- Licencia: solo referencia; no se publica el PDF.
- Acceso: (https://api.pageplace.de/preview/DT0400.9781492086864_A49444518/preview-9781492086864_A49444518.pdf) Miercoles 25 de noviembre, 2026.

## Procedimiento de carga local (los PDF no están en el repositorio)

La carpeta `corpus/solo_local/` está excluida de Git porque el material no es redistribuible.

1. Obtén legítimamente cada documento de la tabla anterior.
2. Guárdalo en `corpus/solo_local/` con **exactamente** el nombre indicado en «Archivo local».
3. Comprueba la lectura: `python3 src/leer_pdfs.py`. No debe aparecer «archivo no encontrado» y las páginas casi vacías deben ser pocas.
4. Construye el índice: `python3 src/ingesta.py`. Debe dar 1.143 fragmentos (156 + 63 + 259 + 607 + 58).
5. Verifica una cita: abre el libro en la página impresa que el agente reporta y confirma que el texto coincide. Si no, revisa `offset_impreso` de esa fuente.

## Fuentes consideradas y no incluidas

| Fuente | Motivo |
|---|---|
| *Software Architecture in Practice* (Bass, Clements, Kazman), extracto | El archivo trae solo portada e índices, sin capítulos |
| Azure Architecture Center: 8 patrones de diseño (antes F05) | No se obtuvieron los PDF; se retiró del corpus por tiempo |
| *Documenting Architecture Decisions* (Nygard, 2011) (antes F06) | No se obtuvo el PDF; se retiró del corpus por tiempo |

Las fuentes retiradas no intervienen en ninguna medición. Los registros de decisión del propio agente están en `docs/adr/` y no forman parte del índice.

## Historial de cambios del corpus

| Fecha | Cambio | Motivo |
|---|---|---|
| 2026-11-22 | Versión inicial: 986 fragmentos | Primera medición (v1) |
| 2026-11-27/28 | F04 pasa de los caps. 4–19 a los caps. 1–19: 1.143 fragmentos | «¿Qué es arquitectura de software?» fue rechazada porque la definición está en el cap. 1. Medición v2 |
| 2026-11-28 | Se retiran F05 y F06 de la configuración | No tenían PDF ni fragmentos en el índice |