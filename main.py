# Every open puzzle or search branch is a 512-bit lane of one big int: 8 rows of 8
# cells, one byte of candidate bits per cell. Each operation works on all lanes.
import os

W = 64  # lanes per round
BITS = b"\1\2\4\10\20\40\100\200"  # candidate bit of each number 1 to 8
# branching cost by candidate byte: 13 + 10 per candidate, or 126 when there is nothing to choose
COST = (
    b"~~~!~!!+~!!+!++5~!!+!++5!++5+55?~!!+!++5!++5+55?!++5+55?+55?5??I"
    b"~!!+!++5!++5+55?!++5+55?+55?5??I!++5+55?+55?5??I+55?5??I5??I?IIS"
    b"~!!+!++5!++5+55?!++5+55?+55?5??I!++5+55?+55?5??I+55?5??I5??I?IIS"
    b"!++5+55?+55?5??I+55?5??I5??I?IIS+55?5??I5??I?IIS5??I?IIS?IISISS]"
)


def num(b):
    return int.from_bytes(b, "little")


def seen(x, s):
    # 8 fields s bits apart: two halves of their OR, and what occurs at least twice
    y = x >> s
    t = x & y
    x |= y
    y = x >> 2 * s
    t |= t >> 2 * s | x & y
    x |= y
    y = x >> 4 * s
    return x, y, t | t >> 4 * s | x & y


def down(x):
    x |= x << 64
    x |= x << 128
    return x | x << 256


def solve_batch(raw):
    p = raw.find(b"\n") + 1
    todo = []
    size = 64 * int(raw[:p])
    # less[(v - u) * 2048 + u] marks "cell u < cell v"; negative offsets wrap around
    less = bytearray(34816)
    valid = b""
    for i in range(-432, size - 432, 64):
        n = raw[p] - 48
        e = raw.find(b"\n", p) + 1
        k = int(raw[p + 2:e])
        p = e + 2 * n * n
        full = bytes([2 ** n - 1])
        g = raw[e:p:2].translate(bytes.maketrans(b"012345678", full + BITS))
        if n < 8:
            g = b"".join([g[r:r + n].ljust(8, b"\0") for r in range(0, n * n, n)])
        todo.append(g.ljust(64, b"\0"))
        valid += ((full * n).ljust(8, b"\0") * n).ljust(64, b"\0")
        e = p
        p += 8 * k
        for r, c, s, t in zip(raw[e:p:8], raw[e + 2:p:8], raw[e + 4:p:8], raw[e + 6:p:8]):
            r = 8 * r + c
            less[(8 * s + t - r) * 2048 + r + i] = 127

    def cut(m):
        m = m.to_bytes(size, "little")
        return [m[i:i + 64] for i in range(0, size, 64)]

    def pick(m):
        return num(b"".join([m[i] for i in own]))

    O = num(b"\1" * 64 * W)
    m7 = O * 127
    m3 = O * 63
    m1 = O * 15
    r4 = num(b"\xff\0\0\0\0\0\0\0" * 8 * W)
    c4 = num((b"\xff" * 8).ljust(64, b"\0") * W)
    Z = num(b"\1" * 8)
    X = num(b"".join(todo))
    masks = [cut(num(valid))]
    for i in 2048, 32768, 16384, 18432:  # right, left, down, up
        m = num(less[i:i + 2048])
        X ^= X & (m & O) << 7  # the smaller cell is never 8
        masks.append(cut(m))
    todo = [*enumerate(cut(X))]
    done = {}
    zero = bytes(64)
    while todo:
        rest = todo[:-W]
        todo = todo[-W:]
        own, X = zip(*todo)
        size = 64 * len(own)
        X = num(b"".join(X))
        V, a, b, c, d = map(pick, masks)
        O = num(b"\1" * size)
        H = O << 7
        Q = H - O
        F = H | Q
        E = O << 8
        for k in 0, 1, 0, 1:  # bounds cost the most and pay off every other sweep
            old = X
            # naked singles leave their row and column; E - t carries out of cells with t = 0
            t = E - (X & (X | H) - O) & E
            S = X & t - (t >> 8)
            x = S | S >> 8
            x |= x >> 16
            y = S | S >> 64
            y |= y >> 128
            X = X ^ X & (((x | x >> 32) & r4) * Z | down((y | y >> 256) & c4)) | S
            if k:
                # bounds: L = bits up to the lowest candidate, A = bits above the highest
                L = (X | H) - O ^ X
                x = X | X >> 1 & m7
                x |= x >> 2 & m3
                A = (x | x >> 4 & m1) ^ F
                X ^= X & ((L & a) << 8 | (L & b) >> 8 | (L & c) << 64 | (L & d) >> 64
                          | A >> 9 & a | A << 7 & b | A >> 65 & c | A << 63 & d)
            # hidden singles: t = candidates with a second place in their row and column
            R, r, t = seen(X, 8)
            C, s, h = seen(X, 64)
            t = X & (t & r4) * Z & down(h & c4)
            h = X ^ t
            X ^= t & ((((h & m7) + Q | h) & H) >> 7) * 255
        # branch on few candidates, many open cells in the row and column, and
        # many inequalities with open cells
        t = (E - (X & (X | H) - O) & E) >> 8 ^ O
        g = X.to_bytes(size, "little")
        a |= b >> 8
        c |= d >> 64
        x = t + (t >> 8)
        x += x >> 16
        y = t + (t >> 64)
        y += y >> 128
        cell = (num(g.translate(COST)) - (x + (x >> 32) & r4) * Z - down(y + (y >> 256) & c4)
                - ((t >> 8 & a) + ((t & a) << 8) + (t >> 64 & c) + ((t & c) << 64)) * 2)
        # dead lanes: a value without a place or a cell without candidates
        bad = ((R | r) ^ V) & r4 | ((C | s) ^ V) & c4 | (((X & m7) + Q | X) >> 7 ^ V) & O
        bad, old, cell = [x.to_bytes(size, "little") for x in (bad, X ^ old, cell)]
        j = 0
        for i in own:
            e = j + 64
            if bad[j:e] == zero:
                x = g[j:e]
                if old[j:e] != zero:
                    rest.append((i, x))
                else:
                    t = cell[j:e]
                    k = min(t)
                    if k > 95:
                        done[i] = x
                    else:
                        k = t.index(k)
                        m = x[k]
                        while m:
                            t = m & -m
                            m ^= t
                            rest.append((i, x[:k] + bytes([t]) + x[k + 1:]))
            j = e
        todo = [x for x in rest if x[0] not in done]
    X = b"".join([done[i] for i in sorted(done)]).translate(bytes.maketrans(BITS, b"12345678"), b"\0")
    out = bytearray(b" " * 2 * len(X))
    out[::2] = X
    return out


def main():
    in_dir = os.environ.get("MAKEFUN_INPUT_DIR", "/input")
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    if not os.path.isdir(in_dir):  # run by hand: python3 main.py < sample.txt
        return open(1, "wb").write(solve_batch(open(0, "rb").read()))
    for fn in os.listdir(in_dir):
        if fn[-3:] == ".in":
            with open(out_dir + "/" + fn[:-3] + ".out", "wb") as f:
                f.write(solve_batch(open(in_dir + "/" + fn, "rb").read()))


if __name__ == "__main__":
    main()
    os._exit(0)  # skip interpreter teardown; files are already closed
