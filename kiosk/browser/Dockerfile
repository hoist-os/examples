# The browser of the kiosk. Debian 13, by digest; the same file builds for amd64 and arm64.
FROM docker.io/library/debian:trixie-slim@sha256:faa19aad47c2bab02ff384beff2e98af8a452d6a089015a639b502e123d48979

# Another day here fetches the packages of that day (compose.yaml).
ARG PACKAGES_OF
# x11-utils: xdpyinfo, which says how large the screen is.
RUN echo "packages of ${PACKAGES_OF:?give the build the day of its packages}" \
    && apt-get update \
    && apt-get upgrade -y \
    && apt-get install -y --no-install-recommends chromium fonts-liberation x11-utils \
    && rm -rf /var/lib/apt/lists/* \
    && useradd --create-home kiosk

COPY browser /usr/local/bin/browser
COPY page /usr/share/kiosk
# No page over http, also not one that another page leads to (browser), and what somebody at the
# keyboard does not get of the browser (README.md).
COPY policy.json /etc/chromium/policies/managed/kiosk.json

USER kiosk
CMD ["/usr/local/bin/browser"]
