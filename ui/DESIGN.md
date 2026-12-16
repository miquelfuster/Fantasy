# Fantasy Optimizer · sistema visual

La interfaz combina una cabecera de publicación deportiva con una hoja de trabajo de dirección deportiva. La sección abierta, la procedencia de los datos y la acción principal deben poder localizarse en la primera pantalla.

## Color y tipografía

| Uso | Color |
| --- | --- |
| Fondo de papel | `#F2EFE6` |
| Texto principal y delanteros (DEL) | `#14201A` |
| Texto secundario | `#6B7068` |
| Separadores | `#D9D4C5` |
| Cabecera activa, acción primaria y óptimo certificado | `#17402B` |
| Porteros (POR) y solución factible | `#F2B134` |
| Defensas (DEF) | `#3E7CB1` |
| Medios (MED) | `#E4572E` |
| Inviable y límite alcanzado | `#A63D2F` |

Los nombres de las posiciones y de los estados acompañan al color. Las omisiones se muestran en gris con la palabra «Omitido». Las etiquetas ámbar llevan texto oscuro. Se reserva el texto principal para cifras, nombres y explicaciones importantes.

Barlow Condensed da forma al nombre de la aplicación y a los titulares. IBM Plex Sans se emplea en controles y texto. IBM Plex Mono distingue valores, unidades y tiempos. Las tres familias se distribuyen con la aplicación, junto a sus avisos SIL Open Font License en `ui/fonts/`. Las alternativas del sistema son Arial Narrow, Arial y Consolas.

## Estructura de página

La identidad y las cuatro secciones forman una cabecera compacta. El enlace activo lleva fondo verde y texto claro. La línea de catálogo incluye procedencia, cobertura, fecha de consulta y acceso a la actualización. Cada página comienza con su nombre y una frase que describe la tarea.

Los controles relacionados comparten fila en escritorio. En móvil conservan su orden de lectura, los rótulos visibles y el foco de teclado. Los paneles se delimitan con filetes de 1 px, radios de hasta 2 px y espacios basados en múltiplos de 4 px. El ancho de lectura tiene un máximo. El desplazamiento lateral de datos extensos pertenece a la tabla.

## Componentes

- **Franja estadística.** Rótulo breve, cifra monoespaciada y unidad visible. Precios resumidos en M€ con un decimal. Los movimientos y la conciliación de saldo muestran euros enteros.
- **Campo.** Cuatro líneas de jugadores, porterías, áreas, círculo central y franjas horizontales. Cada ficha utiliza el color de su posición, contorno crema, nombre, coste y puntuación. Un fichaje incorpora una marca textual adicional. En móvil, los nombres largos pueden ocupar dos líneas.
- **Plantilla.** Generación y recuperación comparten el área de entrenamiento. La edición de la plantilla y las restricciones preceden al resultado. Los dos onces se comparan a igual escala. El informe de operaciones distingue salidas, incorporaciones, permanencias y suplentes.
- **Mercado.** Búsqueda, filtros y orden preceden a una tabla que conserva todos los candidatos disponibles. Los números se alinean a la derecha. Un dato ausente se diferencia de cero y las puntuaciones negativas conservan su signo.
- **Laboratorio.** Problema, estrategias, resultados y escalabilidad tienen títulos propios. Los diagramas explicativos llevan una leyenda didáctica. Las gráficas medidas conservan los estados originales, el límite de tiempo y la unidad del contador. B&B va en verde y los demás métodos se distinguen con etiqueta y tonos neutros. La brecha exacta requiere un óptimo demostrado.

## Implementación y revisión

La aplicación principal obtiene su tema de `.streamlit/config.toml` y su diseño de `ui/style.css`. La interfaz histórica y sus estilos se conservan únicamente en el historial de Git. Las familias se sirven con el programa y los componentes HTML escapan los valores del catálogo. La navegación, el foco y las acciones de cálculo utilizan los controles de Streamlit.

La revisión de cada fase incluye capturas de navegador en escritorio y móvil. La referencia de partida es `281b49f` en la rama visual. Los cambios de filtros invalidan la presentación de un resultado anterior y cada búsqueda conserva su botón de ejecución.

