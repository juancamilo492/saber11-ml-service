# Métricas del modelo

| Métrica | Valor |
|---|---:|
| ROC-AUC | 0.8676 |
| Exactitud (accuracy) | 0.7815 |
| Precisión | 0.7448 |
| Recall | 0.7851 |
| F1 | 0.7644 |
| Brier score | 0.1464 |
| Línea base (clase mayoritaria) | 0.5486 |

- Filas de entrenamiento: 16,039
- Filas de prueba: 4,010
- Tasa de positivos (≥ 300 puntos): 45.1%
- Matriz de confusión: TN=1713, FP=487, FN=389, TP=1421
- Umbral de decisión (probabilidad): 0.50
- Referencia de puntaje: alto desempeño = `punt_global` ≥ 300
- Versión del modelo: 1.0.0 (2026-12-05T15:55:45+00:00)

## Limitaciones

- **Sesgo socioeconómico**: el modelo usa solo variables del hogar y del colegio
  (estrato, educación de los padres, acceso a computador e internet, naturaleza
  y jornada del colegio). Reproduce las desigualdades presentes en los datos y
  no mide capacidades individuales.
- **Error más costoso**: el falso negativo (predecir "no alcanza" a quien sí
  alcanza los 300 puntos) es el más dañino, porque puede
  reforzar expectativas bajas sobre estudiantes de contextos desfavorecidos. Por
  eso se reporta el recall junto a la exactitud.
- **Uso**: estimación estadística con fines educativos y de análisis agregado.
  No debe usarse para decidir admisiones, becas ni para etiquetar a personas.
