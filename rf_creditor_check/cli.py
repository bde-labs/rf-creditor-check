import os
import sys


USAGE = 'usage: rf-creditor-check FILE\n'


def classify(raw: bytes) -> tuple[int, str]:
    if len(raw) > 64:
        return 1, 'error too-large\n'
    if raw.endswith(b'\n'):
        raw = raw[:-1]
    if any(not (byte == 32 or 48 <= byte <= 57 or 65 <= byte <= 90 or 97 <= byte <= 122) for byte in raw):
        return 1, 'error bad-char\n'
    text = raw.replace(b' ', b'')
    if not 4 <= len(text) <= 25:
        return 1, 'error bad-length\n'
    if text[:2] != b'RF':
        return 1, 'error bad-prefix\n'
    if not all(48 <= byte <= 57 for byte in text[2:4]):
        return 1, 'error bad-digits\n'
    digits = ''
    for byte in text[4:] + text[:4]:
        digits += chr(byte) if 48 <= byte <= 57 else str((byte & ~32) - 65 + 10)
    if int(digits) % 97 != 1:
        return 1, 'error bad-check\n'
    return 0, 'rf-creditor-check ' + text.decode('ascii') + '\n'


def main(argv: list[str] = None) -> int:
    if argv is None:
        argv = sys.argv[1:]
    if len(argv) == 1 and argv[0] in ('-h', '--help'):
        sys.stdout.write(USAGE + 'Check one saved ISO 11649 RF creditor reference.\n')
        return 0
    if len(argv) != 1 or (argv[0].startswith('-') and argv[0] != '-') or '\n' in argv[0] or '\r' in argv[0]:
        sys.stderr.write(USAGE)
        return 2
    try:
        if argv[0] == '-':
            raw = os.read(0, 65)
        else:
            fd = os.open(argv[0], os.O_RDONLY)
            try:
                raw = os.read(fd, 65)
            finally:
                os.close(fd)
        code, output = classify(raw)
    except (OSError, RecursionError):
        code, output = 1, 'error unreadable\n'
    sys.stdout.write(output)
    return code


if __name__ == '__main__':
    sys.exit(main())
