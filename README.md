# Hoist OS examples

Apps and a firmware to start from. `web-server`, `kiosk`, `bluetooth`, `pins` and `serial` are apps that `hoist push` builds, signs and uploads (`serial` once you have named your adapter in it), and each README says what the app does and what it may do on a device. `esp32-ota` is a firmware for an ESP32 board, with the changes that put Hoist OS into it.

| Example | What it is |
|---|---|
| [`web-server`](web-server) | A web server on a device: one page on port 8080 |
| [`kiosk`](kiosk) | A browser in kiosk mode on the device's own screen: one page, full screen |
| [`bluetooth`](bluetooth) | A program that scans for Bluetooth Low Energy devices, pairs with one and reads its values |
| [`pins`](pins) | Switches one GPIO pin of the board and reads another one, with one device file and no other right |
| [`serial`](serial) | Logs what a USB serial adapter receives, with that one adapter and no other right |
| [`esp32-ota`](esp32-ota) | A firmware for an ESP32 board that makes a light blink, and how Hoist OS updates it over the air |

To run an app you need a login at a Hoist OS server, the [command line](https://docs.hoistos.dev/get-started/install/) and a device in a fleet, as [Enroll your first device](https://docs.hoistos.dev/get-started/first-device/) makes one. The firmware needs ESP-IDF and a board. The [documentation](https://docs.hoistos.dev/examples/) has a page for each example, with the same text.

This repository is a copy. The examples are written and tested together with Hoist OS, and every publication of the documentation that changes one brings a commit here. So a change made here does not last: tell us what is wrong or missing, and we change it at the source.
