# The program that uses the radio. Debian 13, by digest; the same file builds for amd64 and arm64.
FROM docker.io/library/debian:trixie-slim@sha256:faa19aad47c2bab02ff384beff2e98af8a452d6a089015a639b502e123d48979

# Another day here fetches the packages of that day (compose.yaml).
ARG PACKAGES_OF
# python3-bleak: the library for Bluetooth Low Energy, which speaks to BlueZ over D-Bus.
RUN echo "packages of ${PACKAGES_OF:?give the build the day of its packages}" \
    && apt-get update \
    && apt-get upgrade -y \
    && apt-get install -y --no-install-recommends python3 python3-bleak \
    && rm -rf /var/lib/apt/lists/* \
    && useradd --uid 1000 --create-home app

COPY app.py /usr/local/lib/app.py

# Where BlueZ's bus is: the volume that both services have.
ENV DBUS_SYSTEM_BUS_ADDRESS=unix:path=/run/bus/system_bus_socket
USER app
CMD ["python3", "-u", "/usr/local/lib/app.py"]
