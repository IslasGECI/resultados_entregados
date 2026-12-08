<a href="https://www.islas.org.mx/"><img src="https://www.islas.org.mx/img/logo.svg" align="right" width="256" /></a>

# resultados_entregados

Escribe el correo mensual con los resultados que Ciencia de Datos entregó, listo para copiar y
pegar en el cliente de correo.

## Qué hace

El comando lee el catálogo de la comunidad de Zenodo, se queda con los reportes publicados en el
mes, agrupa las versiones de cada reporte y escribe una página HTML con un renglón por reporte.
Cada fecha de entrega enlaza a la versión que se publicó ese día.

## El ritual mensual

```shell
docker compose run --rm resultados --mes 2025-09
```

La página queda en `salida/2025-09.html`. Ábrela en el navegador, selecciona todo, cópiala y pégala
en el cuerpo del correo. Sin `--mes`, el comando escribe el mes pasado.

## Desarrollo

```shell
docker compose --profile develop build develop
docker compose run --rm develop make check
docker compose run --rm develop make tests
docker compose run --rm develop make acceptance
```

`make canario` consulta la API real y se corre a mano.

## Licencia

AGPL-3.0-or-later. Consulta `LICENSE`.
