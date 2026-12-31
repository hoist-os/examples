# Web server

A web server on a device: one page on port 8080. The page shows a greeting, the value of `SITE_GREETING`. You set it for a fleet, a group or one device, and change it without a new release.

The app has one service, **`web`**: [Caddy](https://caddyserver.com) with the files of [`web/site`](web/site). It has no rights on the device and does not run as root.

It is the smallest app that `hoist` builds itself, and it runs on every Linux device type: an industrial PC, a gateway, a Raspberry Pi, a virtual device.

## Run it

You need `hoist`, Docker or Podman, and a device in a fleet: [Enroll devices](https://docs.hoistos.dev/guides/enroll-devices/) says how to make one. With a fleet `pi` of Raspberry Pis, in this folder:

```sh
hoist release keygen                                 # once; skip it if you have a key
hoist push pi --rollout --auto-approve
```

`hoist` builds the image for the processor of the fleet's devices, shows what it signs, asks for the passphrase of your key and uploads. For a Raspberry Pi that is arm64, also on an x86-64 computer: the build runs nothing, so it needs no emulator. Unpacked, the image has about 60 MB.

`hoist device show DEVICE` then says that `web` is `running` and `healthy`.

## Open the page

From a computer in the device's network, at `http://ADDRESS:8080/`. The device reports its addresses: they are on its page in the Console, and under `reported`, in `inventory`, in what this shows:

```sh
hoist device show DEVICE
```

From anywhere else, through the server, where the fleet has remote access switched on:

```sh
hoist tunnel DEVICE_ID 8080:8080 --reason "Web server"
```

While this runs, `http://127.0.0.1:8080/` on your computer is the page of the device.

A virtual device has no address in your network. Start it with `FORWARD=8080:8080`, and with the file that keeps its disk, or it starts as a new device: `OVERLAY=lab.qcow2 FORWARD=8080:8080 hoist vm run lab.raw`. Then the page is at `http://127.0.0.1:8080/` too.

## Give it a greeting

```sh
hoist fleet set-env pi SITE_GREETING="Hello from line 3" --auto-approve
```

The server starts again with the new value. `hoist group set-env` and `hoist device set-env` give some devices another greeting than the rest of the fleet.

## Change the page

Edit [`web/site/index.html`](web/site/index.html), or put more files beside it, and push again:

```sh
hoist push pi --rollout --auto-approve
```

That is version 2. A device loads only what changed: the layer with the pages.

## What to know

- **Everybody in the device's network can read the page,** over plain http: `ports` in [`compose.yaml`](compose.yaml) says `0.0.0.0`. With `127.0.0.1` there it is for the device alone, and `hoist tunnel` still reaches it.
- **Whoever may set `SITE_GREETING` chooses what the page says:** every administrator and operator of the tenant, every service account with the role operator, and whoever runs the server. The page shows the value as text, never as markup. Everybody in the tenant can read it.
- **Keep the image current.** It is Caddy's own image, named by its digest in [`web/Dockerfile`](web/Dockerfile). For a newer Caddy, put the digest of that image there and push again.

## Files

| File | What it is |
|---|---|
| [`compose.yaml`](compose.yaml) | The app: the service, its port, the variable and the health check |
| [`web/Dockerfile`](web/Dockerfile) | Caddy's image with the two files below, for a user that is not root |
| [`web/Caddyfile`](web/Caddyfile) | The server's settings: the files of `/srv` on port 8080 |
| [`web/site/index.html`](web/site/index.html) | The page. A template of Caddy, which puts in the greeting, who asked and the time |
