import pytest

from app.engine.path_resolver import resolve_value
from app.models.schemas import FlowExecutionError


class TestResolveValue:
    def test_resolves_nested_path(self):
        # Arrange
        context = {"transaction": {"amount": 12500}}

        # Act
        result = resolve_value("$.transaction.amount", context)

        # Assert
        assert result == 12500

    def test_returns_literal_string(self):
        # Arrange
        context = {}

        # Act
        result = resolve_value("hello", context)

        # Assert
        assert result == "hello"

    def test_returns_literal_number(self):
        # Arrange
        context = {}

        # Act
        result = resolve_value(42, context)

        # Assert
        assert result == 42

    def test_raises_on_unresolvable_path(self):
        # Arrange
        context = {"transaction": {"amount": 100}}

        # Act & Assert
        with pytest.raises(FlowExecutionError, match="Cannot resolve path"):
            resolve_value("$.missing.field", context)
