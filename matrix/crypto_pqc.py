"""
Matrix Core v0.1.1 — Post-Quantum Lattice Digital Signatures (Module-LWE / Module-SIS).

Modeled on NIST FIPS 204 ML-DSA / CRYSTALS-Dilithium over algebraic ring
R_q = Z_q[X] / (X^32 + 1) with prime q = 8380417. Protects all `matrix1...` wallets,
`MTX` transfers, and PoIA sovereign blocks against quantum Shor/Grover attacks.
"""

from __future__ import annotations

from dataclasses import dataclass
import hashlib
import hmac
import secrets
import struct

PQC_Q = 8380417
PQC_N = 32
PQC_K = 2
PQC_L = 2
PQC_ETA = 2
PQC_TAU = 8
PQC_BETA = PQC_TAU * PQC_ETA  # 16
PQC_GAMMA1 = 1 << 17  # 131072
PQC_GAMMA2 = (PQC_Q - 1) // 88  # 95232
PQC_ALPHA = 2 * PQC_GAMMA2  # 190464


def _poly_add(a: list[int], b: list[int]) -> list[int]:
    return [(x + y) % PQC_Q for x, y in zip(a, b)]


def _poly_sub(a: list[int], b: list[int]) -> list[int]:
    return [(x - y) % PQC_Q for x, y in zip(a, b)]


def _poly_mul_negacyclic(a: list[int], b: list[int]) -> list[int]:
    res = [0] * PQC_N
    for i, ai in enumerate(a):
        if ai == 0:
            continue
        for j, bj in enumerate(b):
            if bj == 0:
                continue
            idx = i + j
            if idx < PQC_N:
                res[idx] = (res[idx] + ai * bj) % PQC_Q
            else:
                res[idx - PQC_N] = (res[idx - PQC_N] - ai * bj) % PQC_Q
    return res


def _centered_mod_q(x: int) -> int:
    x = x % PQC_Q
    if x > PQC_Q // 2:
        return x - PQC_Q
    return x


def _poly_inf_norm(poly: list[int]) -> int:
    return max(abs(_centered_mod_q(c)) for c in poly)


def _decompose_coeff(r: int) -> tuple[int, int]:
    r = r % PQC_Q
    r0 = r % PQC_ALPHA
    if r0 > PQC_GAMMA2:
        r0 -= PQC_ALPHA
    if r - r0 == PQC_Q - 1:
        return 0, r0 - 1
    return (r - r0) // PQC_ALPHA, r0


def _poly_high_bits(poly: list[int]) -> list[int]:
    return [_decompose_coeff(c)[0] for c in poly]


def _poly_low_bits_norm(poly: list[int]) -> int:
    return max(abs(_decompose_coeff(c)[1]) for c in poly)


def _expand_matrix_a(rho: bytes) -> list[list[list[int]]]:
    mat: list[list[list[int]]] = []
    for i in range(PQC_K):
        row: list[list[int]] = []
        for j in range(PQC_L):
            stream = hashlib.shake_256(rho + bytes([i, j])).digest(PQC_N * 4)
            poly = [
                int.from_bytes(stream[4 * c : 4 * c + 4], "little") % PQC_Q
                for c in range(PQC_N)
            ]
            row.append(poly)
        mat.append(row)
    return mat


def _sample_small_poly(seed: bytes, nonce: int) -> list[int]:
    span = 2 * PQC_ETA + 1
    stream = hashlib.shake_256(seed + nonce.to_bytes(2, "little")).digest(PQC_N * 2)
    return [
        ((int.from_bytes(stream[2 * c : 2 * c + 2], "little") % span) - PQC_ETA) % PQC_Q
        for c in range(PQC_N)
    ]


def _sample_mask_poly(seed: bytes, nonce: int) -> list[int]:
    span = 2 * PQC_GAMMA1 - 1
    stream = hashlib.shake_256(seed + nonce.to_bytes(4, "little")).digest(PQC_N * 4)
    return [
        (
            (int.from_bytes(stream[4 * c : 4 * c + 4], "little") % span)
            - (PQC_GAMMA1 - 1)
        )
        % PQC_Q
        for c in range(PQC_N)
    ]


