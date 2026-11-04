"""Shared configuration. Client and server must agree on the CKKS parameters."""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True)
class CKKSParams:
    """CKKS encryption parameters.

    Defaults follow the TenSEAL documentation example:
    - ``poly_modulus_degree`` N = 8192 gives N/2 = 4096 slots per ciphertext.
    - ``coeff_mod_bit_sizes`` sums to 200 bits, below the 218-bit bound that the
      HomomorphicEncryption.org standard allows for 128-bit security at N = 8192.
      SEAL refuses insecure parameter sets by default.
    - One multiplicative level is enough for scoring (plaintext x ciphertext, then
      rescale), so no bootstrapping is needed.
    """

    poly_modulus_degree: int = 8192
    coeff_mod_bit_sizes: tuple[int, ...] = field(default=(60, 40, 40, 60))
    global_scale_bits: int = 40

    @property
    def slots(self) -> int:
        """Number of real values packed in one CKKS ciphertext."""
        return self.poly_modulus_degree // 2

    @property
    def total_modulus_bits(self) -> int:
        return sum(self.coeff_mod_bit_sizes)


DEFAULT_PARAMS = CKKSParams()
