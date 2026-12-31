# Building Q9

Use a fresh MicroPython checkout with Git submodules, Python 3, Arm GNU Toolchain, newlib, Make and CMake. The commands below run from this repository root under a POSIX shell. Set MP to an unused checkout location. The RP2 board manifest freezes every file under ports/rp2/modules. Keep user secrets out of that tree.

~~~sh
set -eu
ROOT="$(pwd)"
MP="$ROOT/../micropython-q9"
git clone --branch v1.29.0 --depth 1 https://github.com/micropython/micropython.git "$MP"
test "$(git -C "$MP" rev-parse HEAD)" = 0fd6c573ea815774668bbb16b8e197c8822368b2
make -C "$MP/mpy-cross" -j4
make -C "$MP/ports/rp2" BOARD=RPI_PICO2_W submodules
test "$(git -C "$MP/lib/cyw43-driver" rev-parse HEAD)" = 055d64274b014dd7b1c2fc94d26e8a18face7124
git -C "$MP" apply "$ROOT/patches/micropython.patch"
git -C "$MP/lib/cyw43-driver" apply "$ROOT/patches/cyw43.patch"
python3 tools/assets.py
cp src/q9*.py "$MP/ports/rp2/modules/"
make -C "$MP/ports/rp2" BOARD=RPI_PICO2_W -j4
ls "$MP/ports/rp2/build-RPI_PICO2_W/firmware.uf2"
~~~

The supplied binary was built on Windows with Arm GNU 14.2.Rel1, MicroPython mpy-cross 1.29.0, CMake 3.31.6, Ninja, pioasm 2.3.0 and picotool 2.3.1. For that environment also apply patches/windows.patch to MicroPython and copy tools/winqstr.py into its py directory. Use Git's touch utility on PATH, set MICROPY_MPYCROSS to the binary and use the CMake generator Ninja with MICROPY_BOARD=RPI_PICO2_W, PICO_TOOLCHAIN_PATH, pioasm_DIR and picotool_DIR set for your installation. The Windows patch replaces a shell quoting pipeline. Do not apply it to the POSIX recipe. Toolchains and build paths can change the checksum of a rebuild.

The MicroPython patch selects Q9 startup, increases the UDP queue to twelve, and exposes aggregate diagnostics. The CYW43 host patch keeps bounded transmit queuing and credit probes. The Q7 packet arrays have been removed. The radio firmware itself was not modified. q9_act.py is the project-supplied gesture engine. q9_ws.py uses the public GTS Root R4 from the system CA bundle for the current GrowBot relay. Recheck the trust chain if that service changes certificates or CA. Never disable verification to make a test pass.

Run python3 tests/test_motion.py on a workstation before flashing. It substitutes a deterministic clock and simulated outputs. See the README for the hardware-only tests.
