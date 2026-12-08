FROM python:latest

ENV TZ=America/Tijuana
ENV PYTHONUNBUFFERED=1

# tzdata makes the container clock honor TZ, so the default month does not slip
# on the first day of the month.
RUN apt-get update \
    && apt-get install --yes --no-install-recommends tzdata \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /workdir

COPY pyproject.toml README.md ./
COPY resultados_entregados ./resultados_entregados
RUN pip install --no-cache-dir --upgrade pip && pip install --no-cache-dir .

# The container runs as root on a mounted volume. Lowering the umask keeps the
# page writable and removable by the person who ran the command.
ENTRYPOINT ["sh", "-c", "umask 000 && exec resultados \"$@\"", "--"]
