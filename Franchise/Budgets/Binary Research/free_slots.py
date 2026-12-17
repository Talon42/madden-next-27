"""Native DB8 deleted-slot invariants for franchise layout migrations."""
from db_reader import free_chain  # re-export for finance converters


def carry_status(word, old_size, new_size):
    """Separate the per-slot native flag from record fields and opaque padding."""
    old_bit, new_bit = 1 << (old_size * 8 - 1), 1 << (new_size * 8 - 1)
    return word & ~old_bit, new_bit if word & old_bit else 0
