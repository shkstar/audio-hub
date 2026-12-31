"""Optional Core Audio helper. Only a named digital loopback can be shared."""

import json
import sys

BLOCK = 960
CABLE = "BlackHole 2ch"


def endpoints(sd):
    result = []
    for i, device in enumerate(sd.query_devices()):
        name = device["name"]
        source = name == CABLE
        if not source and any(
            x in name.casefold()
            for x in ("blackhole", "loopback", "aggregate", "multi-output", "virtual")
        ):
            continue
        if device["max_input_channels" if source else "max_output_channels"] >= 2:
            result.append((source, name, i))
    return result


def main():
    import sounddevice as sd

    mode = sys.argv[1]
    devices = endpoints(sd)
    if mode == "list":
        print(json.dumps(devices))
        return
    source = mode == "share"
    name, index = sys.argv[2], int(sys.argv[3])
    if (source, name, index) not in devices or mode not in ("play", "share"):
        raise ValueError("Selected endpoint changed")
    kind = sd.RawInputStream if source else sd.RawOutputStream
    with kind(
        device=index, samplerate=48000, channels=2, dtype="int16", blocksize=BLOCK
    ) as stream:
        if not source:
            sys.stdout.buffer.write(b"\x01")
            sys.stdout.buffer.flush()
        while stream.active:
            if source:
                block, _ = stream.read(BLOCK)
                sys.stdout.buffer.write(block)
                sys.stdout.buffer.flush()
            else:
                block = sys.stdin.buffer.read(4 * BLOCK)
                if len(block) != 4 * BLOCK:
                    break
                stream.write(block)


if __name__ == "__main__":
    main()
