"""Read original Pirates battle assessment and execution in the coastal stock round."""

import argparse
import hashlib
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import ai_rival_attack_win as attack

debug = attack.turn
TURN, SLOT, DEFENDER = 2, 6, 0
FOIL, TARGET = (2, 76), (1, 75)
DESIGN, DAMAGE = 22, 9


class NavalAttackObserver(attack.AttackObserver):
    def arm(self, slot):
        attacker, defender = self.unit(slot), self.unit(DEFENDER)
        if ((slot, self.word(debug.CURRENT_TURN), self.word(attack.UNIT_COUNT), self.word(attack.BASE_COUNT))
                != (SLOT, TURN, 7, 8) or self.read(0x00400000, 2) != b'MZ'
                or (attacker['owner'], attacker['prototype_id'], attacker['x'], attacker['y'], attacker['damage'])
                != (7, DESIGN, *FOIL, 0)
                or (defender['owner'], defender['prototype_id'], defender['x'], defender['y'], defender['damage'])
                != (1, DESIGN, *TARGET, DAMAGE)):
            raise RuntimeError('Original Pirates naval attack armed outside the declared stock actor or target')
        hooks = (debug.ENEMY_TURN, attack.BATTLE_FIGHT_2, attack.BATTLE_COMPUTE,
                 attack.VEH_KILL, 0, attack.EXECUTE_WATCHES)
        debug.ensure(self.api.SuspendThread(self.info.thread) != 0xffffffff)
        try:
            self.previous_registers = self.registers(self.context())
            self.replace_registers(hooks)
            now = self.registers(self.context())
            if (now[:4], now[5]) != (hooks[:4], hooks[5]):
                raise RuntimeError('Original Pirates battle watches failed hardware readback')
        finally:
            debug.ensure(self.api.ResumeThread(self.info.thread) != 0xffffffff)
        self.unit_position = debug.UNIT_TABLE + slot * debug.UNIT_STRIDE
        self.emit('ready')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for operand in ('executable', 'events', 'arm', 'stop'):
        parser.add_argument(operand, type=Path)
    args = parser.parse_args()
    exe = args.executable
    if exe.stat().st_size != debug.EXECUTABLE_SIZE or hashlib.sha256(exe.read_bytes()).hexdigest() != debug.EXECUTABLE_SHA256:
        raise RuntimeError('Unsupported original executable fingerprint')
    with args.events.open('x', buffering=1, encoding='utf-8') as output:
        NavalAttackObserver(output).run(exe, args.arm, args.stop)


if __name__ == '__main__':
    main()
