# Every open puzzle or search branch is a 512-bit lane of one big int: 8 rows of 8
# cells, one byte of candidate bits per cell. Each operation works on all lanes.
import os

W = 64  # lanes per round
K = 3  # sweeps per round
BITS = b"\1\2\4\10\20\40\100\200"  # candidate bit of each number 1 to 8


def num(b):
    return int.from_bytes(b, "little")


def seen(x, s):
    # OR of 8 fields s bits apart, and what occurs in two or more of them
    y = x >> s
    t = x & y
    x |= y
    y = x >> 2 * s
    t |= t >> 2 * s | x & y
    x |= y
    y = x >> 4 * s
    return x | y, t | t >> 4 * s | x & y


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
    # branch on few candidates, then many inequalities; 255 = nothing to choose
    cost = bytes([64 + 14 * m.bit_count() if m & m - 1 else 255 for m in range(256)])
    less = less[2048:4096], less[-2048:], less[16384:18432], less[-16384:-14336]
    a, b, c, d = [num(m) & O for m in less]
    t = a << 8 | b >> 8 | c << 64 | d >> 64
    deg = cut(((a + b + c + d + (a << 8) + (b >> 8) + (c << 64) + (d >> 64)) * 10).to_bytes(2048, "little"))
    # the smaller cell is never n, the larger never 1
    X = num(b"".join(todo))
    V = num(valid)
    X ^= X & (t | (a | b | c | d) * 255 & (V ^ V >> 1 & m7))
    todo = list(enumerate(cut(X.to_bytes(size, "little"))))
    valid = cut(valid)
    less = [cut(m) for m in less]
    done = {}
    zero = bytes(64)
    while todo:
        rest = todo[:-W]
        todo = todo[-W:]
        own = [i for i, _ in todo]
        size = 64 * len(todo)
        X = num(b"".join([g for _, g in todo]))
        V = pick(valid)
        a, b, c, d = [pick(m) for m in less]
        O = num(b"\1" * size)
        H = O << 7
        Q = H - O
        F = H | Q
        for _ in range(K):
            old = X
            # hidden singles: values with one place in a row / column
            R, t = seen(X, 8)
            R &= r4
            C, y = seen(X, 64)
            C &= c4
            h = ((R ^ R & t) * Z | down(C ^ C & y)) & X
            X ^= X & ((((h & m7) + Q | h) & H) >> 7) * 255 ^ h
            # naked singles leave their row and column
            t = X & (X | H) - O
            S = X ^ X & ((((t & m7) + Q | t) & H) >> 7) * 255
            x = S | S >> 8
            x |= x >> 16
            y = S | S >> 64
            y |= y >> 128
            x = ((x | x >> 32) & r4) * Z | down((y | y >> 256) & c4)
            X ^= X & (x ^ x & S)
            # bounds: bits below the lowest / above the highest candidate
            B = ((X | H) - O | X) ^ X
            x = X | X >> 1 & m7
            x |= x >> 2 & m3
            A = (x | x >> 4 & m1 | O) ^ F
            X ^= X & ((B & a) << 9 | (B & b) >> 7 | (B & c) << 65 | (B & d) >> 63
                      | A >> 9 & a | A << 7 & b | A >> 65 & c | A << 63 & d)
        # dead lanes: a value without a place or a cell without candidates
        bad = (R ^ V & r4 | C ^ V & c4 | (((X & m7) + Q | X) >> 7 ^ V) & O).to_bytes(size, "little")
        old = (X ^ old).to_bytes(size, "little")
        X = X.to_bytes(size, "little")
        score = (num(X.translate(cost)) - pick(deg)).to_bytes(size, "little")
        j = 0
        for i in own:
            e = j + 64
            if bad[j:e] == zero:
                g = X[j:e]
                if old[j:e] != zero:
                    rest.append((i, g))
                else:
                    t = score[j:e]
                    k = min(t)
                    if k > 180:
                        done[i] = g
                    else:
                        k = t.index(k)
                        m = g[k]
                        while m:
                            t = m & -m
                            m ^= t
                            rest.append((i, g[:k] + bytes([t]) + g[k + 1:]))
            j = e
        todo = [x for x in rest if x[0] not in done]
    X = b"".join([done[i] for i in sorted(done)])
    X = X.translate(bytes.maketrans(BITS, b"12345678"), b"\0")
    out = bytearray(b" " * 2 * len(X))
    out[::2] = X
    return out


def main():
    in_dir = os.environ.get("MAKEFUN_INPUT_DIR", "/input")
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    if not os.path.isdir(in_dir):  # run by hand: python3 main.py < sample.txt
        with open(0, "rb") as f, open(1, "wb") as g:
            g.write(solve_batch(f.read()))
        return
    for fn in os.listdir(in_dir):
        if fn[-3:] == ".in":
            with open(in_dir + "/" + fn, "rb") as f:
                raw = f.read()
            with open(out_dir + "/" + fn[:-3] + ".out", "wb") as f:
                f.write(solve_batch(raw))


if __name__ == "__main__":
    main()
    os._exit(0)  # skip interpreter teardown; files are already closed
