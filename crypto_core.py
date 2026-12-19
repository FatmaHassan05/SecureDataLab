"""crypto_core.py - all algorithms implemented from scratch (no crypto libs)."""
import os, math, struct, json, base64, secrets

M32 = 0xFFFFFFFF
def rotl(x, n): return ((x << n) | (x >> (32 - n))) & M32
def rotr(x, n): return ((x >> n) | (x << (32 - n))) & M32
def i2b(n): return n.to_bytes(max(1, (n.bit_length() + 7) // 8), "big")

# ======================= S-DES =======================
P10 = [3,5,2,7,4,10,1,9,8,6]; P8 = [6,3,7,4,8,5,10,9]
SIP = [2,6,3,1,4,8,5,7]; SIPI = [4,1,3,5,7,2,8,6]
SEP = [4,1,2,3,2,3,4,1]; SP4 = [2,4,3,1]
S0 = [[1,0,3,2],[3,2,1,0],[0,2,1,3],[3,1,3,2]]
S1 = [[0,1,2,3],[2,0,1,3],[3,0,1,0],[2,1,0,3]]
def _p(s, t): return "".join(s[i-1] for i in t)
def _x(a, b): return "".join("1" if x != y else "0" for x, y in zip(a, b))
def _ls(s, n): return s[n:] + s[:n]

def sdes_keys(key10):
    if len(key10) != 10 or set(key10) - {"0", "1"}: raise ValueError("S-DES key must be 10 bits (0/1)")
    p = _p(key10, P10); l, r = _ls(p[:5], 1), _ls(p[5:], 1)
    k1 = _p(l + r, P8); l, r = _ls(l, 2), _ls(r, 2)
    return k1, _p(l + r, P8)

def _sf(r, k):
    e = _x(_p(r, SEP), k); a, b = e[:4], e[4:]
    o0 = format(S0[int(a[0] + a[3], 2)][int(a[1] + a[2], 2)], "02b")
    o1 = format(S1[int(b[0] + b[3], 2)][int(b[1] + b[2], 2)], "02b")
    return _p(o0 + o1, SP4)

def sdes_block(bits, k1, k2, decrypt=False, trace=None):
    if decrypt: k1, k2 = k2, k1
    t = _p(bits, SIP); l, r = t[:4], t[4:]
    if trace is not None: trace.append(f"IP({bits}) = {t}   L0={l} R0={r}")
    l1 = _x(l, _sf(r, k1))
    if trace is not None: trace.append(f"Round 1 (K1={k1}): L={l1} R={r}  -> swap")
    l, r = r, l1
    l2 = _x(l, _sf(r, k2))
    if trace is not None: trace.append(f"Round 2 (K2={k2}): L={l2} R={r}")
    out = _p(l2 + r, SIPI)
    if trace is not None: trace.append(f"IP^-1 = {out}")
    return out

def sdes_bytes(data, key10, decrypt=False, trace=None):
    k1, k2 = sdes_keys(key10)
    return bytes(int(sdes_block(format(b, "08b"), k1, k2, decrypt, trace if i == 0 else None), 2)
                 for i, b in enumerate(data))

# ======================= DES =======================
IP = [58,50,42,34,26,18,10,2,60,52,44,36,28,20,12,4,62,54,46,38,30,22,14,6,64,56,48,40,32,24,16,8,57,49,41,33,25,17,9,1,59,51,43,35,27,19,11,3,61,53,45,37,29,21,13,5,63,55,47,39,31,23,15,7]
FP = [40,8,48,16,56,24,64,32,39,7,47,15,55,23,63,31,38,6,46,14,54,22,62,30,37,5,45,13,53,21,61,29,36,4,44,12,52,20,60,28,35,3,43,11,51,19,59,27,34,2,42,10,50,18,58,26,33,1,41,9,49,17,57,25]
EXP = [32,1,2,3,4,5,4,5,6,7,8,9,8,9,10,11,12,13,12,13,14,15,16,17,16,17,18,19,20,21,20,21,22,23,24,25,24,25,26,27,28,29,28,29,30,31,32,1]
PBOX = [16,7,20,21,29,12,28,17,1,15,23,26,5,18,31,10,2,8,24,14,32,27,3,9,19,13,30,6,22,11,4,25]
PC1 = [57,49,41,33,25,17,9,1,58,50,42,34,26,18,10,2,59,51,43,35,27,19,11,3,60,52,44,36,63,55,47,39,31,23,15,7,62,54,46,38,30,22,14,6,61,53,45,37,29,21,13,5,28,20,12,4]
PC2 = [14,17,11,24,1,5,3,28,15,6,21,10,23,19,12,4,26,8,16,7,27,20,13,2,41,52,31,37,47,55,30,40,51,45,33,48,44,49,39,56,34,53,46,42,50,36,29,32]
SHIFTS = [1,1,2,2,2,2,2,2,1,2,2,2,2,2,2,1]
_SB = """14 4 13 1 2 15 11 8 3 10 6 12 5 9 0 7 0 15 7 4 14 2 13 1 10 6 12 11 9 5 3 8 4 1 14 8 13 6 2 11 15 12 9 7 3 10 5 0 15 12 8 2 4 9 1 7 5 11 3 14 10 0 6 13
15 1 8 14 6 11 3 4 9 7 2 13 12 0 5 10 3 13 4 7 15 2 8 14 12 0 1 10 6 9 11 5 0 14 7 11 10 4 13 1 5 8 12 6 9 3 2 15 13 8 10 1 3 15 4 2 11 6 7 12 0 5 14 9
10 0 9 14 6 3 15 5 1 13 12 7 11 4 2 8 13 7 0 9 3 4 6 10 2 8 5 14 12 11 15 1 13 6 4 9 8 15 3 0 11 1 2 12 5 10 14 7 1 10 13 0 6 9 8 7 4 15 14 3 11 5 2 12
7 13 14 3 0 6 9 10 1 2 8 5 11 12 4 15 13 8 11 5 6 15 0 3 4 7 2 12 1 10 14 9 10 6 9 0 12 11 7 13 15 1 3 14 5 2 8 4 3 15 0 6 10 1 13 8 9 4 5 11 12 7 2 14
2 12 4 1 7 10 11 6 8 5 3 15 13 0 14 9 14 11 2 12 4 7 13 1 5 0 15 10 3 9 8 6 4 2 1 11 10 13 7 8 15 9 12 5 6 3 0 14 11 8 12 7 1 14 2 13 6 15 0 9 10 4 5 3
12 1 10 15 9 2 6 8 0 13 3 4 14 7 5 11 10 15 4 2 7 12 9 5 6 1 13 14 0 11 3 8 9 14 15 5 2 8 12 3 7 0 4 10 1 13 11 6 4 3 2 12 9 5 15 10 11 14 1 7 6 0 8 13
4 11 2 14 15 0 8 13 3 12 9 7 5 10 6 1 13 0 11 7 4 9 1 10 14 3 5 12 2 15 8 6 1 4 11 13 12 3 7 14 10 15 6 8 0 5 9 2 6 11 13 8 1 4 10 7 9 5 0 15 14 2 3 12
13 2 8 4 6 15 11 1 10 9 3 14 5 0 12 7 1 15 13 8 10 3 7 4 12 5 6 11 0 14 9 2 7 11 4 1 9 12 14 2 0 6 10 13 15 3 5 8 2 1 14 7 4 10 8 13 15 12 9 0 3 5 6 11"""
SBOX = [list(map(int, l.split())) for l in _SB.splitlines()]

def _bits(b): return [(x >> (7 - i)) & 1 for x in b for i in range(8)]
def _bytes(bits): return bytes(int("".join(map(str, bits[i:i+8])), 2) for i in range(0, len(bits), 8))
def _pm(bits, t): return [bits[i-1] for i in t]

def des_key_bytes(key):
    """16 hex chars -> raw key, otherwise text padded/truncated to 8 bytes."""
    if isinstance(key, bytes): return (key + b"\0" * 8)[:8]
    k = key.strip()
    if len(k) == 16 and all(c in "0123456789abcdefABCDEF" for c in k): return bytes.fromhex(k)
    return (k.encode() + b"\0" * 8)[:8]

def des_round_keys(key8):
    b = _pm(_bits(key8), PC1); c, d = b[:28], b[28:]; ks = []
    for s in SHIFTS:
        c, d = c[s:] + c[:s], d[s:] + d[:s]; ks.append(_pm(c + d, PC2))
    return ks

class DES:
    def __init__(self, key8): self.ks = des_round_keys(key8)
    def block(self, blk, decrypt=False, trace=None):
        b = _pm(_bits(blk), IP); l, r = b[:32], b[32:]
        if trace is not None: trace.append(("Message - Initial Permutation (IP)", "".join(map(str, b)) + f"\nL0 = {_bytes(l).hex()}   R0 = {_bytes(r).hex()}"))
        rows = []
        for n, k in enumerate(self.ks[::-1] if decrypt else self.ks, 1):
            x = [a ^ c for a, c in zip(_pm(r, EXP), k)]; out = []
            for i in range(8):
                s = x[6*i:6*i+6]; v = SBOX[i][((s[0] << 1) | s[5]) * 16 + ((s[1] << 3) | (s[2] << 2) | (s[3] << 1) | s[4])]
                out += [(v >> 3) & 1, (v >> 2) & 1, (v >> 1) & 1, v & 1]
            l, r = r, [a ^ c for a, c in zip(l, _pm(out, PBOX))]
            rows.append(f"Round {n:<2}: L = {_bytes(l).hex()}   R = {_bytes(r).hex()}")
        res = _bytes(_pm(r + l, FP))
        if trace is not None:
            trace.append(("16 Feistel rounds  (L_i = R_(i-1) ,  R_i = L_(i-1) xor f(R_(i-1), K_i))", "\n".join(rows)))
            trace.append(("Final permutation (IP^-1) after swapping R16 L16", res.hex() + "  =  " + "".join(f"{x:08b}" for x in res)))
        return res

def des_encrypt(data, key, progress=None):
    d = DES(des_key_bytes(key)); n = 8 - len(data) % 8; data += bytes([n]) * n
    iv = os.urandom(8); prev = iv; out = []; nb = len(data) // 8
    for i in range(nb):
        prev = d.block(bytes(x ^ y for x, y in zip(data[8*i:8*i+8], prev))); out.append(prev)
        if progress and i % 512 == 0: progress(i / nb)
    return iv + b"".join(out)

def des_decrypt(data, key, progress=None):
    d = DES(des_key_bytes(key)); iv, body = data[:8], data[8:]
    if len(body) == 0 or len(body) % 8: raise ValueError("Corrupted ciphertext (bad length)")
    prev = iv; out = []; nb = len(body) // 8
    for i in range(nb):
        c = body[8*i:8*i+8]; out.append(bytes(x ^ y for x, y in zip(d.block(c, True), prev))); prev = c
        if progress and i % 512 == 0: progress(i / nb)
    pt = b"".join(out); n = pt[-1]
    if not 1 <= n <= 8 or pt[-n:] != bytes([n]) * n: raise ValueError("Wrong key or corrupted data")
    return pt[:-n]

# ======================= Vigenere (extra algorithm, works on bytes) =======================
def vigenere(data, key, decrypt=False):
    k = key.encode() if isinstance(key, str) else key
    if not k: raise ValueError("Vigenere key is empty")
    s = -1 if decrypt else 1
    return bytes((b + s * k[i % len(k)]) % 256 for i, b in enumerate(data))

def vigenere_trace(data, key, decrypt=False):
    k = key.encode() if isinstance(key, str) else key; n = min(len(data), 8); s = -1 if decrypt else 1; op = "-" if decrypt else "+"
    al = "message : " + " ".join(f"{b:3d}" for b in data[:n]) + (" ..." if len(data) > n else "") + "\nkey     : " + " ".join(f"{k[i % len(k)]:3d}" for i in range(n)) + (" ..." if len(data) > n else "")
    return [al] + [f"byte {i}: ({data[i]} {op} {k[i % len(k)]}) mod 256 = {(data[i] + s * k[i % len(k)]) % 256}" for i in range(n)]

# ======================= Hashes =======================
def md5(data, info=None):
    s = [7,12,17,22]*4 + [5,9,14,20]*4 + [4,11,16,23]*4 + [6,10,15,21]*4
    K = [int(abs(math.sin(i + 1)) * 2**32) & M32 for i in range(64)]
    a0, b0, c0, d0 = 0x67452301, 0xEFCDAB89, 0x98BADCFE, 0x10325476
    L = len(data) * 8; zeros = (448 - (L + 1)) % 512
    m = data + b"\x80"; m += b"\0" * ((56 - len(m)) % 64) + struct.pack("<Q", L & (2**64 - 1))
    st = info.setdefault("steps", []) if info is not None else None
    if st is not None:
        st.append(("1.1 Padding Bits", f"message = {L} bits. Append '1' then {zeros} zeros -> {L+1+zeros} bits (64 bits less than a multiple of 512)"))
        st.append(("1.2 Padding Length", f"original length ({L}) as 64 bits = {L:064b}\nfinal message = {len(m)*8} bits = {len(m)//64} block(s) of 512 bits"))
        st.append(("2. Initialize MD Buffer (4 x 32 bit = 128 bit)", f"A = {a0:08x}\nB = {b0:08x}\nC = {c0:08x}\nD = {d0:08x}"))
    for off in range(0, len(m), 64):
        M = struct.unpack("<16I", m[off:off+64]); A, B, C, D = a0, b0, c0, d0
        if st is not None and off == 0:
            st.append(("3. Divide each 512-bit block into 16 parts (first block)", "\n".join(f"M[{i:<2}] = {x:08x}" for i, x in enumerate(M))))
        for i in range(64):
            if i < 16: F, g = (B & C) | (~B & D), i
            elif i < 32: F, g = (D & B) | (~D & C), (5*i + 1) % 16
            elif i < 48: F, g = B ^ C ^ D, (3*i + 5) % 16
            else: F, g = C ^ (B | (~D & M32)), (7*i) % 16
            F = (F + A + K[i] + M[g]) & M32
            A, D, C = D, C, B; B = (B + rotl(F, s[i])) & M32
            if st is not None and off == 0 and i % 16 == 15:
                fn = "FGHI"[i // 16]
                st.append((f"4. Round {i//16+1} (16 operations, function {fn}):  R = B + ((A + {fn}(B,C,D) + M[i] + K[i]) <<< n)", f"A = {A:08x}  B = {B:08x}  C = {C:08x}  D = {D:08x}"))
        a0, b0, c0, d0 = [(x + y) & M32 for x, y in zip((a0, b0, c0, d0), (A, B, C, D))]
    out = struct.pack("<4I", a0, b0, c0, d0)
    if st is not None: st.append(("Digest = A|B|C|D (little-endian)", out.hex()))
    return out

def sha1(data, info=None):
    h = [0x67452301, 0xEFCDAB89, 0x98BADCFE, 0x10325476, 0xC3D2E1F0]
    L = len(data) * 8; zeros = (448 - (L + 1)) % 512
    m = data + b"\x80"; m += b"\0" * ((56 - len(m)) % 64) + struct.pack(">Q", L)
    st = info.setdefault("steps", []) if info is not None else None
    if st is not None:
        st.append(("Task 1 - Appending Padding Bits", f"message = {L} bits. Append '1' then {zeros} zeros -> {L+1+zeros} bits (= 448 mod 512)"))
        st.append(("Task 2 - Appending Length", f"64-bit length of the message ({L}) = {L:064b}\nlow-order word then high-order word are appended; total = {len(m)*8} bits = {len(m)//64} block(s)"))
    for off in range(0, len(m), 64):
        w = list(struct.unpack(">16I", m[off:off+64])); first = off == 0 and st is not None
        for i in range(16, 80): w.append(rotl(w[i-3] ^ w[i-8] ^ w[i-14] ^ w[i-16], 1))
        if first:
            st.append(("Task 3 - Generate 80 words  (W[i] = (W[i-3] xor W[i-8] xor W[i-14] xor W[i-16]) <<< 1)",
                       "\n".join(f"W{i:<2} = {w[i]:032b}" for i in range(16)) + f"\n...\nW16 = {w[16]:08x}   W79 = {w[79]:08x}"))
            st.append(("Task 4 - Processing functions (4 groups x 20 words)",
                       "G1 (0-19)  : f = (B and C) or ((not B) and D)    K = 5A827999\nG2 (20-39) : f = B xor C xor D                   K = 6ED9EBA1\n"
                       "G3 (40-59) : f = (B and C) or (B and D) or (C and D)   K = 8F1BBCDC\nG4 (60-79) : f = B xor C xor D                   K = CA62C1D6"))
        a, b, c, d, e = h; rows = []
        for i in range(80):
            if i < 20: f, k = (b & c) | (~b & d), 0x5A827999
            elif i < 40: f, k = b ^ c ^ d, 0x6ED9EBA1
            elif i < 60: f, k = (b & c) | (b & d) | (c & d), 0x8F1BBCDC
            else: f, k = b ^ c ^ d, 0xCA62C1D6
            t = (rotl(a, 5) + f + e + k + w[i]) & M32          # temp = (A <<< 5) + f + E + K + W[i]
            e, d, c, b, a = d, c, rotl(b, 30), a, t            # E=D, D=C, C=B<<<30, B=A, A=temp
            if i % 20 == 19: rows.append(f"after word {i+1:<2}: A={a:08x} B={b:08x} C={c:08x} D={d:08x} E={e:08x}")
        h = [(x + y) & M32 for x, y in zip(h, (a, b, c, d, e))]
        if first:
            st.append(("Task 5 - temp = (A<<<5) + f + E + K + W[i] ; E=D, D=C, C=B<<<30, B=A, A=temp (first block)", "\n".join(rows)))
    out = struct.pack(">5I", *h)
    if st is not None: st.append(("Task 6 - Hash value = h0 | h1 | h2 | h3 | h4", "  ".join(f"h{i}={x:08x}" for i, x in enumerate(h)) + "\n" + out.hex()))
    return out

HASHES = {"MD5": md5, "SHA-1": sha1}

# ======================= Number theory =======================
def is_prime(n, rounds=24):
    if n < 2: return False
    for p in (2,3,5,7,11,13,17,19,23,29,31,37):
        if n % p == 0: return n == p
    d, r = n - 1, 0
    while d % 2 == 0: d //= 2; r += 1
    for _ in range(rounds):
        x = pow(secrets.randbelow(n - 3) + 2, d, n)
        if x in (1, n - 1): continue
        for _ in range(r - 1):
            x = x * x % n
            if x == n - 1: break
        else: return False
    return True

def gen_prime(bits):
    while True:
        c = secrets.randbits(bits) | (1 << (bits - 1)) | 1
        if is_prime(c): return c

# ======================= RSA =======================
def rsa_generate(bits=64):
    bits = max(10, bits)
    while True:
        p, q = gen_prime(bits), gen_prime(bits)
        if p == q: continue
        n, phi = p * q, (p - 1) * (q - 1)
        for e in (65537, 257, 17, 5, 3):
            if e < phi and math.gcd(e, phi) == 1: break
        else: continue
        return dict(p=p, q=q, n=n, phi=phi, e=e, d=pow(e, -1, phi))

def rsa_enc_bytes(data, n, e):
    bs = (n.bit_length() - 1) // 8 - 1
    if bs < 1: raise ValueError("n is too small for text (use >= 10-bit primes) or use numeric mode")
    return [pow(int.from_bytes(b"\x01" + data[i:i+bs], "big"), e, n) for i in range(0, len(data), bs)] or [pow(1, e, n)]

def rsa_dec_bytes(blocks, n, d):
    out = b""
    for c in blocks:
        m = pow(c, d, n); b = m.to_bytes((m.bit_length() + 7) // 8, "big")
        if not b or b[0] != 1: raise ValueError("RSA decryption failed (wrong key?)")
        out += b[1:]
    return out

# ======================= Diffie-Hellman =======================
def dh_generate(bits=64):
    bits = max(8, bits)
    while True:
        q = gen_prime(bits - 1); p = 2 * q + 1
        if is_prime(p): break
    g = next(g for g in range(2, p) if pow(g, 2, p) != 1 and pow(g, q, p) != 1)
    a, b = secrets.randbelow(p - 3) + 2, secrets.randbelow(p - 3) + 2
    return dict(p=p, g=g, a=a, A=pow(g, a, p), b=b, B=pow(g, b, p))

def dh_key_from_secret(s): return sha1(i2b(s))[:8]

# ======================= DSS (DSA) =======================
def dss_generate(bits=64):
    q = gen_prime(max(16, bits)); qb = q.bit_length()
    while True:
        k = (secrets.randbits(128) | (1 << 127)) & ~1; p = k * q + 1
        if is_prime(p): break
    while True:
        g = pow(secrets.randbelow(p - 3) + 2, (p - 1) // q, p)
        if g > 1: break
    x = secrets.randbelow(q - 1) + 1
    return dict(p=p, q=q, g=g, x=x, y=pow(g, x, p))

def _hq(msg, q): return int.from_bytes(sha1(msg), "big") % q

def dss_sign(msg, k, info=None):
    p, q, g, x = k["p"], k["q"], k["g"], k["x"]; h = _hq(msg, q)
    while True:
        r0 = secrets.randbelow(q - 1) + 1; r = pow(g, r0, p) % q
        s = pow(r0, -1, q) * (h + x * r) % q
        if r and s:
            if info is not None: info.update(h=h, k=r0)
            return r, s

def dss_verify(msg, sig, k, info=None):
    p, q, g, y = k["p"], k["q"], k["g"], k["y"]; r, s = sig
    if not (0 < r < q and 0 < s < q): return False
    w = pow(s, -1, q); h = _hq(msg, q)
    v = (pow(g, h * w % q, p) * pow(y, r * w % q, p) % p) % q
    if info is not None: info.update(h=h, w=w, u1=h * w % q, u2=r * w % q, v=v)
    return v == r

# ======================= Extra trace helpers =======================
def sdes_key_trace(key10):
    k1, k2 = sdes_keys(key10); p = _p(key10, P10)
    return [("Key generation", f"key = {key10}\nP10 = {p}  -> L={p[:5]} R={p[5:]}\nLS-1 -> {_ls(p[:5],1)} {_ls(p[5:],1)}  -> P8 -> K1 = {k1}\nLS-2 -> {_ls(p[:5],3)} {_ls(p[5:],3)}  -> P8 -> K2 = {k2}")]

def des_trace(key, block8):
    k = des_key_bytes(key); kb = _bits(k); pk = _pm(kb, PC1); d = DES(k); st = []
    st.append(("Key creation - K (64 bit)", " ".join("".join(map(str, kb[i:i+8])) for i in range(0, 64, 8))))
    st.append(("Step-1: Permuted Choice 1 (64 -> 56 bit, parity bits dropped)", "".join(map(str, pk)) + f"\nC0 = {''.join(map(str, pk[:28]))}\nD0 = {''.join(map(str, pk[28:]))}"))
    st.append(("Step-2: 16 sub-keys (left shifts by round table, then PC-2 -> 48 bit)", "\n".join(f"K{i+1:<2} (shift {SHIFTS[i]}) = " + " ".join("".join(map(str, x[j:j+6])) for j in range(0, 48, 6)) for i, x in enumerate(d.ks))))
    d.block(block8, trace=st); return st

# ======================= Hybrid 1 : RSA + DES =======================
def hybrid1_encrypt(data, kr, progress=None):
    stages = [(0, "Input plaintext", f"{len(data)} bytes")]
    sk = os.urandom(8); stages.append((1, "Generate a random DES session key K", f"K = {sk.hex()}  (64 bit)"))
    ct = des_encrypt(data, sk, progress)
    stages.append((2, "Encrypt the data with DES using K", f"{len(data)} bytes -> {len(ct)} bytes (8-byte IV + ciphertext)\nC = {ct[:24].hex()}..."))
    r = kr.ensure("rsa"); wk = rsa_enc_bytes(sk, r["n"], r["e"])
    stages.append((3, "Encrypt K with the receiver's PUBLIC key (n, e):  E(K) = K^e mod n", f"n = {r['n']}\ne = {r['e']}\nE(K) = {wk[0]}" + (" ..." if len(wk) > 1 else "")))
    bundle = dict(format="SDL-HYBRID-1", ct=b64(ct), wrapped_key=[hex(c) for c in wk])
    stages.append((4, "Bundle {C , E(K)}  -> send / save", f"ciphertext {len(ct)} bytes + encrypted session key"))
    return bundle, stages

def hybrid1_decrypt(bundle, kr, progress=None):
    if bundle.get("format") != "SDL-HYBRID-1": raise ValueError("This is not a Hybrid-1 (RSA+DES) package")
    if not kr.rsa: raise ValueError("RSA private key is missing (generate or load keys)")
    stages = [(0, "Received bundle {C , E(K)}", f"ciphertext {len(unb64(bundle['ct']))} bytes")]; r = kr.rsa
    try: sk = rsa_dec_bytes([int(c, 16) for c in bundle["wrapped_key"]], r["n"], r["d"])
    except ValueError: raise ValueError("Wrong key: RSA could not decrypt the session key")
    stages.append((1, "Decrypt E(K) with the PRIVATE key d:  K = E(K)^d mod n", f"d = {r['d']}\nK = {sk.hex()}"))
    try: data = des_decrypt(unb64(bundle["ct"]), sk, progress)
    except ValueError: raise ValueError("Wrong key or corrupted ciphertext")
    stages.append((2, "Decrypt the data with DES using K", f"{len(data)} bytes recovered")); stages.append((3, "Plaintext", ""))
    return data, stages

# ======================= Hybrid 2 : Diffie-Hellman + DES =======================
def hybrid2_encrypt(data, kr, progress=None):
    d = kr.ensure("dh"); p, g = d["p"], d["g"]; stages = [(0, "Input plaintext", f"{len(data)} bytes")]
    a = secrets.randbelow(p - 3) + 2; A = pow(g, a, p); sec = pow(d["B"], a, p)
    stages.append((1, "Diffie-Hellman (sender):  A = g^a mod p ,  shared secret S = B^a mod p",
                   f"p = {p}\ng = {g}\nreceiver public  B = {d['B']}\nsender private   a = {a}\nsender public    A = {A}\nshared secret    S = {sec}"))
    key = dh_key_from_secret(sec); stages.append((2, "Derive the DES key:  K = first 8 bytes of SHA-1(S)", f"K = {key.hex()}  (64 bit)"))
    ct = des_encrypt(data, key, progress)
    stages.append((3, "Encrypt the data with DES using K", f"{len(data)} bytes -> {len(ct)} bytes (8-byte IV + ciphertext)\nC = {ct[:24].hex()}..."))
    bundle = dict(format="SDL-HYBRID-2", A=hex(A), ct=b64(ct))
    stages.append((4, "Bundle {A , C}  -> send / save", "only the public value A travels; S and K are never sent"))
    return bundle, stages

def hybrid2_decrypt(bundle, kr, progress=None):
    if bundle.get("format") != "SDL-HYBRID-2": raise ValueError("This is not a Hybrid-2 (DH+DES) package")
    if not kr.dh: raise ValueError("DH private key is missing (generate or load keys)")
    d = kr.dh; A = int(bundle["A"], 16); ct = unb64(bundle["ct"]); stages = [(0, "Received bundle {A , C}", f"A = {A}\nciphertext {len(ct)} bytes")]
    sec = pow(A, d["b"], d["p"]); stages.append((1, "Diffie-Hellman (receiver):  S = A^b mod p   (same S as the sender)", f"receiver private b = {d['b']}\nshared secret    S = {sec}"))
    key = dh_key_from_secret(sec); stages.append((2, "Derive the DES key:  K = first 8 bytes of SHA-1(S)", f"K = {key.hex()}"))
    try: data = des_decrypt(ct, key, progress)
    except ValueError: raise ValueError("Wrong key or corrupted ciphertext")
    stages.append((3, "Decrypt the data with DES using K", f"{len(data)} bytes recovered")); stages.append((4, "Plaintext", ""))
    return data, stages

# ======================= Pipeline engine (algorithm chaining) =======================
def _pv(b): return f"{len(b)} bytes: " + (b.hex() if len(b) <= 24 else b[:24].hex() + "...")

class Payload:
    """Standard payload passed from step to step: data + key/context metadata + per-step metadata."""
    def __init__(self, data, ctx, kr, meta=None): self.data, self.ctx, self.kr, self.meta, self.ok = data, ctx, kr, ({} if meta is None else meta), True

class Step:
    """Unified module interface. forward()/backward() take the payload, update it and return a log text."""
    name = ""; back = ""
    def forward(self, p, i): raise NotImplementedError
    def backward(self, p, i): raise NotImplementedError

class DESStep(Step):
    name, back = "DES Encrypt", "DES Decrypt"
    def forward(self, p, i):
        k = des_key_bytes(p.ctx["des_key"]); out = des_encrypt(p.data, k); t = f"key = {k.hex()}\nin : {_pv(p.data)}\nout: {_pv(out)}"; p.data = out; return t
    def backward(self, p, i):
        k = des_key_bytes(p.ctx["des_key"])
        try: out = des_decrypt(p.data, k)
        except ValueError: raise ValueError("DES step: wrong key or corrupted data")
        t = f"key = {k.hex()}\nin : {_pv(p.data)}\nout: {_pv(out)}"; p.data = out; return t

class SDESStep(Step):
    name, back = "S-DES Encrypt", "S-DES Decrypt"
    def forward(self, p, i):
        out = sdes_bytes(p.data, p.ctx["sdes_key"]); t = f"key = {p.ctx['sdes_key']}\nin : {_pv(p.data)}\nout: {_pv(out)}"; p.data = out; return t
    def backward(self, p, i):
        out = sdes_bytes(p.data, p.ctx["sdes_key"], True); t = f"key = {p.ctx['sdes_key']}\nin : {_pv(p.data)}\nout: {_pv(out)}"; p.data = out; return t

class VigStep(Step):
    name, back = "Vigenère Encrypt", "Vigenère Decrypt"
    def forward(self, p, i):
        out = vigenere(p.data, p.ctx["vig_key"]); t = f"key = {p.ctx['vig_key']}\nin : {_pv(p.data)}\nout: {_pv(out)}"; p.data = out; return t
    def backward(self, p, i):
        out = vigenere(p.data, p.ctx["vig_key"], True); t = f"key = {p.ctx['vig_key']}\nin : {_pv(p.data)}\nout: {_pv(out)}"; p.data = out; return t

class RSAStep(Step):
    name, back = "RSA Encrypt", "RSA Decrypt"
    def forward(self, p, i):
        r = p.kr.ensure("rsa"); bl = rsa_enc_bytes(p.data, r["n"], r["e"]); w = (r["n"].bit_length() + 7) // 8
        out = b"".join(c.to_bytes(w, "big") for c in bl); t = f"public key (n, e) = ({r['n']}, {r['e']})\n{len(bl)} block(s) of {w} bytes\nout: {_pv(out)}"; p.data = out; return t
    def backward(self, p, i):
        r = p.kr.ensure("rsa"); w = (r["n"].bit_length() + 7) // 8
        if len(p.data) % w: raise ValueError("RSA step: corrupted data")
        out = rsa_dec_bytes([int.from_bytes(p.data[k:k+w], "big") for k in range(0, len(p.data), w)], r["n"], r["d"])
        t = f"private key d = {r['d']}\nout: {_pv(out)}"; p.data = out; return t

class DHStep(Step):
    name, back = "DH → DES key", "DH → DES key"
    def forward(self, p, i):
        d = p.kr.ensure("dh"); sec = pow(d["B"], d["a"], d["p"]); k = dh_key_from_secret(sec); p.ctx["des_key"] = k
        return f"p = {d['p']}\ng = {d['g']}\nA = g^a = {d['A']}   B = g^b = {d['B']}\nsecret S = B^a mod p = {sec}\nDES key = SHA-1(S)[:8] = {k.hex()}  (used by the next DES step)"
    def backward(self, p, i):
        d = p.kr.ensure("dh"); sec = pow(d["A"], d["b"], d["p"]); k = dh_key_from_secret(sec); p.ctx["des_key"] = k
        return f"secret S = A^b mod p = {sec}\nDES key = SHA-1(S)[:8] = {k.hex()}"

class HashStep(Step):
    def __init__(self, algo): self.algo = algo; self.name = f"{algo} Hash"; self.back = f"{algo} Verify"
    def forward(self, p, i):
        dg = HASHES[self.algo](p.data).hex(); p.meta[str(i)] = {"digest": dg}; return f"{self.algo} of the current data ({_pv(p.data)})\ndigest = {dg}\n(data passes through unchanged, digest is attached)"
    def backward(self, p, i):
        dg = HASHES[self.algo](p.data).hex(); ok = dg == p.meta[str(i)]["digest"]; p.ok = p.ok and ok
        return f"computed = {dg}\nattached = {p.meta[str(i)]['digest']}\n" + ("MATCH - data is intact" if ok else "MISMATCH - data was changed!")

class DSSStep(Step):
    name, back = "DSS Sign", "DSS Verify"
    def forward(self, p, i):
        d = p.kr.ensure("dss"); inf = {}; r, s = dss_sign(p.data, d, inf)
        p.meta[str(i)] = dict(sig=[hex(r), hex(s)], signer={k: hex(d[k]) for k in "pqgy"})
        return f"SHA-1 of the data -> H = {inf['h']}\nrandom k = {inf['k']}\nr = {r}\ns = {s}\n(signature is attached, data passes through unchanged)"
    def backward(self, p, i):
        m = p.meta[str(i)]; sg = {k: int(v, 16) for k, v in m["signer"].items()}; sig = tuple(int(v, 16) for v in m["sig"]); inf = {}
        ok = dss_verify(p.data, sig, sg, inf); p.ok = p.ok and ok
        return f"w = {inf.get('w')}\nu1 = {inf.get('u1')}   u2 = {inf.get('u2')}\nv = {inf.get('v')}   r = {sig[0]}\n" + ("VALID signature" if ok else "INVALID signature - data was changed or forged")

STEPS = {s.name: s for s in (DESStep(), SDESStep(), VigStep(), RSAStep(), DHStep(), HashStep("MD5"), HashStep("SHA-1"), DSSStep())}
STEP_REVERSE = {n: s.back for n, s in STEPS.items()}

def pipeline_run(names, data, ctx, kr):
    p = Payload(data, dict(ctx), kr); stages = [(0, "Input", _pv(data))]
    for i, n in enumerate(names): stages.append((i + 1, n, STEPS[n].forward(p, i)))
    stages.append((len(names) + 1, "Output bundle", _pv(p.data)))
    return dict(format="SDL-PIPELINE", steps=list(names), data=p.data.hex(), meta=p.meta), stages

def pipeline_reverse(bundle, ctx, kr):
    if bundle.get("format") != "SDL-PIPELINE": raise ValueError("This is not a pipeline bundle")
    names = bundle["steps"]; p = Payload(bytes.fromhex(bundle["data"]), dict(ctx), kr, bundle["meta"])
    for i, n in enumerate(names):
        if n == "DH → DES key": STEPS[n].backward(p, i)
    stages = [(0, "Received bundle", _pv(p.data))]
    for k, i in enumerate(range(len(names) - 1, -1, -1), 1):
        try: stages.append((k, STEP_REVERSE[names[i]], STEPS[names[i]].backward(p, i)))
        except ValueError:
            if not p.ok: raise ValueError("Integrity check FAILED: a hash / signature does not match - the data was changed")
            raise
    stages.append((len(names) + 1, "Plaintext", _pv(p.data)))
    return p.data, stages, p.ok

# ======================= Key ring =======================
class KeyRing:
    def __init__(self): self.rsa = self.dh = self.dss = None
    def ensure(self, which, bits=64):
        if not getattr(self, which): setattr(self, which, dict(rsa=rsa_generate, dh=dh_generate, dss=dss_generate)[which](bits))
        return getattr(self, which)
    def to_json(self):
        enc = lambda d: {k: hex(v) for k, v in d.items()} if d else None
        return json.dumps(dict(rsa=enc(self.rsa), dh=enc(self.dh), dss=enc(self.dss)), indent=1)
    @staticmethod
    def from_json(s):
        kr = KeyRing(); o = json.loads(s); dec = lambda d: {k: int(v, 16) for k, v in d.items()} if d else None
        kr.rsa, kr.dh, kr.dss = dec(o.get("rsa")), dec(o.get("dh")), dec(o.get("dss")); return kr

b64 = lambda b: base64.b64encode(b).decode()
unb64 = lambda s: base64.b64decode(s)
MAGIC = b"SDL1"

# ======================= File packages =======================
FILE_MODES = ["DES", "Hybrid 1: RSA + DES", "Hybrid 2: DH + DES"]
INTEGRITY = ["None", "SHA-1", "MD5", "DSS"]

def file_encrypt(mode, data, filename, kr, key="", integrity="None", progress=None):
    """Returns (package_bytes, stages)."""
    if mode == FILE_MODES[0]:
        if not key: raise ValueError("Enter a DES key first")
        ct = des_encrypt(MAGIC + data, key, progress); b = dict(format="SDL-DES", ct=b64(ct)); st = [(0, "Encrypt the file with DES", f"{len(data)} bytes -> {len(ct)} bytes")]
    elif mode == FILE_MODES[1]: b, st = hybrid1_encrypt(data, kr, progress)
    else: b, st = hybrid2_encrypt(data, kr, progress)
    ct = unb64(b["ct"]); b["filename"] = filename
    if integrity in HASHES:
        dg = HASHES[integrity](ct).hex(); b["digest"] = [integrity, dg]; st.append((len(st), f"Attach {integrity} of the ciphertext", dg))
    elif integrity == "DSS":
        d = kr.ensure("dss"); r, s = dss_sign(ct, d); b["sig"] = [hex(r), hex(s)]; b["signer"] = {k: hex(d[k]) for k in "pqgy"}
        st.append((len(st), "Sign the ciphertext with DSS (private key x)", f"r = {r}\ns = {s}"))
    return json.dumps(b, indent=1).encode(), st

def file_decrypt(pkg, kr, key="", progress=None):
    """Returns (filename, data, stages, ok). Raises ValueError with a clear message."""
    try: b = json.loads(pkg.decode()); fmt = b["format"]; ct = unb64(b["ct"])
    except Exception: raise ValueError("Not a valid package (corrupted or wrong file)")
    rep = []
    if "digest" in b:
        alg, dg = b["digest"]
        if HASHES[alg](ct).hex() != dg: raise ValueError(f"Integrity check FAILED: {alg} digest mismatch (the file was changed)")
        rep.append((0, f"{alg} digest verified", "the ciphertext is intact"))
    if "sig" in b:
        sg = {k: int(v, 16) for k, v in b["signer"].items()}
        if not dss_verify(ct, tuple(int(v, 16) for v in b["sig"]), sg): raise ValueError("Signature INVALID: the file was changed or forged")
        rep.append((0, "DSS signature verified", "the file is authentic"))
    if fmt == "SDL-DES":
        try: d = des_decrypt(ct, key, progress)
        except ValueError: raise ValueError("Wrong key or corrupted file")
        if d[:4] != MAGIC: raise ValueError("Wrong key or corrupted file")
        return b["filename"], d[4:], rep + [(0, "Decrypt the file with DES", "OK")], True
    if fmt == "SDL-HYBRID-1": d, st = hybrid1_decrypt(b, kr, progress)
    elif fmt == "SDL-HYBRID-2": d, st = hybrid2_decrypt(b, kr, progress)
    else: raise ValueError("Unknown package type")
    return b["filename"], d, rep + st, True
