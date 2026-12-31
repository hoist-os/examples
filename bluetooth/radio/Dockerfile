# BlueZ with a D-Bus of its own. Debian 13, by digest; the same file builds for amd64 and arm64.
FROM docker.io/library/debian:trixie-slim@sha256:faa19aad47c2bab02ff384beff2e98af8a452d6a089015a639b502e123d48979

# The user 1000 is the one of `app`: the bus lets in only a user that it knows.
# Another day here fetches the packages of that day (compose.yaml).
ARG PACKAGES_OF
RUN echo "packages of ${PACKAGES_OF:?give the build the day of its packages}" \
    && apt-get update \
    && apt-get upgrade -y \
    && apt-get install -y --no-install-recommends bluez dbus-daemon \
    && rm -rf /var/lib/apt/lists/* \
    && useradd --uid 1000 --no-create-home app

COPY radio /usr/local/bin/radio
COPY bus.conf /etc/radio/bus.conf
# In place of the package's file: BlueZ reads its settings there.
COPY main.conf /etc/bluetooth/main.conf

CMD ["/usr/local/bin/radio"]
