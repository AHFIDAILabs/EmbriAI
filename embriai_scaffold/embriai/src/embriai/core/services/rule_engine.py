"""RuleEngineService — the deterministic clinical safety layer.

THIS IS THE MOST SAFETY-CRITICAL FILE IN THE REPOSITORY.

See SYSTEM_DESIGN.md D2: this runs BEFORE the ML classifier and can
unilaterally force a High-risk classification regardless of what the
ML model would have predicted. A model that is poorly calibrated,
drifted, or simply wrong can never suppress a known life-threatening
presentation — it can only ever add sensitivity above this floor.

Rule thresholds are loaded from config/clinical_rules.yaml rather than
hardcoded here, so the clinical advisory group can review and version
threshold changes (concept note section 5.2) without an engineering
deploy. This module only contains the EVALUATION logic, never the
threshold VALUES.

Concept note section 5.2 hard rules (initial set, mirrored in
config/clinical_rules.yaml):
  - BP >= 140/90 mmHg
  - Hb < 7.0 g/dL
  - Multiple pregnancy
  - Prior maternal death
  - Confirmed preterm < 28 weeks with symptoms
  - (additional rules per the clinical decision table — see
    config/clinical_rules.yaml for the full, versioned list)
"""

from __future__ import annotations

from dataclasses import dataclass, field

from embriai.core.models.anc_visit import ANCVisit


@dataclass(frozen=True)
class RuleEngineResult:
    """Outcome of evaluating the hard clinical rules against a visit."""

    triggered: bool
    rules_triggered: list[str] = field(default_factory=list)


class RuleEngineService:
    """Evaluates ANCVisit data against the versioned hard clinical rule
    set. Construct with a loaded rule config (see
    `config/clinical_rules.yaml` and `config/settings.py` for how this
    is loaded and injected).
    """

    def __init__(self, rule_config: dict) -> None:
        """`rule_config` is the parsed contents of
        config/clinical_rules.yaml. Expected shape:

            {
              "bp_systolic_threshold": 140,
              "bp_diastolic_threshold": 90,
              "haemoglobin_critical_threshold": 7.0,
              "preterm_weeks_threshold": 28,
              "high_risk_obstetric_history": ["prior_maternal_death", "eclampsia", ...],
              "high_risk_symptoms": ["severe_headache", "visual_disturbance", ...],
            }

        TODO(Phase 1, clinical advisory review): lock the final schema
        of clinical_rules.yaml and the full rule list against the
        clinical decision table referenced in the concept note section
        5.2, which is not fully enumerated in the source document.
        """
        self._config = rule_config

    def evaluate(self, visit: ANCVisit) -> RuleEngineResult:
        """Evaluate all hard rules against a single visit.

        Returns a RuleEngineResult with `triggered=True` if ANY rule
        fires. Multiple simultaneously-triggered rules are all recorded
        in `rules_triggered` — this matters for clinical audit trail
        completeness, not just the binary high-risk decision.
        """
        triggered_rules: list[str] = []

        triggered_rules.extend(self._check_hypertension(visit))
        triggered_rules.extend(self._check_severe_anaemia(visit))
        triggered_rules.extend(self._check_multiple_pregnancy(visit))
        triggered_rules.extend(self._check_obstetric_history(visit))
        triggered_rules.extend(self._check_preterm_with_symptoms(visit))

        return RuleEngineResult(
            triggered=len(triggered_rules) > 0,
            rules_triggered=triggered_rules,
        )

    def _check_hypertension(self, visit: ANCVisit) -> list[str]:
        rules: list[str] = []
        sys_threshold = self._config.get("bp_systolic_threshold", 140)
        dia_threshold = self._config.get("bp_diastolic_threshold", 90)
        if visit.systolic_bp is not None and visit.systolic_bp >= sys_threshold:
            rules.append(f"systolic_bp>={sys_threshold}")
        if visit.diastolic_bp is not None and visit.diastolic_bp >= dia_threshold:
            rules.append(f"diastolic_bp>={dia_threshold}")
        return rules

    def _check_severe_anaemia(self, visit: ANCVisit) -> list[str]:
        threshold = self._config.get("haemoglobin_critical_threshold", 7.0)
        if visit.haemoglobin is not None and visit.haemoglobin < threshold:
            return [f"haemoglobin<{threshold}"]
        return []

    def _check_multiple_pregnancy(self, visit: ANCVisit) -> list[str]:
        # TODO(Phase 1): ANCVisit does not yet carry an explicit
        # `is_multiple_pregnancy` field — this is currently inferred
        # from obstetric_history/presenting_symptoms coded values.
        # Flag for clinical data team: should this be a first-class
        # ANCVisit field instead? Likely yes, given it is a Highest-tier
        # hard-rule trigger per the concept note.
        if "multiple_pregnancy" in visit.obstetric_history:
            return ["multiple_pregnancy"]
        return []

    def _check_obstetric_history(self, visit: ANCVisit) -> list[str]:
        high_risk_history = self._config.get(
            "high_risk_obstetric_history", ["prior_maternal_death"]
        )
        rules = []
        for item in visit.obstetric_history:
            if item in high_risk_history:
                rules.append(f"obstetric_history:{item}")
        return rules

    def _check_preterm_with_symptoms(self, visit: ANCVisit) -> list[str]:
        preterm_threshold = self._config.get("preterm_weeks_threshold", 28)
        high_risk_symptoms = self._config.get(
            "high_risk_symptoms", ["severe_headache", "visual_disturbance"]
        )
        if (
            visit.gestational_age_weeks is not None
            and visit.gestational_age_weeks < preterm_threshold
            and any(s in high_risk_symptoms for s in visit.presenting_symptoms)
        ):
            return [f"preterm<{preterm_threshold}_with_symptoms"]
        return []
