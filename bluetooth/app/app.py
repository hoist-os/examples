"""Switches the adapter on, logs what it sees, and uses the device that BLUETOOTH_DEVICE names.

Every event is one line of the log. The device is of Bluetooth Low Energy.
"""

import asyncio
import os
import signal
import sys

from bleak import BleakClient, BleakScanner
from bleak.exc import BleakError
from bleak.uuids import normalize_uuid_str
from dbus_fast import BusType, Message, MessageType, Variant
from dbus_fast.aio import MessageBus
from dbus_fast.errors import DBusError

ADDRESS = os.environ.get("BLUETOOTH_DEVICE", "").strip().upper()
CHARACTERISTIC = os.environ.get("BLUETOOTH_CHARACTERISTIC", "").strip()
# Addresses that were logged. Many devices change theirs every few minutes, so the list is emptied
# when it is full, or it would grow for as long as the device runs.
MOST_SEEN = 1000


class BluezError(Exception):
    pass


def log(text):
    print(text, flush=True)


def plain(text):
    """A name comes from whoever is near: keep it on one line."""
    return "".join(c if c.isprintable() else "?" for c in str(text))[:64]


def value(data):
    data = bytes(data)
    return f"{len(data)} bytes {data[:64].hex(' ')}"


async def call(bus, path, interface, member, signature="", body=()):
    message = Message(
        destination="org.bluez",
        path=path,
        interface=interface,
        member=member,
        signature=signature,
        body=list(body),
    )
    reply = await asyncio.wait_for(bus.call(message), 10)
    if reply.message_type == MessageType.ERROR:
        raise BluezError(f"{reply.error_name}: {reply.body[0] if reply.body else ''}")
    return reply.body


async def objects(bus):
    """Everything that BlueZ knows: adapters and devices, by their paths."""
    body = await call(bus, "/", "org.freedesktop.DBus.ObjectManager", "GetManagedObjects")
    return body[0]


def adapter_in(found):
    for path in sorted(found):
        if "org.bluez.Adapter1" in found[path]:
            return path, found[path]["org.bluez.Adapter1"]
    return None, None


def device_in(found, address):
    for path, interfaces in found.items():
        about = interfaces.get("org.bluez.Device1")
        if about and about["Address"].value == address:
            return path, about
    return None, None


async def use(bus, device):
    """Pairs, connects, reads and listens, until the connection is gone."""
    lost = asyncio.Event()
    async with BleakClient(
        device, disconnected_callback=lambda _: lost.set(), timeout=30
    ) as client:
        log(f"connected to {ADDRESS}")
        _, about = device_in(await objects(bus), ADDRESS)
        if about and about["Paired"].value:
            log("paired already")
        else:
            try:
                await asyncio.wait_for(client.pair(), 30)
                log("paired")
            except (BleakError, DBusError, TimeoutError) as error:
                # Many sensors want no pairing and answer it with an error.
                log(f"not paired, going on without: {plain(error) or 'no answer'}")

        for service in client.services:
            characteristics = ", ".join(
                f"{c.uuid} ({' '.join(c.properties)})" for c in service.characteristics
            )
            log(f"service {service.uuid} {plain(service.description)}: {characteristics}")

        if CHARACTERISTIC:
            await listen(client)

        while client.is_connected and not lost.is_set():
            try:
                await asyncio.wait_for(lost.wait(), 10)
            except TimeoutError:
                pass
    log(f"connection to {ADDRESS} lost, looking for it again")


async def listen(client):
    try:
        wanted = normalize_uuid_str(CHARACTERISTIC)
        characteristic = client.services.get_characteristic(wanted)
    except (ValueError, BleakError) as error:
        log(f"BLUETOOTH_CHARACTERISTIC: {plain(error)}")
        return
    if characteristic is None:
        log(f"the device has no characteristic {plain(CHARACTERISTIC)}")
        return
    if "read" in characteristic.properties:
        data = await asyncio.wait_for(client.read_gatt_char(characteristic), 10)
        log(f"read {characteristic.uuid}: {value(data)}")
    if {"notify", "indicate"} & set(characteristic.properties):

        def received(_, data):
            log(f"notification {characteristic.uuid}: {value(data)}")

        await asyncio.wait_for(client.start_notify(characteristic, received), 10)
        log(f"listening for notifications of {characteristic.uuid}")


async def look(bus, adapter, seen):
    """Scans until the device of BLUETOOTH_DEVICE is there, or the adapter is gone."""
    path, about = device_in(await objects(bus), ADDRESS)
    if about and about["Connected"].value:
        # Left over from before a restart of this service. A connected device does not advertise.
        await call(bus, path, "org.bluez.Device1", "Disconnect")

    found = asyncio.get_running_loop().create_future()

    def detected(device, data):
        if device.address not in seen:
            if len(seen) >= MOST_SEEN:
                seen.clear()
            seen.add(device.address)
            name = plain(data.local_name or "-")
            log(f"seen {device.address} name {name} signal {data.rssi} dBm")
        if device.address.upper() == ADDRESS and not found.done():
            found.set_result(device)

    async with BleakScanner(detection_callback=detected):
        while not found.done():
            await asyncio.wait([found], timeout=10)
            if adapter_in(await objects(bus))[0] != adapter:
                return None
    return found.result()


async def run(bus):
    seen = set()
    said = None

    def say(text):
        """Once, and not at every attempt."""
        nonlocal said
        if text != said:
            log(text)
            said = text

    while True:
        try:
            adapter, about = adapter_in(await objects(bus))
            if adapter is None:
                say("no Bluetooth adapter, looking again every 10 seconds")
                await asyncio.sleep(10)
                continue
            if not about["Powered"].value:
                await call(
                    bus,
                    adapter,
                    "org.freedesktop.DBus.Properties",
                    "Set",
                    "ssv",
                    ("org.bluez.Adapter1", "Powered", Variant("b", True)),
                )
            say(f"adapter {adapter.rsplit('/', 1)[-1]} {about['Address'].value} is on, scanning")
            device = await look(bus, adapter, seen)
            if device:
                said = None
                await use(bus, device)
        except (BluezError, BleakError, DBusError, TimeoutError, OSError, EOFError) as error:
            if "ServiceUnknown" in str(error):
                say("no Bluetooth: BlueZ is not running, the log of radio says why")
            else:
                say(f"{type(error).__name__}: {plain(error) or 'no answer'}; trying again")
            await asyncio.sleep(5)


async def main():
    for _ in range(30):
        try:
            bus = await MessageBus(bus_type=BusType.SYSTEM).connect()
            break
        except OSError:
            await asyncio.sleep(1)
    else:
        sys.exit("no bus: is the service radio running?")

    work = asyncio.create_task(run(bus))
    gone = asyncio.create_task(bus.wait_for_disconnect())
    # A stop ends the connection to the device before the program ends.
    asyncio.get_running_loop().add_signal_handler(signal.SIGTERM, work.cancel)
    await asyncio.wait([work, gone], return_when=asyncio.FIRST_COMPLETED)
    if gone.done():
        # The radio service started again. So does this one, with a new bus: at once, without
        # trying to say goodbye on the old one.
        log("the bus is gone, starting again")
        os._exit(1)
    if not work.cancelled():
        work.result()


asyncio.run(main())
