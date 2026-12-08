# Documentation

## resultados

Writes the email body for one month to `salida/YYYY-MM.html` and prints the path. Exit status is 0
when the page is written, 1 when the month has no reports or the catalog cannot be read, and 2 when
an option is malformed.

## --mes

The month to write, as `YYYY-MM`. Defaults to the previous calendar month.

## --fuente

A file with a saved Zenodo response. The command reads that file instead of querying the network.
