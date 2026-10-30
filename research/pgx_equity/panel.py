"""Share of abnormal-function alleles in a population that a panel designed from another population's frequencies would not contain."""


def design_panel(freq_ref, min_freq=0.01):
    """Alleles with frequency >= min_freq in the reference population (dict allele -> frequency)."""
    return {a for a, f in freq_ref.items() if f >= min_freq}


def missed_share(freq_pop, abnormal, panel):
    """sum of frequencies of abnormal alleles not in the panel / sum of frequencies of all abnormal alleles."""
    tot = sum(f for a, f in freq_pop.items() if a in abnormal)
    return 0.0 if tot == 0 else sum(f for a, f in freq_pop.items() if a in abnormal and a not in panel) / tot
