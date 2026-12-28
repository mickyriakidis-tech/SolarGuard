class SolarGuardMetaRouter:
    """Adaptive Model Selector & Evidence-Based Abstention Engine."""

    def select_subsystem(self, data_quality: float, uncertainty: float, task_type: str) -> dict:
        if data_quality < 0.60 or uncertainty > 0.35:
            return {
                "selected_model": "ABSTAIN_HUMAN_REVIEW",
                "reason": f"Insufficient evidence (quality={data_quality:.2f}, uncertainty={uncertainty:.2f}). Automatic abstention enforced.",
                "allow_autonomous_action": False
            }

        if task_type == "cme_propagation":
            return {"selected_model": "PHYSICS_DBM_ENGINE", "reason": "Physical trajectory task routed to Drag-Based Model.", "allow_autonomous_action": True}
        if task_type == "temporal_pattern":
            return {"selected_model": "1D_CNN_CLASSIFIER", "reason": "60-step window pattern task routed to 1D-CNN.", "allow_autonomous_action": True}
        if task_type == "scientific_explanation":
            return {"selected_model": "SOLARGUARD_MINILM_GROUNDED", "reason": "Reasoning/explanation task routed to offline MiniLM + Evidence Layer.", "allow_autonomous_action": False}

        return {"selected_model": "HYBRID_ENSEMBLE_GATE", "reason": "Multi-factor risk routed to Hybrid Physics+CNN+Gate.", "allow_autonomous_action": True}
