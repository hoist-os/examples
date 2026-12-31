# Pins

A program on a device that switches one GPIO pin and reads another one. It gets the device file of the pins and no other right.

The app has one service, **`gpio`**, a short Python program with [libgpiod](https://git.kernel.org/pub/scm/libs/libgpiod/libgpiod.git/). It gets `/dev/gpiochip0`. It has no capability and not the device's network, and it runs as root in its container, because the device file belongs to root.

It drives no pin until you say which two: you set them as [variables](https://docs.hoistos.dev/guides/variables/), as below.

## Before you push it

**`gpio` gets [hardware of the device](https://docs.hoistos.dev/reference/app-file/#hardware-of-the-device),** and `hoist push` names it before it signs.

- **A chip comes as a whole.** `gpio` can use every pin of `/dev/gpiochip0` that no driver holds, not only the two that you name.
- **Whoever may set `GPIO_OUTPUT` chooses which pin is driven:** every administrator and operator of the tenant, every service account with the role operator, and whoever runs the server. A pin that is driven against what is wired to it can destroy the board or the part.
- On a device without `/dev/gpiochip0`, such as a virtual device, the release fails with `E_APP_START`.

It needs `hoist` 0.2.8 and a device whose system knows these rights.

## Wire the pins

On a Raspberry Pi, with the board switched off, connect with one wire:

| Pin of the header | Line | Here |
|---|---|---|
| 11 | GPIO17 | Output |
| 13 | GPIO27 | Input |

These pins carry 3.3 V. Never connect one to 5 V. A resistor of about 1 kΩ in the wire protects both pins if they are ever both outputs.

## Run it

You need `hoist`, Docker or Podman, and a device in a fleet: [Enroll devices](https://docs.hoistos.dev/guides/enroll-devices/) says how to make one. The build runs programs, so to build for a Raspberry Pi on an x86-64 computer, that computer needs an emulator for arm64: Docker Desktop has one, on Linux install `qemu-user-static` of your distribution. With a fleet `pi` of Raspberry Pis, in this folder:

```sh
hoist release keygen                                 # once; skip it if you have a key
hoist push pi --rollout --auto-approve
```

The service now runs and waits. With remote access switched on, its log says so, to an administrator:

```sh
hoist ssh DEVICE_ID --reason "Pins" -- docker logs --tail 20 hoist-gpio-1
```

```
no pin is driven: set GPIO_OUTPUT and GPIO_INPUT to the numbers of two lines
```

## Set the two lines

For the wiring above:

```sh
hoist device set-env DEVICE GPIO_OUTPUT=17 GPIO_INPUT=27 --auto-approve
```

A line is the number after `GPIO`, not the number of the pin on the header. `hoist fleet set-env` sets them for every device of a fleet: do that only where all of them are wired the same way.

The service starts again, and the log shows:

```
/dev/gpiochip0 is pinctrl-bcm2711 with 58 lines
line 17 set to 1, line 27 reads 1
line 17 set to 0, line 27 reads 0
```

Without the wire, line 27 reads 0 both times.

`GPIO_CHIP` names another chip, but the service only has the files under `devices` in [`compose.yaml`](compose.yaml): change both, and push again.

## What to expect on each device type

| Device | Pins |
|---|---|
| Raspberry Pi 4 | `/dev/gpiochip0`, the header |
| Raspberry Pi 5 | The first line of the log names the chip. The header is the one named `pinctrl-rp1` |
| An industrial PC or a gateway (`x86-64`) | Usually none that you can wire |
| A virtual device | None |

For a USB serial adapter there is the example [Serial port](https://docs.hoistos.dev/examples/serial/).

## Files

| File | What it is |
|---|---|
| [`compose.yaml`](compose.yaml) | The app: the service, the device file and the variables |
| [`gpio/Dockerfile`](gpio/Dockerfile) | Debian 13 with Python and libgpiod |
| [`gpio/gpio.py`](gpio/gpio.py) | Switches one line and reads another |
