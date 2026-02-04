# tests/test_extraction.py
"""Tests for extraction module."""

import pytest

from src.extraction.schemas import (
    PDDDocument,
    PDDMetadata,
    ProcessFlow,
    ProcessStep,
    Application,
    BusinessRule,
    DecisionPoint,
    ExceptionHandling,
    InputOutput,
)


class TestPDDSchemas:
    """Test PDD schema models."""

    def test_pdd_metadata(self):
        meta = PDDMetadata(title="Test PDD")
        assert meta.title == "Test PDD"
        assert meta.version == "1.0"

    def test_process_step(self):
        step = ProcessStep(
            step_number=1,
            title="Login",
            description="User logs into the system",
            actor="User",
            application="SAP",
        )
        assert step.step_number == 1
        assert step.actor == "User"

    def test_application(self):
        app = Application(
            name="SAP",
            description="ERP System",
            type="web",
        )
        assert app.name == "SAP"
        assert app.type == "web"

    def test_decision_point(self):
        decision = DecisionPoint(
            id="D001",
            description="Is user authorized?",
            condition="user.role == 'admin'",
            true_branch="Proceed",
            false_branch="Reject",
        )
        assert decision.id == "D001"
        assert decision.condition == "user.role == 'admin'"

    def test_pdd_document(self):
        meta = PDDMetadata(title="Test PDD")
        process = ProcessFlow(name="Test Process")
        doc = PDDDocument(metadata=meta, process=process)
        
        assert doc.metadata.title == "Test PDD"
        assert doc.process.name == "Test Process"

    def test_add_step(self):
        meta = PDDMetadata(title="Test")
        process = ProcessFlow(name="Test")
        doc = PDDDocument(metadata=meta, process=process)
        
        step = ProcessStep(step_number=1, title="Step 1", description="First step")
        doc.add_step(step)
        
        assert len(doc.process.steps) == 1
        assert doc.process.steps[0].title == "Step 1"

    def test_get_step_by_number(self):
        meta = PDDMetadata(title="Test")
        process = ProcessFlow(name="Test")
        doc = PDDDocument(metadata=meta, process=process)
        
        step = ProcessStep(step_number=5, title="Step 5", description="Fifth step")
        doc.add_step(step)
        
        found = doc.get_step_by_number(5)
        assert found is not None
        assert found.title == "Step 5"