## Fase B — componentes estadísticos

La versión integrada conserva las funcionalidades V4 y sus pruebas. Las métricas nativas mantienen sus rótulos y valores accesibles, con una franja editorial adaptable a dos columnas en móvil. Las cifras de conciliación siguen en euros exactos. El estado del once mostrado se distingue del certificado global. Los chips tienen texto y color semántico; las barras del laboratorio diferencian búsqueda interrumpida y omisión. Las tablas nativas preservan ordenación e interactividad y configuran formatos numéricos sin alterar los datos ni los CSV. El campo definitivo y la reorganización de las pantallas se reservan para las fases C–F.

## Fase C — pizarra táctica

La alineación principal, las dos pizarras de comparación y el plan alternativo reutilizan `ui/tactical.py`. La geometría del campo se construye con diez franjas discretas, áreas, porterías, línea central y puntos de penalti. Cada ficha tiene color de posición, siglas, nombre completo, club, importe resumido y puntuación del objetivo. El valor exacto permanece en la descripción de la ficha y las tablas. Los nuevos fichajes llevan doble contorno ámbar y una etiqueta textual. Las reglas adaptativas dependen del ancho disponible de cada pizarra, también cuando se muestran dos campos en paralelo. Se preservan las formaciones, certificados y cálculos de V4.

## Fases D–E — dirección deportiva y mercado

La plantilla se organiza en partida, estrategia y ejecución. El informe de resultado evita repetir el mismo campo: compara los dos onces cuando existe un once inicial válido y muestra solo el optimizado en caso contrario. Las operaciones de entrada y salida se ordenan por posición, mantienen importes exactos, y la conciliación muestra la identidad de caja del plan. El diario de movimientos conserva los saldos intermedios. El mercado mantiene la tabla nativa ordenable y todos sus campos, con colores de posición, cobertura de filtros y una sección de comparación. Las fichas y gráficas usan exclusivamente los datos reales disponibles; el historial usa puntos observados sin interpolar jornadas ausentes. No se modifican restricciones, archivos de datos ni solvers.

## Fase F — laboratorio editorial

La lectura sigue cinco apartados: problema, ejecución, estrategias, escalabilidad y validación. El marcador distingue puntuación, duración transcurrida, estado y brecha solo cuando hay óptimo certificado. Se añade una gráfica de puntuaciones (con línea del óptimo únicamente si está probado), un ejemplo didáctico independiente de dos posiciones y consulta de pseudocódigo. Los contadores DFS se comparan solo entre Backtracking y Branch and Bound. Las gráficas de escalabilidad distinguen las medianas de búsquedas terminadas, los límites alcanzados y los escenarios inviables; las omisiones no reciben tiempos. Las tablas de experimentos agrupan por estado y conservan el CSV de cada ejecución. El cálculo de los algoritmos y los datos de entrada no cambian.

## Fase G — criterios de aceptación y revisión

Se revisaron capturas de Chromium a 390 y 1440 px de las fases C–E, y se compactó la cabecera y la fila de filtros. Se han añadido regresiones de presentación en `ui/test_presentation.py`, independientes de las pruebas compartidas: siete formaciones, importes exactos, estados, escapes HTML, casos de puntuación negativa y ausente, gráficas sin tiempos ficticios y recorrido de comparación y escalabilidad. La revisión de la rama debe incluir la ejecución completa de pytest, pip check, la consulta real, los recorridos de navegador y la inspección de capturas. No se declaran superadas las verificaciones hasta que lo acrediten las ejecuciones.

## Acabado UX

Guías de tres pasos por sección, ayuda contextual, resumen de condiciones antes de calcular, distinción de escenarios modificados, resumen ejecutivo de operaciones con valores exactos y comparación de puntos (incluidos empates y pérdidas), filtros visibles con restablecimiento y conclusiones del laboratorio derivadas de resultados medidos. Se mantienen los nombres de los controles compartidos y las operaciones explícitas por botón. No cambia el motor ni las fuentes de datos.
