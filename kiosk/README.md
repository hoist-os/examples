# Kiosk

A browser in kiosk mode on the device's own screen: one page, full screen, with a keyboard, a mouse or a touch screen. The page is the value of `KIOSK_URL`. You set it for a fleet, a group or one device, and change it without a new release.

The app has two services:

- **`screen`** is an X server on the device's screen, with the keyboards, mice and touch screens of the device. It gets the hardware that these need, and no more: the frame buffer, the consoles and the input devices as device files, and the capability to switch between consoles.
- **`browser`** is Chromium. It has no rights on the device. It draws through the socket of `screen`, which it gets by a volume that it cannot write.

## Before you push it

**`screen` gets [hardware of the device](https://docs.hoistos.dev/reference/app-file/#hardware-of-the-device),** and [`compose.yaml`](compose.yaml) says which. `hoist push` names it before it signs, and adds that with some hardware a service is root on the device. With this hardware it is not: no console of a Hoist OS device has a login. What it can do, on every text console of the device: show anything on the screen and read what the screen shows, read what somebody types at a keyboard and change what the keys type, and keep the system's own messages off the screen. With the input devices it reads every key and every movement at the device, whichever console is in front, and can make keys and movements of its own. On an image of your own with a login at a console, it could read the password.

- Whoever may set `KIOSK_URL` chooses the page: every administrator and operator of the tenant, every service account with the role operator, and whoever runs the server.
- Everybody in the tenant can read `KIOSK_URL`. An address with a token in it, as dashboards often have, is no secret there.

It needs `hoist` 0.2.8 and a device whose system knows these rights. A device with an older system refuses the release with `E_TARGET_UNSUPPORTED` and goes on with what it runs.

## Run it on a Raspberry Pi

You need `hoist`, Docker or Podman, and a Raspberry Pi in a fleet: [Enroll devices](https://docs.hoistos.dev/guides/enroll-devices/) says how to make one. The builds run programs, so to build for a Raspberry Pi on an x86-64 computer, that computer needs an emulator for arm64: Docker Desktop has one, on Linux install `qemu-user-static` of your distribution.

Connect the screen over HDMI before the power: the app needs the screen when it starts. With a fleet `pi`, in this folder:

```sh
hoist release keygen                                 # once; skip it if you have a key
hoist push pi --rollout --auto-approve
```

`hoist` builds the two images, shows what it signs, names `screen` with its device files and its capability, asks for the passphrase of your key and uploads. The kiosk takes the place of the app that the fleet had. Unpacked, the images have about 1.6 GB together, so the first push and the first start take a few minutes. Then the screen shows the kiosk: a clock, and a line that says that it has no page yet. [Give it a page](#give-it-a-page), with the name of your fleet in place of `kiosks`.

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

Click into the window, and QEMU gives it your keyboard and your mouse; Ctrl+Alt+G takes them back.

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
- **Whoever is at the keyboard can leave the page.** The browser's own keys work, and its menu at the right mouse button: another tab, a search, and from there every page over `https`. Closed by the policy of its image ([`browser/policy.json`](browser/policy.json)) are the tools for developers, downloads, printing and every dialog that chooses a file. A file of the browser's container can still be read by its address. A kiosk that people must not leave needs the list of the pages that it may show: `URLBlocklist` with `*` and `URLAllowlist` with your hosts, in that file.
- **No key leads to a console of the device,** and a browser that somebody closes comes back with its page.

## Keyboard, mouse and touch

- **Plug it in, also while the kiosk runs.** Also one without a cable, by its USB receiver. When something is plugged in or pulled out, the service starts again by itself: the screen is dark for some seconds, and the page loads anew.
- **The page that is built in says what arrives:** the key, the click or the touch. So you see that a keyboard works before you give the kiosk a page.
- **The pointer shows only with a mouse.** A kiosk with a touch screen, or with a screen alone, has none.
- **The keys are those of a US keyboard.** [`screen/screen`](screen/screen) says where another layout goes.

## What it needs

- **A screen that is there when the app starts.** The X server draws on the device's frame buffer (`/dev/fb0`). On a Raspberry Pi it has the size that the screen asks for, on other devices the one that the firmware chose: 1280 by 800 on the virtual device.
- **Memory:** on a virtual device with 1 GB, the browser took 161 MB and the X server 41 MB with the page that is built in, and 455 MB stayed free for more (2026-12-27). A page of your own can take several times that, so the steps above give the virtual device 2 GB.
- **Fonts:** Latin, Greek and Cyrillic. For other scripts add a font package in [`browser/Dockerfile`](browser/Dockerfile), such as `fonts-noto-cjk`.

## Files

| File | What it is |
|---|---|
| [`compose.yaml`](compose.yaml) | The app: the two services, what `screen` gets of the device, the variable, and the volume with the screen's socket |
| [`screen/Dockerfile`](screen/Dockerfile) | Debian 13 with the X server and its drivers for the frame buffer and for what is plugged in |
| [`screen/screen`](screen/screen) | Starts the X server on a console of its own, with the input devices that are there, and gives the screen back when it stops. It ends when one is plugged in or pulled out, so that the service starts again |
| [`browser/Dockerfile`](browser/Dockerfile) | Debian 13 with Chromium |
| [`browser/browser`](browser/browser) | Waits for the screen and starts the browser on all of it. It ends when the browser or the screen ends, so that the service starts again |
| [`browser/page/index.html`](browser/page/index.html) | What the kiosk shows without `KIOSK_URL` |
| [`browser/policy.json`](browser/policy.json) | The browser's policy: no page over `http`, and what somebody at the keyboard does not get |
