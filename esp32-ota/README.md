# ESP32 blink

A firmware for an ESP32 board that makes a light blink: half a second on, half a second off.

It is plain ESP-IDF, with nothing of Hoist OS in it. This page says how to build it, and then what to add so that Hoist OS enrolls the board in your fleet and updates it over the air. The same five changes put Hoist OS into a firmware of your own.

## Build it

You need [ESP-IDF](https://docs.espressif.com/projects/esp-idf/en/v6.1.1/esp32/get-started/) 6.1.1 and a board with an ESP32 on a USB cable. In a shell where `idf.py` works, in this folder:

```sh
idf.py set-target esp32
idf.py -p /dev/ttyUSB0 flash monitor
```

The light blinks. Many boards have a blue one on GPIO 2. Where there is none, connect an LED with a resistor of about 330 Ω between that pin and ground, or put the number of another pin into [`main/main.c`](main/main.c). `Ctrl+]` leaves the monitor.

## Add Hoist OS

Hoist OS comes as a component for ESP-IDF, `hoist_os`, that runs next to your program. It joins the Wi-Fi, enrolls the board, reports its state and installs new firmware. It needs a board with 4 MB of flash.

**1. Load the component and name it.** In this folder:

```sh
curl -fsSL https://docs.hoistos.dev/download/hoist-esp32.tar.gz |
  tar -xzf -
```

That makes the folder `hoist-esp32`. In a project of your own, commit it, so that every build has the same component. Then in [`CMakeLists.txt`](CMakeLists.txt), before the line with `project.cmake`:

```cmake
set(EXTRA_COMPONENT_DIRS "hoist-esp32/esp32/components")
```

And in [`main/CMakeLists.txt`](main/CMakeLists.txt), as one more name:

```cmake
idf_component_register(SRCS main.c PRIV_REQUIRES esp_driver_gpio hoist_os)
```

**2. Start it,** first thing in `app_main`, in [`main/main.c`](main/main.c):

```c
#include "hoist_os.h"

void app_main(void) {
  ESP_ERROR_CHECK(hoist_os_start());
  gpio_reset_pin(LIGHT_PIN);
  // and on as before
```

**3. Give the flash room for two firmwares.** A new file `partitions.csv` beside `CMakeLists.txt`:

```text
# Name,        Type, SubType, Offset,   Size
nvs,           data, nvs,     0x9000,   0x6000
otadata,       data, ota,     0xf000,   0x2000
hoist_config,  0x40, 0x00,    0x11000,  0x4000
hoist_state,   data, nvs,     0x15000,  0x10000
ota_0,         app,  ota_0,   0x30000,  0x1e0000
ota_1,         app,  ota_1,   0x210000, 0x1e0000
```

An update is written into the slot that does not run, `ota_0` or `ota_1`. `hoist_config` holds what `hoist os configure` puts in, and `hoist_state` what the board learns when it enrolls.

**4. Make a firmware key and a spare.** A board takes new firmware only with two signatures: one by your release key, and one by a firmware key whose public half is in the firmware that it runs. [Update ESP32 boards](https://docs.hoistos.dev/guides/esp32/) says why.

```sh
hoist release keygen --output ~/firmware.key
hoist release keygen --output ~/firmware-spare.key
mkdir keys
cp ~/firmware.key.pub ~/firmware-spare.key.pub keys/
```

Only the two `.pub` files belong in the project. The private halves stay outside it, and the build stops when step 5 names one of them.

**5. Set what the component needs.** A new file `sdkconfig.defaults` beside `CMakeLists.txt`:

```text
CONFIG_ESPTOOLPY_FLASHSIZE_4MB=y
CONFIG_PARTITION_TABLE_CUSTOM=y
CONFIG_PARTITION_TABLE_CUSTOM_FILENAME="partitions.csv"
CONFIG_COMPILER_OPTIMIZATION_SIZE=y
CONFIG_COMPILER_CXX_EXCEPTIONS_EMG_POOL_SIZE=1024
CONFIG_LIBSODIUM_USE_MBEDTLS_SHA=n
CONFIG_HOIST_OS_FIRMWARE_KEYS="keys/firmware.key.pub;keys/firmware-spare.key.pub"
```

Then build it again:

```sh
idf.py set-target esp32
idf.py build merge-bin -o flash.bin --pad-to-size 4MB
```

`set-target` makes the settings anew from `sdkconfig.defaults`. Without it, the `sdkconfig` of the build before would win over them. The first build loads two libraries from the internet, libsodium and glaze, and takes a few minutes. It writes `dependencies.lock`, which belongs in your repository, and leaves `build/flash.bin`, the whole flash in one file. The firmware has about 1.7 MB now, and a slot has 1.97 MB.

## Flash the board as a device of your fleet

You need a login at a Hoist OS server and the [command line](https://docs.hoistos.dev/get-started/install/).

```sh
hoist release keygen                                 # once; skip it if you have a key
hoist fleet create lights --device-type esp32
hoist os configure build/flash.bin --output light.bin --fleet lights --auto-approve --wifi "NAME"
hoist flash light.bin /dev/ttyUSB0
idf.py -p /dev/ttyUSB0 monitor
```

`hoist os configure` asks for the password of the Wi-Fi and writes `light.bin`: the firmware with the Wi-Fi, a token for the fleet and the public half of your release key. `hoist flash` asks, erases the board and writes that file. It uses Espressif's `esptool`, which is there in a shell where `idf.py` works.

The monitor shows `enrolled` once the board is in the Wi-Fi, and `hoist device list` shows the board. The light blinks as before.

`idf.py flash` is no way to flash this firmware: it writes no configuration, and the board says `no configuration` on the monitor.

## Update it over the air

On an ESP32 there is no system apart from your program. Your code, ESP-IDF and the component of Hoist OS are one file, `build/blink.bin`, so a new version of your program is a new firmware. That is why the commands below say `os`: for a board, the firmware is what an OS release holds. Nothing else is replaced. The bootloader and the partition table stay as they were flashed.

Make the light blink faster. In [`main/main.c`](main/main.c):

```c
#define HALF_PERIOD_MS 100
```

Every release needs a version of its own, so in [`CMakeLists.txt`](CMakeLists.txt):

```cmake
set(PROJECT_VER "0.2.0")
```

Build it, sign it with the firmware key, publish it with the release key, and send it to the fleet:

```sh
idf.py build
sha256sum build/blink.bin
hoist os sign build/blink.bin --key ~/firmware.key
hoist os publish build/blink.bin --key ~/.config/hoist/release.key --firmware-signature build/blink.bin.sig
hoist deploy create --fleet lights --os 0.2.0 --auto-approve
```

`hoist os sign` shows the SHA-256 of what it signs: compare it with the line of `sha256sum` before you type the passphrase. The file to publish is `build/blink.bin`, the firmware alone, and not `flash.bin`.

The board checks both signatures and loads the firmware into the other slot, while the light blinks on. Then it restarts and blinks faster. The new firmware is on trial until the server has answered it. If that does not happen within 10 minutes, or the board starts again before, the old firmware comes back, and the light is slow again. `hoist device show DEVICE` shows the version that runs.

## What to know

- **On real hardware this has run once:** an ESP32-WROOM joined a Wi-Fi, enrolled and took the update of this page over the air. An ESP32-S3 and an update that fails have run in an emulator only. Try both on a board on your desk before you send any out.
- **Whoever has both keys and your login controls your boards for good.** So keep the firmware key away from the computer where you publish: a USB stick in a drawer is enough, and only `blink.bin.sig` has to come back from there. On one computer, as above, the two keys are one key.
- **Whoever holds a board can read the password of the Wi-Fi from it,** and the board's key. `light.bin` has the password and the token too: `.gitignore` keeps it out of your repository. Give your boards a Wi-Fi of their own.
- **`hoist os configure` says that there is no spare release key.** Without one, a lost release key means a visit to every board with a USB cable. For boards that you send out, name the key and a spare, each with `--release-key`.
- **The partition table cannot be changed over the air.** Choose the size of the slots for the firmware that you will have in years.
- **Do not restart the board and do not use deep sleep while a firmware is on trial.** A start during the trial counts as a failure, and the old firmware comes back.
- **The name in `project(blink)` stays.** A board refuses a firmware with another name.
- **For an ESP32-S3** it is `idf.py set-target esp32s3`, the device type `esp32-s3` and often the port `/dev/ttyACM0`. The coloured light of its development boards is not a light on a pin: it needs a driver, so connect a plain one.

[Update ESP32 boards](https://docs.hoistos.dev/guides/esp32/) has the rest: how to replace a firmware key, and what to do when a key is lost or stolen.

## Files

| File | What it is |
|---|---|
| [`main/main.c`](main/main.c) | The program: the pin of the light, how long it is on and off, and the loop |
| [`main/CMakeLists.txt`](main/CMakeLists.txt) | The parts of ESP-IDF that the program uses |
| [`CMakeLists.txt`](CMakeLists.txt) | The project: its name and its version |
| [`.gitignore`](.gitignore) | What a build makes, and images with a token in them |
