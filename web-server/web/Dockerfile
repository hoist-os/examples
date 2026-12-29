# The web server of the example: Caddy 2.11.9 with the pages of site/. Caddy's own image, by digest.
# The same file builds for amd64 and arm64. It runs nothing while it builds, so a computer builds it
# for a device with another processor without an emulator.
FROM docker.io/library/caddy@sha256:ba5419d52b77fc3e52d78418342ed27f009d9d36dbae790d12a5dfbbde1b4ab7

# For the user below, whatever the rights of the files are on the computer that builds.
COPY --chown=65534:65534 Caddyfile /etc/caddy/Caddyfile
COPY --chown=65534:65534 site /srv

# Not root: the server needs no right in its container, and port 8080 is open to every user. Caddy
# puts its own files under these two, and /tmp is what this user can write.
ENV XDG_CONFIG_HOME=/tmp XDG_DATA_HOME=/tmp
USER 65534:65534
