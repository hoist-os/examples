# The X server of the kiosk, on the frame buffer that the firmware left: it needs no driver for a
# graphics card in the kernel. Debian 13, by digest; the same file builds for amd64 and arm64.
FROM docker.io/library/debian:trixie-slim@sha256:faa19aad47c2bab02ff384beff2e98af8a452d6a089015a639b502e123d48979

# Another day here fetches the packages of that day (compose.yaml).
ARG PACKAGES_OF
RUN echo "packages of ${PACKAGES_OF:?give the build the day of its packages}" \
    && apt-get update \
    && apt-get upgrade -y \
    && apt-get install -y --no-install-recommends xserver-xorg-core xserver-xorg-video-fbdev \
    && rm -rf /var/lib/apt/lists/* \
    && install -d -m 1777 /tmp/.X11-unix

COPY screen /usr/local/bin/screen

CMD ["/usr/local/bin/screen"]
