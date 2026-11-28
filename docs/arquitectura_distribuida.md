# Arquitectura distribuida para interoperabilidad y aprendizaje federado

## 1. Visión general

Cada hospital utiliza sistemas de codificación internos diferentes. Por ejemplo, un CMMS puede llamar a un activo `HOSP-UCI-001`, mientras otro hospital usa una nomenclatura propia. Esta fragmentación dificulta el intercambio seguro de experiencias técnicas y impide comparar fallas o mantenimiento entre instituciones.

La solución propuesta es un identificador compuesto canónico basado en EMDN, categoría propia, ubicación normalizada y número de activo. EMDN actúa como el **ISBN de los equipos médicos**: identifica de manera consistente el tipo de dispositivo, mientras los segmentos restantes permiten ubicar e individualizar el activo sin depender del código interno del CMMS.

## 2. Arquitectura propuesta: tres capas

### Capa Local
El CMMS institucional conserva los datos completos: número de serie, modelo, fabricante, marca, ubicación física, historial de órdenes, mantenimiento, horas de uso y datos operativos. Cada institución sigue siendo responsable de su base y del acceso local.

### Capa de Intercambio
Una API genera metadatos anonimizados y normalizados: tipo de equipo, categoría EMDN, ubicación institucional normalizada, MTBF, horas de uso y tipo de falla. Esta capa aplica minimización de datos, consentimiento y políticas de publicación.

### Capa Global
Un modelo de inteligencia artificial federado recibe actualizaciones o gradientes agregados de las instituciones sin centralizar registros clínicos. El modelo global puede ayudar a predecir fallas y recomendar mantenimiento, pero cada institución valida los resultados antes de utilizarlos.

## 3. Privacidad y gobernanza

### Datos compartidos
- Tipo de equipo y código EMDN.
- Categoría y clase MDR.
- Horas de uso agregadas.
- MTBF y tipo de falla.
- Mes, año o ventanas temporales sin identificadores directos.

### Datos que nunca se compartan
- Número de serie.
- Información de pacientes.
- Identificadores personales o códigos internos de seguimiento.
- Datos comerciales sensibles del fabricante.
- Información clínica libre no anonimizable.

Los metadatos técnicos pueden publicarse bajo una licencia **Creative Commons**, recomendándose una variante adecuada a datos técnicos y de atribución. La soberanía de datos corresponde a cada institución: puede revocar participación, mantener registros locales y aprobar qué metadatos se exportan.

## 4. Identificador canónico

Formato:

```text
[EMDN]-[CATEGORÍA]-[UBICACIÓN]-[ACTIVO]
```

Ejemplo real:

```text
Z12030202-MON01-UCI-BIO-2026-0456
```

Los segmentos significan código EMDN, categoría propia, ubicación normalizada y activo institucional. El campo `activo_id` puede contener el año y una secuencia local, pero no reemplaza el identificador canónico.

Las instituciones deben mantener un catálogo de sinónimos de ubicación. Por ejemplo, `UCI`, `UTI`, `Cuidados Intensivos` y `Unidad Coronaria` pueden mapearse a categorías normalizadas mientras se conserva la ubicación física local en el CMMS.

## 5. Fases de implementación

### Fase 1 — Actual
Etiquetas impresas con QR, identificador canónico, datos locales del activo y enlace a creación de una orden de trabajo. El QR no contiene datos sensibles.

### Fase 2 — 6 a 12 meses
API de intercambio de metadatos anonimizados, registro de consentimiento, catálogos de ubicación y auditoría de exportaciones.

### Fase 3 — 2 a 3 años
Federated Learning para predicción de fallas. Los hospitales entrenan modelos locales y comparten solo parámetros agregados según reglas de gobernanza.

## 6. Referencias académicas

- McMahan, H. B., Moore, E., Ramage, D., Hampson, S., & y Arcas, B. A. (2017). *Communication-Efficient Learning of Deep Networks from Decentralized Data*. Proceedings of AISTATS.
- HL7 FHIR. Framework de interoperabilidad para representar recursos sanitarios de manera independiente del proveedor.
- Johnson, A. E. W., et al. (2023). *MIMIC-IV, a freely accessible electronic health record dataset*. Scientific Data. MIMIC-IV es un ejemplo de consorcio de datos médicos, no un modelo para compartir registros directamente en esta arquitectura.
