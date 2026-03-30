# ============================================================
#  Musical Chess Board - MicroPython for Raspberry Pi Pico
# ============================================================
#
#  Hardware layout:
#   - 4x CD74HC4067 (1-of-16) analog multiplexers
#   - 64 Hall-effect sensors (one per square, active LOW)
#   - Buzzer/speaker on GPIO8 (PWM)
#
#  Pin assignments:
#   Shared mux select lines (same on all 4 muxes):
#       S0 = GPIO4
#       S1 = GPIO5
#       S2 = GPIO6
#       S3 = GPIO7
#
#   Mux COM (signal) read pins:
#       Mux 0 -> GPIO0  (squares  0-15,  board ranks 1-2)
#       Mux 1 -> GPIO1  (squares 16-31,  board ranks 3-4)
#       Mux 2 -> GPIO2  (squares 32-47,  board ranks 5-6)
#       Mux 3 -> GPIO3  (squares 48-63,  board ranks 7-8)
#
#  Square numbering (0-indexed):
#       square = row * 8 + col
#       row 0 = board rank 1, row 7 = board rank 8
#       col 0 = file A,       col 7 = file H
#
#  Note mapping - each ROW (rank) plays one note of C major:
#       Rank 1 (row 0) = C4  (261 Hz)
#       Rank 2 (row 1) = D4  (294 Hz)
#       Rank 3 (row 2) = E4  (330 Hz)
#       Rank 4 (row 3) = F4  (349 Hz)
#       Rank 5 (row 4) = G4  (392 Hz)
#       Rank 6 (row 5) = A4  (440 Hz)
#       Rank 7 (row 6) = B4  (494 Hz)
#       Rank 8 (row 7) = C5  (523 Hz)
#   All 8 squares in a rank play the same note.
#
#  Hall sensor polarity:
#   Active LOW assumed (magnet present -> pin reads 0).
#   Change '== 0' to '== 1' below if yours are active HIGH.
# ============================================================

import machine
import utime

# ── Pin setup ────────────────────────────────────────────────

SELECT_PINS = [
    machine.Pin(4, machine.Pin.OUT),   # S0
    machine.Pin(5, machine.Pin.OUT),   # S1
    machine.Pin(6, machine.Pin.OUT),   # S2
    machine.Pin(7, machine.Pin.OUT),   # S3
]

COM_PINS = [
    machine.Pin(0, machine.Pin.IN, machine.Pin.PULL_UP),  # Mux 0: squares  0-15
    machine.Pin(1, machine.Pin.IN, machine.Pin.PULL_UP),  # Mux 1: squares 16-31
    machine.Pin(2, machine.Pin.IN, machine.Pin.PULL_UP),  # Mux 2: squares 32-47
    machine.Pin(3, machine.Pin.IN, machine.Pin.PULL_UP),  # Mux 3: squares 48-63
]

pwm = machine.PWM(machine.Pin(8))
pwm.duty_u16(0)   # Silent on startup

# ── Note table (index = row = rank - 1) ─────────────────────
NOTE_NAMES = ['C4', 'D4', 'E4', 'F4', 'G4', 'A4', 'B4', 'C5']
NOTE_FREQS = [ 261,  294,  330,  349,  392,  440,  494,  523]

# ── Tunable parameters ───────────────────────────────────────
NOTE_DURATION_MS = 300    # How long each note sounds (ms)
DEBOUNCE_MS      = 250    # Per-square cooldown to prevent re-triggering (ms)
MUX_SETTLE_US    = 5      # Settle time after changing mux channel (us)
PWM_DUTY         = 32768  # 50% duty = full volume; reduce for quieter output


# ── State ────────────────────────────────────────────────────
last_trigger_ms = [0] * 64   # Timestamps of last trigger per square


# ── Helpers ──────────────────────────────────────────────────

def set_channel(ch):
    """Set the 4 shared select lines to address channel ch (0-15)."""
    SELECT_PINS[0].value((ch >> 0) & 1)
    SELECT_PINS[1].value((ch >> 1) & 1)
    SELECT_PINS[2].value((ch >> 2) & 1)
    SELECT_PINS[3].value((ch >> 3) & 1)


def play_note(freq, duration_ms):
    """Play a PWM square wave at freq Hz, then silence the speaker."""
    pwm.freq(freq)
    pwm.duty_u16(PWM_DUTY)
    utime.sleep_ms(duration_ms)
    pwm.duty_u16(0)


def square_to_note(square):
    """Return (frequency, note_name) for square index 0-63."""
    row = square // 8          # row 0-7 maps directly to note 0-7
    return NOTE_FREQS[row], NOTE_NAMES[row]


# ── Main scan loop ───────────────────────────────────────────

def main():
    print("Musical Chess Board - ready")
    print("Rank 1-8 : C4  D4  E4  F4  G4  A4  B4  C5")
    print("=" * 45)

    while True:
        now = utime.ticks_ms()

        # Iterate through all 16 mux channels
        for ch in range(16):
            set_channel(ch)
            utime.sleep_us(MUX_SETTLE_US)  # Let mux output settle

            # Read all four muxes at this channel in one pass
            for mux in range(4):
                square   = mux * 16 + ch         # 0-63
                occupied = COM_PINS[mux].value() == 0  # Active LOW

                if occupied:
                    elapsed = utime.ticks_diff(now, last_trigger_ms[square])
                    if elapsed >= DEBOUNCE_MS:
                        # Record trigger time first to block re-entry during note play
                        last_trigger_ms[square] = utime.ticks_ms()

                        freq, name = square_to_note(square)
                        rank = (square // 8) + 1
                        file = chr(ord('A') + (square % 8))
                        print("  {}{} -> {}  ({} Hz)".format(file, rank, name, freq))
                        play_note(freq, NOTE_DURATION_MS)

        utime.sleep_ms(10)   # Brief pause between full-board scans


# ── Entry point ──────────────────────────────────────────────
main()