# The X server of the kiosk, on the device's frame buffer: it needs no driver for the graphics
# card. Its driver for keyboards and mice is the one that reads their device files itself: the
# newer one asks the device manager which is which, and a container has none. Debian 13, by
# digest; the same file builds for amd64 and arm64.
FROM docker.io/library/debian:trixie-slim@sha256:faa19aad47c2bab02ff384beff2e98af8a452d6a089015a639b502e123d48979

# Another day here fetches the packages of that day (compose.yaml).
ARG PACKAGES_OF
RUN echo "packages of ${PACKAGES_OF:?give the build the day of its packages}" \
    && apt-get update \
    && apt-get upgrade -y \
    && apt-get install -y --no-install-recommends xserver-xorg-core xserver-xorg-video-fbdev \
        xserver-xorg-input-evdev \
    && rm -rf /var/lib/apt/lists/* \
    && install -d -m 1777 /tmp/.X11-unix

COPY screen /usr/local/bin/screen

CMD ["/usr/local/bin/screen"]
