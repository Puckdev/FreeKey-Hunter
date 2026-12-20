# Security & Compliance

FreeKey Hunter es un **cazador de oportunidades, no un bot que manipula cuentas**.
Busca, clasifica y avisa. Lo que ocurre en tus cuentas (Steam, Epic, etc.) lo haces tú, a mano.

## Reglas permanentes
1. Nunca se guardan contraseñas de Steam, Epic u otras cuentas.
2. Nunca se piden ni guardan cookies de sesión, códigos Steam Guard ni tokens de tus cuentas.
3. No se automatizan inicios de sesión, reclamaciones ni activaciones de claves.
4. No se usan VPN ni proxies para evadir restricciones regionales, captchas o sistemas antifraude.
5. Solo se usan fuentes legítimas, y se respetan las condiciones de cada sorteo.

## Tres niveles de actuación
| Nivel | Quién actúa | Ejemplos |
|---|---|---|
| 1. Automático | El programa | Buscar, clasificar, quitar duplicados, comprobar fechas, guardar, avisar por Telegram |
| 2. Asistido | El programa prepara, tú revisas | Enlace directo, tipo de oferta, pasos indicados por la fuente |
| 3. Cuenta | Solo tú | Iniciar sesión, participar en sorteos, captchas, reclamar, activar claves |

## Registro de fuentes
Antes de añadir una fuente nueva hay que revisar sus condiciones y apuntarla aquí.

| Fuente | Qué se hace | Condiciones / límites | Estado |
|---|---|---|---|
| GamerPower (API pública) | Lectura de la lista de giveaways, 1 consulta por hora | Según su documentación, es gratuita y exige **atribución** a GamerPower.com (se incluye en avisos, datos y README). Límite recomendado: 4 peticiones/s; usamos ~1/hora | Activa |
| Epic Games Store (endpoint público de promociones) | Lectura de juegos gratis de la semana, sin cuenta | No es una API documentada oficialmente: puede cambiar o limitarse. La reclamación es manual | Activa |
| Telegram (tu propio bot) | Enviar avisos y leer comandos `/pausa`, `/reanudar`, `/estado` | Solo se aceptan comandos del chat configurado en `TELEGRAM_CHAT_ID`; el token vive en GitHub Secrets y nunca se imprime en logs | Activa |
| Panel web (GitHub Pages) | Solo lectura de `data/opportunities.json`; el seguimiento se guarda en tu navegador | No usa claves ni inicia sesión en nada. Los textos externos se muestran como texto y solo se abren enlaces https | Activa |
| Reddit (RSS) | — | Reddit retiró el soporte de RSS el 13/11/2026 | **Eliminada** |
| Feeds RSS genéricos | Lectura | Solo dominios listados en `approved_rss_domains`, tras revisar sus condiciones | Vacía |
| Steam (tienda) | No hay recolector propio | Pendiente de revisar si existe una vía documentada y permitida | Pendiente |

## Lo que el programa NO verifica
- **La región no está validada.** `region_status` es una pista basada en el texto de la promoción o en que Epic la sirvió para el país configurado. Lee siempre las condiciones antes de reclamar.
- No se garantiza que una clave o promoción siga disponible cuando llegues.

Este documento no es asesoramiento legal.
