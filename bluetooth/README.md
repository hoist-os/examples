# Bluetooth

A program on a device that scans for Bluetooth Low Energy devices, pairs with one, connects to it and reads its values. You name the device with `BLUETOOTH_DEVICE`, for a fleet, a group or one device, without a new release.

The app has two services:

- **`radio`** is [BlueZ](https://www.bluez.org), Linux's Bluetooth stack, with a D-Bus of its own. Hoist OS brings neither. It has two rights on the device: the device's network (`network_mode: host`), because the kernel opens a Bluetooth socket there and in no other, and the capability `NET_ADMIN`, to switch the adapter on and to scan and pair.
- **`app`** is a short Python program with [bleak](https://github.com/hbldh/bleak). It has no rights on the device and does not run as root. It reaches BlueZ through the socket of `radio`, which is in a volume that both services have.

## Before you push it

**`radio` can do much more than Bluetooth.** `hoist push` names both rights before it signs. Whoever signs this release, and whoever takes over the program in `radio`, gets this:

- **Every network interface, address and port of the device**, and the traffic of the device and of every other service on it. It can listen on any port, for everybody in the device's networks.
- **It can take the device off the network.** Then nothing reaches it: no other release, no going back from the server, no remote session. A restart starts the same release again. **So try it first on a device that you can walk to.**
- **With `NET_ADMIN` beside it, count it as root on the device.** It changes addresses, routes, firewall rules and Wi-Fi, and it can give orders to the device's system. If your release key is stolen, treat every device that got this release as you treat one with a `privileged` service.

And for the other service:

- **The plain service uses the radio through the shared volume.** It has no rights of its own and can still ask BlueZ for everything that BlueZ does. So can a shell in it (`hoist ssh DEVICE_ID --service app`), and whoever finds a hole in your program. Your signature says what each service gets, not what one hands to another through a volume.
- **The radio is in reach of everybody near the device.** Keep BlueZ current: put today's date into both `PACKAGES_OF` in [`compose.yaml`](compose.yaml) and push again.
- **Whoever may set `BLUETOOTH_DEVICE` chooses what the device pairs with:** every administrator and operator of the tenant, every service account with the role operator, and whoever runs the server. Everybody in the tenant can read the value.

It needs `hoist` 0.2.15 and a device whose system knows `network_mode`. A device with an older system refuses the release with `E_TARGET_UNSUPPORTED` and goes on with what it runs.

## Run it

You need `hoist`, Docker or Podman, and a device in a fleet: [Enroll devices](https://docs.hoistos.dev/guides/enroll-devices/) says how to make one. `hoist` builds the images on your computer, and these builds run programs. To build for a Raspberry Pi on an x86-64 computer, that computer needs an emulator for arm64: Docker Desktop has one, on Linux install `qemu-user-static` of your distribution.

With a fleet `pi` of Raspberry Pis, in this folder, where `DEVICE` is the name or the id of a device that you can walk to:

```sh
hoist release keygen                                 # once; skip it if you have a key
hoist push pi --rollout --device DEVICE --auto-approve
```

Only this device gets the release. `hoist device show DEVICE` says what it runs, and [its log](#read-the-log) what the program does.

When the device runs the release and still answers, send it to the rest of the fleet. `bluetooth@1` is the name and the version that `hoist push` printed:

```sh
hoist deploy create --fleet pi --app bluetooth@1 --auto-approve
```

That goes out [in phases](https://docs.hoistos.dev/guides/deployments/): one device, then 25 percent, then all. The first device is pinned to its release, and a deployment for the fleet leaves it out. When this deployment is completed, let the device follow the fleet again. Not before: until then the fleet still has what it had, and the device would go back to that.

```sh
hoist deploy create --fleet pi --device DEVICE --follow app --auto-approve
```

[Test on one device first](https://docs.hoistos.dev/guides/assign-releases/#test-on-one-device-first) has the same steps with more about each.

## Read the log

Each thing that the program does is one line of its log. With remote access switched on, as administrator:

```sh
hoist ssh DEVICE_ID --reason "Bluetooth log" -- docker logs --tail 100 hoist-app-1
```

```
adapter hci0 AA:BB:CC:DD:EE:00 is on, scanning
seen AA:BB:CC:DD:EE:FF name Sensor signal -40 dBm
```

`hoist-radio-1` in place of `hoist-app-1` is the log of BlueZ. A device without an adapter says `no Bluetooth adapter, looking again every 10 seconds` once, and goes on looking. Where the system has no Bluetooth at all, BlueZ does not run: the program says that once, and `radio` tries again every 30 seconds.

## Connect to a device

Switch your Bluetooth device on, near the Hoist OS device, and take its address from the `seen` lines. Then:

```sh
hoist device set-env DEVICE BLUETOOTH_DEVICE=AA:BB:CC:DD:EE:FF --auto-approve
```

`app` starts again, pairs if it is not paired yet, connects and lists the services of the device, each with the UUIDs of its characteristics and what they allow (`read`, `notify`, ...). Choose one and set it:

```sh
hoist device set-env DEVICE BLUETOOTH_CHARACTERISTIC=2a19 --auto-approve
```

`2a19` is the battery level of many devices; a full UUID works too. The log then shows the value that was read and every notification, in hexadecimal:

```
connected to AA:BB:CC:DD:EE:FF
paired
read 00002a19-0000-1000-8000-00805f9b34fb: 1 bytes 64
listening for notifications of 00002a19-0000-1000-8000-00805f9b34fb
notification 00002a19-0000-1000-8000-00805f9b34fb: 1 bytes 63
```

When the device goes out of reach or is switched off, the program says so and connects again when it is back. `hoist fleet set-env` and `hoist group set-env` set the variables for many devices: see [one value for the fleet, another for a device](https://docs.hoistos.dev/guides/variables/#one-value-for-the-fleet-another-for-a-device).

## What to know

- **Bluetooth Low Energy only.** Speakers, headsets and serial ports of classic Bluetooth need another program. BlueZ runs with classic Bluetooth off, and without the plugins that make a paired device a keyboard, a mouse or a network interface of this device. [`radio/main.conf`](radio/main.conf) and [`radio/radio`](radio/radio) say what to change for them.
- **Pairing without a code.** The program has nobody to type or compare one. A device that asks for a code is not paired. Many sensors want no pairing at all; the program says so and goes on.
- **Addresses that change.** Phones and some other devices change their address every few minutes. Take a device whose address stays.
- **The pairing keys are in the volume `keys`.** A pairing is still there after a restart, after a new release and after an update of the system. To forget one:

  ```sh
  hoist ssh DEVICE_ID --reason "Forget a pairing" -- docker exec -e DBUS_SYSTEM_BUS_ADDRESS=unix:path=/run/bus/system_bus_socket hoist-radio-1 bluetoothctl remove AA:BB:CC:DD:EE:FF
  ```

## What to expect on each device type

| Device | Radio |
|---|---|
| Raspberry Pi 4 and 5 | On the board |
| An industrial PC or a gateway (`x86-64`) | Built in, or a USB adapter. It needs a driver and often firmware in the system |
| A virtual device | None: the program says so and keeps looking |

A system from before Bluetooth came into Hoist OS has no driver for it: the program finds no adapter, or the device refuses the release as above.

## Files

| File | What it is |
|---|---|
| [`compose.yaml`](compose.yaml) | The app: the two services, what `radio` gets of the device, the variables and the two volumes |
| [`radio/Dockerfile`](radio/Dockerfile) | Debian 13 with BlueZ and `dbus-daemon` |
| [`radio/radio`](radio/radio) | Starts the bus and BlueZ on it. It ends when one of them ends, so that the service starts again |
| [`radio/bus.conf`](radio/bus.conf) | The bus of this app: who has the socket may talk to BlueZ and to nothing else |
| [`radio/main.conf`](radio/main.conf) | The settings of BlueZ: Bluetooth Low Energy only |
| [`app/Dockerfile`](app/Dockerfile) | Debian 13 with Python and bleak, for a user that is not root |
| [`app/app.py`](app/app.py) | The program: scans, pairs, connects, reads and listens |
