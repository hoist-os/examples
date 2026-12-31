# Serial port

A program on a device that logs each line that a USB serial adapter receives. It gets that one adapter and no other right.

The app has one service, **`serial`**, a short Python program with [pyserial](https://github.com/pyserial/pyserial). It reads at 9600 baud unless `SERIAL_BAUD` says otherwise. It has no capability and not the device's network, and it runs as root in its container, because the device file belongs to root.

## Before you push it

**`serial` gets [hardware of the device](https://docs.hoistos.dev/reference/app-file/#hardware-of-the-device),** and `hoist push` names it before it signs.

**Name your adapter in [`compose.yaml`](compose.yaml).** The file has `usb-YOUR_ADAPTER-if00-port0` where its name goes. **With a name that the device does not have, or with the adapter not plugged in when the release starts, the release fails** with `E_APP_START`.

It needs `hoist` 0.2.8 and a device whose system knows these rights and has a driver for your adapter.

## Name your adapter

Plug it into the device. With remote access switched on, as administrator:

```sh
hoist ssh DEVICE_ID --reason "Find the serial adapter" -- ls /dev/serial/by-id
```

Put the name into [`compose.yaml`](compose.yaml) in place of `usb-YOUR_ADAPTER-if00-port0`. Keep `:/dev/ttyUSB0:rw` behind it: that is where the program finds it. The name in `by-id` stays the same at every plug; the one in `/dev/serial/by-path` has colons, which an app file cannot say. Two adapters of one kind without a serial number of their own have the same name.

## Run it

You need `hoist`, Docker or Podman, and a device in a fleet: [Enroll devices](https://docs.hoistos.dev/guides/enroll-devices/) says how to make one. The build runs programs, so to build for a Raspberry Pi on a PC, the PC needs an emulator for arm64: Docker Desktop has one, on Linux install `qemu-user-static` of your distribution. With a fleet `pi` of Raspberry Pis, in this folder:

```sh
hoist release keygen                                 # once; skip it if you have a key
hoist push pi --rollout --auto-approve
```

The adapter is named in what you sign. A fleet whose devices have different adapters needs a release for each name.

## What the log shows

```sh
hoist ssh DEVICE_ID --reason "Serial" -- docker logs --tail 20 hoist-serial-1
```

```
reading /dev/ttyUSB0 at 9600 baud
received: temperature 21.5
```

Characters that a terminal would obey are written as `\x1b` and the like.

## Pull the adapter out

The program says that it cannot read the adapter and tries again every two seconds. **What follows about plugging it in again is reasoned from how Linux and Docker number devices. Nobody has tried it with an adapter.** It depends on the number that the kernel gives the adapter:

- The container got one device file when it started, for the number that the adapter had then, such as `ttyUSB0`. It does not follow the name in `by-id`.
- **The same number,** which is usual with one adapter: the program reads again by itself.
- **Another number,** for example because a second adapter took the old one: the service does not see yours. **It may read the other adapter in its place,** if that one got the old number.

Then start the service again, with yours plugged in:

```sh
hoist ssh DEVICE_ID --reason "Serial adapter plugged in" -- docker restart hoist-serial-1
```

Without the adapter the service cannot start: if it was not there when the device started, plug it in and [restart the device](https://docs.hoistos.dev/guides/manage-devices/#restart-a-device).

`privileged: true` in place of `devices` is no way around this: the container's `/dev` is still made when it starts, and the service would be root on the device.

## Change the speed

```sh
hoist fleet set-env pi SERIAL_BAUD=115200 --auto-approve
```

The service starts again with the new value.

## What to expect on each device type

A Raspberry Pi and a PC take the adapter at a USB port. A virtual device has none, and the release fails there.

## Files

| File | What it is |
|---|---|
| [`compose.yaml`](compose.yaml) | The app: the service, the name of the adapter and the variable |
| [`serial/Dockerfile`](serial/Dockerfile) | Debian 13 with Python and pyserial |
| [`serial/serial_log.py`](serial/serial_log.py) | Logs each line of the adapter and waits for it when it is gone |