def _sample_challenge_poly(c_tilde: bytes) -> list[int]:
    stream = hashlib.shake_256(b"MATRIX-PQC-CHAL" + c_tilde).digest(128)
    poly = [0] * PQC_N
    signs = int.from_bytes(stream[:8], "little")
    pos = 8
    placed = 0
    while placed < PQC_TAU and pos < len(stream):
        idx = stream[pos] % PQC_N
        pos += 1
        if poly[idx] == 0:
            sign = -1 if ((signs >> placed) & 1) else 1
            poly[idx] = sign % PQC_Q
            placed += 1
    return poly


def _pack_w1(w1_vec: list[list[int]]) -> bytes:
    return bytes(c for poly in w1_vec for c in poly)


@dataclass(frozen=True, slots=True)
class PQCPublicKey:
    rho: bytes
    t_vec: tuple[tuple[int, ...], ...]

    def to_bytes(self) -> bytes:
        buf = bytearray(self.rho)
        for poly in self.t_vec:
            for coeff in poly:
                buf.extend(coeff.to_bytes(4, "little"))
        return bytes(buf)

    @property
    def agent_pqc_id(self) -> bytes:
        """16-byte Post-Quantum identity fingerprint (encoded as `matrix1<32-hex>`)."""
        return hashlib.shake_256(b"MATRIX-ID-V01" + self.to_bytes()).digest(16)


@dataclass(frozen=True, slots=True)
class PQCKeyPair:
    public_key: PQCPublicKey
    s1_vec: tuple[tuple[int, ...], ...]
    s2_vec: tuple[tuple[int, ...], ...]
    secret_seed: bytes

    @property
    def agent_pqc_id(self) -> bytes:
        return self.public_key.agent_pqc_id


@dataclass(frozen=True, slots=True)
class PQCSignature:
    c_tilde: bytes
    z_vec: tuple[tuple[int, ...], ...]

    def to_bytes(self) -> bytes:
        buf = bytearray(self.c_tilde)
        for poly in self.z_vec:
            for coeff in poly:
                centered = _centered_mod_q(coeff)
                buf.extend(struct.pack("<i", centered))
        return bytes(buf)

    @classmethod
    def from_bytes(cls, raw: bytes) -> PQCSignature:
        expected = 32 + PQC_L * PQC_N * 4
        if len(raw) != expected:
            raise ValueError(f"Invalid PQC signature size: {len(raw)} != {expected}")
        c_tilde = raw[:32]
        offset = 32
        z_list: list[tuple[int, ...]] = []
        for _ in range(PQC_L):
            coeffs = []
            for _ in range(PQC_N):
                (val,) = struct.unpack("<i", raw[offset : offset + 4])
                coeffs.append(val % PQC_Q)
                offset += 4
            z_list.append(tuple(coeffs))
        return cls(c_tilde=c_tilde, z_vec=tuple(z_list))


def decode_pqc_pubkey(pubkey_hex: str) -> PQCPublicKey:
    pub_bytes = bytes.fromhex(pubkey_hex)
    expected_len = 32 + PQC_K * PQC_N * 4  # 288 bytes
    if len(pub_bytes) != expected_len:
        raise ValueError(f"Invalid PQC public key length: {len(pub_bytes)}")
    rho = pub_bytes[:32]
    offset = 32
    t_polys = []
    for _ in range(PQC_K):
        coeffs = []
        for _ in range(PQC_N):
            coeffs.append(int.from_bytes(pub_bytes[offset : offset + 4], "little"))
            offset += 4
        t_polys.append(tuple(coeffs))
    return PQCPublicKey(rho=rho, t_vec=tuple(t_polys))


