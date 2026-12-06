"""Shared configuration. Client and server must agree on the CKKS parameters."""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True)
class CKKSParams:
    """CKKS encryption parameters.

    Chosen in decision 0005 (docs/decisions/0005-ckks-parameters.md):
    - ``poly_modulus_degree`` N = 8192 gives N/2 = 4096 slots per ciphertext.
    - ``coeff_mod_bit_sizes`` [60, 40, 60] sums to 160 bits, below the 218-bit bound that
      the HomomorphicEncryption.org standard allows for 128-bit security at N = 8192.
      SEAL refuses insecure parameter sets by default.
    - Scoring needs one multiplicative level (plaintext x ciphertext, then rescale): a
      single 40-bit middle prime is enough, and no bootstrapping is needed.
    """

    poly_modulus_degree: int = 8192
    coeff_mod_bit_sizes: tuple[int, ...] = field(default=(60, 40, 60))
    global_scale_bits: int = 40

    @property
    def slots(self) -> int:
        """Number of real values packed in one CKKS ciphertext."""
        return self.poly_modulus_degree // 2

    @property
    def total_modulus_bits(self) -> int:
        return sum(self.coeff_mod_bit_sizes)


DEFAULT_PARAMS = CKKSParams()
