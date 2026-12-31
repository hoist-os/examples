"""Switches one GPIO line every five seconds and reads another one.

It drives no line until GPIO_OUTPUT and GPIO_INPUT name both: a line that is chosen for you could
meet whatever is wired to your board.
"""

import os
import signal
import sys
import time

import gpiod
from gpiod.line import Bias, Direction, Value


def log(text):
    print(text, flush=True)


def number(name):
    text = os.environ[name]
    if not (text.isascii() and text.isdigit()):
        sys.exit(f"{name} is not the number of a line")
    return int(text)


def run(chip, output, input_):
    with gpiod.Chip(chip) as about:
        info = about.get_info()
    log(f"{chip} is {info.label} with {info.num_lines} lines")
    lines = {
        output: gpiod.LineSettings(direction=Direction.OUTPUT, output_value=Value.INACTIVE),
        # Low while nothing is connected.
        input_: gpiod.LineSettings(direction=Direction.INPUT, bias=Bias.PULL_DOWN),
    }
    with gpiod.request_lines(chip, consumer="hoist-pins", config=lines) as request:
        level = Value.INACTIVE
        while True:
            level = Value.ACTIVE if level == Value.INACTIVE else Value.INACTIVE
            request.set_value(output, level)
            time.sleep(0.1)
            read = request.get_value(input_)
            log(
                f"line {output} set to {int(level == Value.ACTIVE)}, "
                f"line {input_} reads {int(read == Value.ACTIVE)}"
            )
            time.sleep(5)


def main():
    signal.signal(signal.SIGTERM, lambda *_: sys.exit(0))
    chip = os.environ.get("GPIO_CHIP") or "/dev/gpiochip0"
    if not (os.environ.get("GPIO_OUTPUT") and os.environ.get("GPIO_INPUT")):
        log("no pin is driven: set GPIO_OUTPUT and GPIO_INPUT to the numbers of two lines")
        # A change of a variable starts the service again.
        while True:
            signal.pause()
    output = number("GPIO_OUTPUT")
    input_ = number("GPIO_INPUT")
    if output == input_:
        sys.exit("GPIO_OUTPUT and GPIO_INPUT are the same line")
    said = None
    while True:
        try:
            run(chip, output, input_)
        except (OSError, ValueError) as error:
            # A line that a driver holds, one that the chip has not, or another chip's name.
            if str(error) != said:
                said = str(error)
                log(f"cannot use {chip}: {said}; trying again every 10 seconds")
            time.sleep(10)


main()