class LatticePQCScheme:
    """Module-LWE / Module-SIS Fiat-Shamir with Aborts Post-Quantum Signature Engine."""

    @staticmethod
    def keygen(seed: bytes | None = None) -> PQCKeyPair:
        master = seed if seed is not None else secrets.token_bytes(32)
        expanded = hashlib.shake_256(b"MATRIX-PQC-KEYGEN-V01" + master).digest(64)
        rho, noise_seed = expanded[:32], expanded[32:]

        mat_a = _expand_matrix_a(rho)
        s1 = [_sample_small_poly(noise_seed, idx) for idx in range(PQC_L)]
        s2 = [_sample_small_poly(noise_seed, PQC_L + idx) for idx in range(PQC_K)]

        t_vec: list[tuple[int, ...]] = []
        for i in range(PQC_K):
            acc = [0] * PQC_N
            for j in range(PQC_L):
                acc = _poly_add(acc, _poly_mul_negacyclic(mat_a[i][j], s1[j]))
            acc = _poly_add(acc, s2[i])
            t_vec.append(tuple(acc))

        pub = PQCPublicKey(rho=rho, t_vec=tuple(t_vec))
        return PQCKeyPair(
            public_key=pub,
            s1_vec=tuple(tuple(p) for p in s1),
            s2_vec=tuple(tuple(p) for p in s2),
            secret_seed=noise_seed,
        )

    @staticmethod
    def sign(keypair: PQCKeyPair, message: bytes) -> PQCSignature:
        mat_a = _expand_matrix_a(keypair.public_key.rho)
        mu = hashlib.shake_256(keypair.public_key.to_bytes() + message).digest(32)
        mask_seed = hashlib.shake_256(keypair.secret_seed + mu).digest(32)

        s1 = [list(p) for p in keypair.s1_vec]
        s2 = [list(p) for p in keypair.s2_vec]

        nonce = 0
        while True:
            y = [_sample_mask_poly(mask_seed, nonce + j) for j in range(PQC_L)]
            nonce += PQC_L

            w: list[list[int]] = []
            for i in range(PQC_K):
                acc = [0] * PQC_N
                for j in range(PQC_L):
                    acc = _poly_add(acc, _poly_mul_negacyclic(mat_a[i][j], y[j]))
                w.append(acc)

            w1 = [_poly_high_bits(poly) for poly in w]
            c_tilde = hashlib.shake_256(mu + _pack_w1(w1)).digest(32)
            c_poly = _sample_challenge_poly(c_tilde)

            z = [
                _poly_add(y[j], _poly_mul_negacyclic(c_poly, s1[j]))
                for j in range(PQC_L)
            ]
            if any(_poly_inf_norm(zj) >= PQC_GAMMA1 - PQC_BETA for zj in z):
                continue

            w_minus_cs2 = [
                _poly_sub(w[i], _poly_mul_negacyclic(c_poly, s2[i]))
                for i in range(PQC_K)
            ]
            if any(
                _poly_low_bits_norm(r_poly) >= PQC_GAMMA2 - PQC_BETA
                for r_poly in w_minus_cs2
            ):
                continue

            return PQCSignature(
                c_tilde=c_tilde,
                z_vec=tuple(tuple(zj) for zj in z),
            )

    @staticmethod
    def verify(pubkey: PQCPublicKey, message: bytes, sig: PQCSignature) -> bool:
        if len(sig.z_vec) != PQC_L or len(sig.c_tilde) != 32:
            return False
        z = [list(p) for p in sig.z_vec]
        if any(
            len(zj) != PQC_N or _poly_inf_norm(zj) >= PQC_GAMMA1 - PQC_BETA for zj in z
        ):
            return False

        mat_a = _expand_matrix_a(pubkey.rho)
        mu = hashlib.shake_256(pubkey.to_bytes() + message).digest(32)
        c_poly = _sample_challenge_poly(sig.c_tilde)
        t = [list(p) for p in pubkey.t_vec]

        w1_prime: list[list[int]] = []
        for i in range(PQC_K):
            az_i = [0] * PQC_N
            for j in range(PQC_L):
                az_i = _poly_add(az_i, _poly_mul_negacyclic(mat_a[i][j], z[j]))
            ct_i = _poly_mul_negacyclic(c_poly, t[i])
            w1_prime.append(_poly_high_bits(_poly_sub(az_i, ct_i)))

        expected_c_tilde = hashlib.shake_256(mu + _pack_w1(w1_prime)).digest(32)
        return hmac.compare_digest(sig.c_tilde, expected_c_tilde)
