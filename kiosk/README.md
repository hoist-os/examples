# Kiosk

A browser in kiosk mode on the device's own screen: one page, full screen. The page is the value of `KIOSK_URL`. You set it for a fleet, a group or one device, and change it without a new release.

The app has two services:

- **`screen`** is an X server on the device's screen. It gets the hardware that a screen needs, and no more: the frame buffer and the consoles as device files, and the capability to switch between consoles.
- **`browser`** is Chromium. It has no rights on the device. It draws through the socket of `screen`, which it gets by a volume that it cannot write.

## Before you push it

**`screen` gets [hardware of the device](https://docs.hoistos.dev/reference/app-file/#hardware-of-the-device),** and [`compose.yaml`](compose.yaml) says which. `hoist push` names it before it signs, and adds that with some hardware a service is root on the device. With this hardware it is not: no console of a Hoist OS device has a login. What it can do, on every text console of the device: show anything on the screen and read what the screen shows, read what somebody types at a keyboard and change what the keys type, and keep the system's own messages off the screen. On an image of your own with a login at a console, it could read the password.

- Whoever may set `KIOSK_URL` chooses the page: every administrator and operator of the tenant, every service account with the role operator, and whoever runs the server.
- Everybody in the tenant can read `KIOSK_URL`. An address with a token in it, as dashboards often have, is no secret there.

It needs `hoist` 0.2.8 and a device whose system knows these rights. A device with an older system refuses the release with `E_TARGET_UNSUPPORTED` and goes on with what it runs.

## Run it on a virtual device

You need `hoist`, Docker or Podman, and QEMU, as for [every virtual device](https://docs.hoistos.dev/get-started/first-device/#set-up-your-computer). On Fedora, install `qemu-system-x86` too: without it, QEMU opens no window. With a login at `dev.hoistos.dev`:

```sh
hoist login dev.hoistos.dev
hoist fleet create kiosks --device-type x86-64
hoist release keygen                                 # once; skip it if you have a key
hoist flash kiosk.raw --fleet kiosks --auto-approve --remote-access
OVERLAY=kiosk.qcow2 hoist vm run kiosk.raw -m 2G     # 2 GB of memory, in QEMU's words
```

QEMU opens a window: that is the device's screen, and it shows the logo while the device starts. Go on in a second terminal, in this folder:

```sh
hoist push kiosks --rollout --auto-approve
```

`hoist` builds the two images, shows what it signs, names `screen` with its device files and its capability, asks for the passphrase of your key and uploads. Unpacked, the images have about 1.6 GB together, so the first push and the first start take a few minutes. Then the window shows the kiosk: a clock, and a line that says that it has no page yet.

## Give it a page

```sh
hoist fleet set-env kiosks KIOSK_URL=https://example.com --auto-approve
```

The browser starts again with the new address.

If `hoist` answers that the change is queued, the deployment of the push has not ended yet. With one device in the fleet that takes some seconds more than the kiosk needs to appear; with more, it goes on in phases, each with a wait. The change begins by itself when that one has ended: `hoist deploy show DEPLOYMENT_ID --watch` follows it.

The address has to begin with `https://`. With anything else the browser does not start, and its log says why. An administrator can read it, once [remote access](https://docs.hoistos.dev/guides/log-in-to-a-device/) is on for the fleet:

```sh
hoist fleet remote-access kiosks on
hoist ssh DEVICE_ID --reason "Kiosk" -- docker logs hoist-browser-1
```

`hoist group set-env` and `hoist device set-env` give some kiosks another page than the rest of the fleet: see [one value for the fleet, another for a device](https://docs.hoistos.dev/guides/variables/#one-value-for-the-fleet-another-for-a-device).

## What holds a page, and what does not

- **The page runs in a container without rights.** Chromium's own sandbox is off, because it needs user namespaces and a Hoist OS device has them switched off. What holds a page that breaks out of the browser is the container of `browser`: a user that is not root, no device, and the engine's filter of system calls.
- **The page reaches the X server, and the X server has the screen and the consoles.** A hole in the browser and one in the X server together give those. One in the browser and one in the kernel give the whole device, and the X server is nearer to the kernel than other containers: as root with these files it reaches the kernel's code for the frame buffer and the consoles. So show pages that you trust, with everything that they embed: an advertisement or a script from elsewhere is part of the page.
- **An operator has the X server's socket without a hole.** `hoist ssh DEVICE_ID --service browser` is a shell in the browser's container, which has that socket. The same holds for whoever steals an operator's login. `screen` itself has no shell of its own: a service with hardware of the device never has.
- **No page comes over `http`,** also not one that another page leads to: the browser refuses those by a policy of its image ([`browser/policy.json`](browser/policy.json)).
- **The browser reaches the device's network,** and the other services of the app.
- **Keep both images current.** The X server and Chromium get fixes every few weeks, and a build takes what Docker has kept. Put today's date into both `PACKAGES_OF` in [`compose.yaml`](compose.yaml) and push again.
- **It takes no key, no click and no touch.** The X server has no driver for them, so nobody at the screen can leave the page or open a file. A kiosk that people touch needs such a driver, and with it a page that offers no way out.

## What it needs

- **A screen that the firmware has set up.** The X server draws on the frame buffer that the firmware leaves (`/dev/fb0`), in the size that the firmware chose: 1280 by 800 on the virtual device, where it ran on 2026-12-27. Nobody has tried it on hardware.
- **Memory:** on a virtual device with 1 GB, the browser took 161 MB and the X server 41 MB with the page that is built in, and 455 MB stayed free for more (2026-12-27). A page of your own can take several times that, so the steps above give the virtual device 2 GB.
- **Fonts:** Latin, Greek and Cyrillic. For other scripts add a font package in [`browser/Dockerfile`](browser/Dockerfile), such as `fonts-noto-cjk`.

## Files

| File | What it is |
|---|---|
| [`compose.yaml`](compose.yaml) | The app: the two services, what `screen` gets of the device, the variable, and the volume with the screen's socket |
| [`screen/Dockerfile`](screen/Dockerfile) | Debian 13 with the X server and its driver for the frame buffer |
| [`screen/screen`](screen/screen) | Starts the X server on a console of its own, and gives the screen back when it stops |
| [`browser/Dockerfile`](browser/Dockerfile) | Debian 13 with Chromium |
| [`browser/browser`](browser/browser) | Waits for the screen and starts the browser on all of it. It ends when the browser or the screen ends, so that the service starts again |
| [`browser/page/index.html`](browser/page/index.html) | What the kiosk shows without `KIOSK_URL` |
| [`browser/policy.json`](browser/policy.json) | The browser's policy: no page over `http` |
