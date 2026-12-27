import os
os.environ['TESTING'] = '1'
import pytest
from database import configured_database_url


def test_production_postgres():
    assert configured_database_url({'VERCEL_ENV': 'production', 'DATABASE_URL': 'postgresql://example.invalid/churn'}) == 'postgresql://example.invalid/churn'


def test_preview_ignores_production_database():
    assert configured_database_url({'VERCEL_ENV': 'preview', 'DATABASE_URL': 'postgresql://example.invalid/churn'}) is None


def test_preview_database_explicit():
    assert configured_database_url({'VERCEL_ENV': 'preview', 'DATABASE_URL': 'postgresql://example.invalid/churn', 'CHURNIQ_PREVIEW_DATABASE_URL': 'postgresql://example.invalid/churn_preview'}) == 'postgresql://example.invalid/churn_preview'


def test_preview_rejects_identical_database():
    with pytest.raises(RuntimeError, match='separate'):
        configured_database_url({'VERCEL_ENV': 'preview', 'DATABASE_URL': 'postgresql://example.invalid/churn', 'CHURNIQ_PREVIEW_DATABASE_URL': 'postgresql://example.invalid/churn'})


def test_testing_overrides_preview_and_production_urls():
    assert configured_database_url({'TESTING': '1', 'VERCEL_ENV': 'preview', 'DATABASE_URL': 'postgresql://example.invalid/churn', 'CHURNIQ_PREVIEW_DATABASE_URL': 'postgresql://example.invalid/churn'}) is None
