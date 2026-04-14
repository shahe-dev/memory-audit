from memory_audit.detectors.rules.causal_psychology import CAUSAL_RULES
from memory_audit.detectors.rules.cohort_labels import COHORT_RULES
from memory_audit.detectors.rules.prescriptive import PRESCRIPTIVE_RULES
from memory_audit.detectors.rules.therapeutic import THERAPEUTIC_RULES

BUILT_IN_RULES = COHORT_RULES + CAUSAL_RULES + PRESCRIPTIVE_RULES + THERAPEUTIC_RULES
