# Pins through libgpiod. Debian 13, by digest; the same file builds for amd64 and arm64.
FROM docker.io/library/debian:trixie-slim@sha256:faa19aad47c2bab02ff384beff2e98af8a452d6a089015a639b502e123d48979

# Another day here fetches the packages of that day (compose.yaml).
ARG PACKAGES_OF
RUN echo "packages of ${PACKAGES_OF:?give the build the day of its packages}" \
    && apt-get update \
    && apt-get upgrade -y \
    && apt-get install -y --no-install-recommends python3 python3-libgpiod \
    && rm -rf /var/lib/apt/lists/*

COPY gpio.py /usr/local/lib/gpio.py

# As root: the device file of the chip is root's. It has no capability beyond a container's own.
CMD ["python3", "-u", "/usr/local/lib/gpio.py"]
